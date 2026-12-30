# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Find candidate hair centerline crossings on evaluated Blender surfaces.

Use the open control polygon or uniform open Catmull-Rom centerlines
with linearly interpolated point radii in world units.
"""
from fnmatch import fnmatchcase

import bpy
import numpy as np


def select(scene, rules):
    """Pairs of object-name globs, first CURVES then MESH."""
    if not isinstance(rules, list):
        raise ValueError("fibres expects an array of [hair pattern, mesh pattern]")
    found = set()
    for row in rules:
        if not isinstance(row, list) or len(row) != 2 or any(not isinstance(x, str) or not x for x in row):
            raise ValueError(f"Use [hair pattern, mesh pattern], got {row!r}")
        hair, surfaces = ([o.name for o in scene.objects if o.type == tp and fnmatchcase(o.name, p)]
                          for p, tp in zip(row, ["CURVES", "MESH"]))
        if not hair or not surfaces:
            raise ValueError(f"No match for fibre pair {row!r}")
        found.update((a, b) for a in hair for b in surfaces)
    return sorted(found)


def _proximity(tree, p, q, a, b, tolerance, bend=None):
    """Search along a tapered segment. An unexamined interval can approach
    a surface by at most half its length from its midpoint. A positive
    residual within tolerance marks an unresolved near miss, not penetration.
    """
    speed = float(np.linalg.norm(q-p))
    if bend is not None:
        c, d = bend
        # A cubic's derivative is in the convex hull of these three vectors.
        speed = float(3*max(np.linalg.norm(v) for v in (c-p, d-c, q-d)))
    stack = [(0., 1., 0)]
    maybe = None
    steps = 0
    while stack:
        steps += 1
        u, v, depth = stack.pop()
        t = .5*(u+v)
        if bend is None:
            pos = p+t*(q-p)
        else:
            s = 1.-t
            pos = s**3*p + 3*s*s*t*c + 3*s*t*t*d + t**3*q
        radius = a+t*(b-a)
        uncertainty = .5*(v-u)*(speed+abs(b-a))
        hit, _, face, gap = tree.find_nearest(pos, radius+uncertainty+1.e-8)
        if hit is None:
            continue
        margin = float(gap-radius)
        if margin > uncertainty+1.e-8:
            continue
        if margin <= 0:
            return hit, face, margin, t, False
        if uncertainty <= tolerance or depth >= 24 or steps > 4096:
            if maybe is None or margin < maybe[2]:
                maybe = hit, face, margin, t, True
            continue
        stack.extend(((t,v,depth+1), (u,t,depth+1)))
    return maybe


class Bundle:
    """One evaluated object. Supply visible hair, or a deliberate preview sample."""
    def __init__(self, obj, graph=None):
        if obj.type != "CURVES" or not obj.visible_get():
            raise ValueError(f"Use a visible hair curves object: {obj.name}")
        ev = obj.evaluated_get(graph or bpy.context.evaluated_depsgraph_get())
        data = ev.data
        n, m = len(data.points), len(data.curves)
        if n < 2 or not m:
            raise ValueError(f"No evaluated hair in {obj.name}")
        points = np.empty((n, 3), dtype=np.float32)
        data.attributes["position"].data.foreach_get("vector", points.ravel())
        starts = np.empty(m+1, dtype=np.int32)
        data.curve_offset_data.foreach_get("value", starts)
        if starts[0] != 0 or starts[-1] != n or np.any(np.diff(starts) < 2):
            raise ValueError(f"Invalid or single-point hair in {obj.name}")
        world = np.asarray(ev.matrix_world)
        xyz = points @ world[:3, :3].T + world[:3, 3]
        if not np.isfinite(xyz).all():
            raise ValueError(f"Nonfinite hair positions in {obj.name}")
        self.name, self.positions, self.starts = obj.name, xyz, starts
        self.low, self.high = xyz.min(0), xyz.max(0)
        self.bounds = None
        self.radius = None
        self.handles = None
        attr = data.attributes.get("radius")
        if attr and attr.domain == "POINT" and attr.data_type == "FLOAT":
            raw = np.empty(n, dtype=np.float32)
            attr.data.foreach_get("value", raw)
            if not np.isfinite(raw).all() or np.min(raw) < 0:
                raise ValueError(f"Check radii on {obj.name}")
            # A circular upper bound also covers nonuniform scale and shear.
            self.radius = raw.astype(float)*np.linalg.norm(world[:3, :3], ord=2)

    def _cubic(self):
        if self.handles is not None:
            return self.handles
        pts = self.positions
        # Tangent / 3 gives the offset of each cubic Bezier handle. The
        # end points of each open strand use a repeated neighbor.
        h = np.zeros_like(pts)
        h[1:-1] = pts[2:]-pts[:-2]
        first, last = self.starts[:-1], self.starts[1:]-1
        h[first] = pts[first+1]-pts[first]
        h[last] = pts[last]-pts[last-1]
        self.handles = h/6.
        return self.handles

    def crosses(self, surface, limit=8, *, clearance=None, tolerance=.00002, catmull=False):
        """Check centerlines, optionally accounting for radius plus clearance."""
        result = dict(objects=[self.name, surface.name], strands=len(self.starts)-1,
                      crossings=0, grazes=0, uncertain=0, hit_strands=0, examples=[])
        pad = 0.
        if clearance is not None:
            if self.radius is None:
                raise ValueError(f"{self.name}: explicit point radius required for clearance")
            if not 0 <= clearance < np.inf or not 0 < tolerance < np.inf:
                raise ValueError("Use nonnegative margin and a positive tolerance")
            pad = float(self.radius.max()+clearance)
        if type(catmull) is not bool or (catmull and clearance is None):
            raise ValueError("Catmull-Rom proximity requires a clearance")
        if catmull:
            h = self._cubic()
            pad += float(np.max(np.abs(h)))
        lo, hi = (np.asarray(x) for x in surface.bounds)
        if np.any(lo-pad > self.high) or np.any(hi+pad < self.low):
            return result
        xyz = self.positions
        if self.bounds is None:
            self.bounds = (np.minimum(xyz[:-1], xyz[1:]), np.maximum(xyz[:-1], xyz[1:]))
        a, b = self.bounds
        candidates = np.all((a <= hi+pad) & (b >= lo-pad), axis=1)
        # Never connect a tip to the root of the next strand.
        candidates[self.starts[1:-1]-1] = False
        seen = set()
        for i in np.flatnonzero(candidates):
            p = xyz[i]
            v = xyz[i+1]-p
            length = float(np.linalg.norm(v))
            hit, extra = None, {}
            if not catmull and length > 1.e-10:
                hit, _, face, _ = surface.tree.ray_cast(p, v/length, length)
            if hit is not None:
                result["crossings"] += 1
            elif clearance is not None:
                bend = (p+h[i], xyz[i+1]-h[i+1]) if catmull else None
                found = _proximity(surface.tree, p, xyz[i+1], self.radius[i]+clearance,
                                   self.radius[i+1]+clearance, tolerance, bend)
                if found is None:
                    continue
                hit, face, margin, along, uncertain = found
                extra = dict(residual=margin, along=along, uncertain=uncertain)
                result["uncertain" if uncertain else "grazes"] += 1
            else:
                continue
            row = int(self.starts.searchsorted(i, side="right"))-1
            seen.add(row)
            if len(result["examples"]) < limit:
                result["examples"].append(dict(strand=row, point=int(i-self.starts[row]),
                                               face=face, world=list(hit), **extra))
        result["hit_strands"] = len(seen)
        return result


def inspect(scene, pairs, surfaces, graph, **options):
    hits = []
    current, bundle = None, None
    for name, target in pairs:
        if name != current:
            bundle = Bundle(scene.objects[name], graph)
            current = name
        row = bundle.crosses(surfaces[target], **options)
        if row["hit_strands"]:
            hits.append(row)
    return hits
