"""Inspect evaluated Blender mesh contacts in world space. No geometry changes."""
from collections import Counter

import bpy
from mathutils.bvhtree import BVHTree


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
        self.groups = [max(((g.weight, ev.vertex_groups[g.group].name) for g in v.groups),
                           default=(0., "-"))[1] for v in ev.data.vertices]
        self.tree = BVHTree.FromPolygons(self.verts, self.faces)

    def region(self, face):
        return Counter(self.groups[v] for v in self.faces[face]).most_common(1)[0][0]

    def gap(self, source, target):
        """Smallest sampled vertex-to-face gap between two dominant group sets."""
        faces = [f for f in self.faces if all(self.groups[v] in target for v in f)]
        points = [p for p, key in zip(self.verts, self.groups) if key in source]
        if not faces or not points or set(source) & set(target):
            raise ValueError("Use nonempty, disjoint and existing groups")
        tree = BVHTree.FromPolygons(self.verts, faces)
        return min(tree.find_nearest(p)[-1] for p in points)

    def contacts(self, other=None, limit=8):
        """Candidate face pairs. Local fold-overs sharing a vertex are excluded."""
        other = other or self
        groups = Counter()
        examples = []
        for a, b in self.tree.overlap(other.tree):
            if other is self and (a >= b or not set(self.faces[a]).isdisjoint(self.faces[b])):
                continue
            groups[(self.region(a), other.region(b))] += 1
            if len(examples) < limit:
                examples.append([a, b])
        return dict(objects=[self.name, other.name], pairs=sum(groups.values()),
                    regions=[[*key, count] for key, count in groups.most_common(limit)],
                    example_faces=examples)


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
