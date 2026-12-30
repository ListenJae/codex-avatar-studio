# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Inspect evaluated Blender mesh contacts in world space. No geometry changes."""
from collections import Counter
from contextlib import contextmanager
from fnmatch import fnmatchcase
from math import isfinite

import bpy
from mathutils.bvhtree import BVHTree


def is_ink(obj, modifier):
    """Only auto-recognize explicitly marked strokes. Keep actual clothing thickness."""
    if modifier.type != "SOLIDIFY" or not modifier.use_flip_normals or modifier.use_rim:
        return False
    materials = obj.data.materials
    idx = modifier.material_offset
    return bool(0 < idx < len(materials) and materials[idx] and materials[idx].get("avatar_studio_ink"))


@contextmanager
def physical(objects, *, omit=(), include_ink=False, render=False):
    """Temporarily mute stroke shells, restoring even on a failed BVH query.

    Explicit name globs target Solidify modifiers on legacy models. No other
    modifier is disabled. The result records object and modifier names.
    """
    muted, matches = [], set()
    for obj in objects:
        if obj.type != "MESH":
            continue
        for mod in obj.modifiers:
            if mod.type != "SOLIDIFY":
                continue
            patterns = [p for p in omit if fnmatchcase(mod.name, p)]
            matches.update(patterns)
            if patterns or (not include_ink and is_ink(obj, mod)):
                muted.append((obj, mod, mod.show_viewport, mod.show_render))
    missing = set(omit) - matches
    if missing:
        raise ValueError(f"No Solidify modifier matched {sorted(missing)}")
    try:
        for _, mod, _, _ in muted:
            mod.show_viewport = False
            if render:
                mod.show_render = False
        if muted:
            bpy.context.view_layer.update()
        yield [[ob.name, m.name] for ob, m, _, _ in muted]
    finally:
        for _, mod, viewport, final in muted:
            mod.show_viewport = viewport
            if render:
                mod.show_render = final
        if muted:
            bpy.context.view_layer.update()


class Attachment:
    """Small rest-pose region containing a known join on two separate meshes.

    The sphere selects *whole* faces on each side. Face identities are fixed
    at the loaded pose. A different part entering the same space later is
    still reported, as are changes to evaluated topology.
    """
    def __init__(self, first, second, center, radius):
        if first.name == second.name:
            raise ValueError("An attachment needs two different meshes")
        if len(center) != 3 or not all(map(isfinite, center)) or not isfinite(radius) or radius <= 0:
            raise ValueError("Use a finite rest centre and a positive radius")
        self.sides = []
        for mesh in (first, second):
            inside = {i for i, v in enumerate(mesh.verts)
                      if sum((x-y)**2 for x, y in zip(v, center)) <= radius**2}
            area = {i for i, face in enumerate(mesh.faces) if inside.issuperset(face)}
            if not area or len(area) == len(mesh.faces):
                raise ValueError(f"Attachment must select a local patch on {mesh.name}")
            self.sides.append((mesh.name, mesh.faces, area))
        if not any(self.contains(i, j) for i, j in first.tree.overlap(second.tree)):
            raise ValueError(f"No initial crossing inside join of {first.name} and {second.name}")

    def validate(self, first, second):
        for surface, (name, topology, _) in zip((first, second), self.sides):
            if name != surface.name or surface.faces != topology:
                raise ValueError(f"Attachment mesh or face order changed: {name}")

    def contains(self, a, b):
        return a in self.sides[0][2] and b in self.sides[1][2]


class Surface:
    """Snapshot of an evaluated mesh. Capture again after each pose change."""
    def __init__(self, obj, graph=None):
        if obj.type != "MESH":
            raise ValueError(f"{obj.name} is not a mesh")
        ev = obj.evaluated_get(graph or bpy.context.evaluated_depsgraph_get())
        if not ev.data.polygons:
            raise ValueError(f"{obj.name} has no evaluated faces")
        self.name = obj.name
        self.verts = [ev.matrix_world @ v.co for v in ev.data.vertices]
        self.faces = [tuple(f.vertices) for f in ev.data.polygons]
        if any(not all(map(isfinite, point)) for point in self.verts):
            raise ValueError(f"{obj.name} has non-finite evaluated vertices")
        # Stroke width and corrective masks can outweigh the real skin groups.
        arm = obj.find_armature()
        names = {g.index: g.name for g in ev.vertex_groups if not arm or g.name in arm.data.bones}
        self.groups = [max(((g.weight, names[g.group]) for g in v.groups
                            if g.group in names and g.weight > 0), default=(0., "-"))[1]
                       for v in ev.data.vertices]
        self.tree = BVHTree.FromPolygons(self.verts, self.faces)

    @property
    def bounds(self):
        if not hasattr(self, "_bounds"):
            columns = tuple(zip(*self.verts))
            self._bounds = tuple(map(min, columns)), tuple(map(max, columns))
        return self._bounds

    def region(self, face):
        return Counter(self.groups[v] for v in self.faces[face]).most_common(1)[0][0]

    def gap(self, source, target):
        """Smallest sampled vertex-to-face gap between two dominant group sets."""
        return self.closest(source, target)["distance"]

    def closest(self, source=(), target=(), other=None):
        """One-way, unsigned sample in world units with witness positions and face ID.

        An empty mask uses all vertices or faces on that mesh. On one mesh
        the two masks must be explicit and disjoint. Check crossings separately.
        """
        other = other or self
        for surface, group in ((self, source), (other, target)):
            missing = set(group)-set(surface.groups)
            if isinstance(group, str) or missing:
                raise ValueError(f"{surface.name}: expected existing group names, got {group!r}")
        if self is other and (not source or not target or set(source) & set(target)):
            raise ValueError("Use nonempty, disjoint groups on one mesh")
        points = (i for i, key in enumerate(self.groups) if not source or key in source)
        tree = other.tree
        if target:
            ids = [i for i, f in enumerate(other.faces) if all(other.groups[v] in target for v in f)]
            if not ids:
                raise ValueError(f"No complete target faces for {target!r}")
            tree = BVHTree.FromPolygons(other.verts, [other.faces[i] for i in ids])
        best = None
        for i in points:
            point = self.verts[i]
            near, normal, face, dist = tree.find_nearest(point)
            if near is not None and (best is None or dist < best["distance"]):
                best = dict(distance=dist, vertex=i, face=ids[face] if target else face,
                            start=list(point), end=list(near))
        if best is None:
            raise ValueError("No sampled distance. Check the mesh and group selections.")
        return best

    def contacts(self, other=None, limit=8, *, attachments=()):
        """Candidate face pairs. Local fold-overs sharing a vertex are excluded."""
        other = other or self
        groups = Counter()
        for zone in attachments:
            zone.validate(self, other)
        outside, extra = 0, []
        examples = []
        exact, ordinary = 0, []
        lo, hi = [float("inf")]*3, [-float("inf")]*3
        for a, b in self.tree.overlap(other.tree):
            if other is self and (a >= b or not set(self.faces[a]).isdisjoint(self.faces[b])):
                continue
            groups[(self.region(a), other.region(b))] += 1
            if attachments and not any(z.contains(a, b) for z in attachments):
                outside += 1
                if len(extra) < limit:
                    extra.append([a, b])
            if other is self:
                # glTF can split coincident points along UV and material seams.
                # A touching finger could also be coincident. Flag, never erase.
                points = {tuple(self.verts[i]) for i in self.faces[a]}
                if any(tuple(self.verts[i]) in points for i in self.faces[b]):
                    exact += 1
                elif len(ordinary) < limit:
                    ordinary.append([a, b])
            # The intersection lies within the overlap of the two face boxes.
            # These conservative bounds locate the region, not penetration depth.
            for axis in range(3):
                x = [self.verts[i][axis] for i in self.faces[a]]
                y = [other.verts[i][axis] for i in other.faces[b]]
                lo[axis] = min(lo[axis], max(min(x), min(y)))
                hi[axis] = max(hi[axis], min(max(x), max(y)))
            if len(examples) < limit:
                examples.append([a, b])
        result = dict(objects=[self.name, other.name], pairs=sum(groups.values()),
                      regions=[[*key, count] for key, count in groups.most_common(limit)],
                      example_faces=examples, world_bounds=[lo, hi] if groups else None)
        if attachments:
            result.update(outside_attachment=outside, outside_examples=extra)
        if other is self:
            result.update(coincident_corner_pairs=exact, other_examples=ordinary)
        return result


def report(scene, checks):
    """A pair of exact names selects two surfaces. Repeat a name to check itself."""
    graph = bpy.context.evaluated_depsgraph_get()
    surfaces = {}
    results = []
    for a, b in checks:
        for name in (a, b):
            if name not in surfaces:
                surfaces[name] = Surface(scene.objects[name], graph)
        results.append(surfaces[a].contacts(surfaces[b]))
    return results
