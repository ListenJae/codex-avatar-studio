# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Tailored front, lining and seam from one ordered cut. Blender 4.5+."""
from collections import Counter
from math import isfinite
from operator import index

import bpy
from mathutils import Vector


def boundary(polygons, count):
    """Check directed edges and return closed boundary walks, including armholes."""
    if type(count) is not int or count < 3:
        raise ValueError("Invalid panel vertex count")
    used, directed, patterns = set(), set(), set()
    for face in polygons:
        key = frozenset(face)
        if (len(face) < 3 or len(key) != len(face) or key in patterns
                or min(face) < 0 or max(face) >= count):
            raise ValueError("Check repeated faces, indices and winding")
        patterns.add(key)
        used.update(face)
        for i, a in enumerate(face):
            edge = (a, face[(i+1) % len(face)])
            if edge in directed:
                raise ValueError(f"Duplicate directed edge {edge}. Check pattern orientation")
            directed.add(edge)
    if len(used) != count:
        raise ValueError("Unused points in pattern")
    edges = {(a,b) for a,b in directed if (b,a) not in directed}
    if not edges or any(max(Counter(col).values()) != 1 for col in zip(*edges)):
        raise ValueError("Expected separate, closed boundary walks")
    next_edge = dict(edges)
    loops = []
    while next_edge:
        v = min(next_edge)
        path = []
        while v in next_edge:
            path.append(v)
            v = next_edge.pop(v)
        if v != path[0] or len(path) < 3:
            raise ValueError("Broken perimeter")
        loops.append(path)
    return loops


def _xyz(row):
    out = [Vector(p) for p in row]
    if not all(len(p) == 3 and all(map(isfinite, p)) for p in out):
        raise ValueError("Supply finite 3D coordinates")
    return out


def even_lining(outside, inside, polygons, *, slope=.45, passes=16):
    """Limit abrupt changes of the layer offset, without moving the exterior.

    For an edge of length L, let the offset change by at most slope*L.
    This helps at dense support loops and turns. Inspect remaining folds.
    """
    import numpy as np

    front = np.asarray(_xyz(outside), dtype=float)
    back = np.asarray(_xyz(inside), dtype=float)
    if (front.shape != back.shape or not len(front) or not 0 < slope < 1
            or type(passes) is not int or passes <= 0):
        raise ValueError("Check matched panels, slope and iteration count")
    faces = [tuple(map(index, f)) for f in polygons]
    boundary(faces, len(front))
    edges = sorted({tuple(sorted((i, f[j-1]))) for f in faces for j,i in enumerate(f)})
    a,b = np.array(edges).T
    cap = slope*np.linalg.norm(front[a]-front[b], axis=1)
    delta = back-front
    if np.min(cap) <= 0 or np.min(np.linalg.norm(delta, axis=1)) <= 0:
        raise ValueError("Use nonzero edge lengths and thicknesses")
    for _ in range(passes):
        change = delta[b]-delta[a]
        size = np.linalg.norm(change, axis=1)
        active = np.flatnonzero(size > cap*(1.+1.e-6))
        if not len(active):
            break
        # A simultaneous update avoids bias on mirrored pieces.
        correction = .5*change[active]*(1.-cap[active]/size[active])[:, None]
        total = np.zeros_like(delta)
        np.add.at(total, a[active], correction)
        np.add.at(total, b[active], -correction)
        counts = np.bincount(np.r_[a[active], b[active]], minlength=len(front))
        delta += total/np.maximum(1, counts[:, None])
    return [Vector(row) for row in front+delta]


def _slots(value, count, total):
    slots = [value]*count if isinstance(value, int) else list(value)
    if len(slots) != count or any(type(k) is not int or k < 0 or k >= total for k in slots):
        raise ValueError("Use a material slot or one valid slot per face")
    return slots


def lined_panel(name, outside, inside, polygons, materials, *, outer=0, lining=1, rim=2,
                pattern=None, flip=False, collection=None):
    """Build a two-sided garment with explicit thickness and edge material.

    The halves share vertex order. The first N points are exterior, the
    next N are lining. Outer, lining and rim faces follow in that order.
    Pass one normalized UV per vertex, or one per exterior face corner if
    two pieces share points across a seam. Rim charts are arclength mapped.
    """
    front, back = _xyz(outside), _xyz(inside)
    n = len(front)
    if len(back) != n or any((p-q).length == 0 for p,q in zip(front, back)):
        raise ValueError("Provide two matched panels and nonzero thickness")
    faces = [tuple(map(index, f)) for f in polygons]
    loops = boundary(faces, n)
    mats = list(materials)
    slots = _slots(outer, len(faces), len(mats)) + _slots(lining, len(faces), len(mats))
    edges = sorted((a, loop[(i+1) % len(loop)]) for loop in loops for i,a in enumerate(loop))
    slots.extend(_slots(rim, len(edges), len(mats)))
    cuts = faces + [tuple(k+n for k in reversed(f)) for f in faces]
    cuts.extend((b, a, a+n, b+n) for a, b in edges)
    coords = front + back
    uv = []
    if pattern is not None:
        uv0 = [tuple(map(float, p)) for p in pattern]
        if any(len(p) != 2 or not all(0 <= c <= 1 for c in p) for p in uv0):
            raise ValueError("Pattern UV must be normalized")
        if len(uv0) == n:
            uv0 = [uv0[i] for f in faces for i in f]
        if len(uv0) != sum(map(len, faces)):
            raise ValueError("Supply one UV per point or per outer face corner")
        j = 0
        for f in faces:
            uv.append(uv0[j:j+len(f)])
            j += len(f)
        for f in list(uv):
            uv.append(list(reversed(f)))
        uv = [[(.015+.50*(i >= len(faces))+.47*u, .115+.87*v) for u,v in face]
              for i,face in enumerate(uv)]
        hem = {}
        dy = .09/len(loops)
        for i, loop in enumerate(loops):
            segments = list(zip(loop, loop[1:]+loop[:1]))
            lengths = [(front[b]-front[a]).length for a,b in segments]
            total = sum(lengths)
            if not min(lengths) > 0 or not isfinite(total):
                raise ValueError("Invalid perimeter length")
            top, low = .01+dy*(i+.87), .01+dy*(i+.13)
            start = .015
            for ab, span in zip(segments, lengths):
                end = start + .97*span/total
                hem[ab] = [(end,top),(start,top),(start,low),(end,low)]
                start = end
        uv.extend(hem[edge] for edge in edges)
    if flip:
        cuts = [f[::-1] for f in cuts]
        uv = [f[::-1] for f in uv]
    mesh = bpy.data.meshes.new(name)
    try:
        mesh.from_pydata(coords, [], cuts)
        if mesh.validate() or any(f.area <= 0 for f in mesh.polygons):
            raise ValueError(f"{name}: collapsed faces. Check the two layer profiles")
        # The outside normal should point from lining to shell; the lining
        # must point the other way. Compare both, even if the seam is manifold.
        mesh.calc_loop_triangles()
        for tri in mesh.loop_triangles:
            i = tri.polygon_index
            if i >= 2*len(faces):
                continue
            direction = sum((coords[k]-coords[(k+n)%(2*n)] for k in tri.vertices), Vector())
            if tri.normal.dot(direction) <= 0.:
                side = "outer" if i < len(faces) else "lining"
                raise ValueError(f"{name}: reversed {side} face {i%len(faces)}. Check flip and offset")
        for mat in mats:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", slots)
        for face in mesh.polygons:
            face.use_smooth = True
        if uv:
            layer = mesh.uv_layers.new(name="UVMap")
            layer.data.foreach_set("uv", [x for f in uv for p in f for x in p])
        mesh.update()
    except Exception:
        bpy.data.meshes.remove(mesh)
        raise
    obj = bpy.data.objects.new(name, mesh)
    (collection or bpy.context.collection).objects.link(obj)
    return obj
