# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Optional building blocks for a character-specific Blender script.

Supply every measurement from the current drawings. This module has no avatar
preset, file access, automatic rig, or side effects on import.
"""
import math

import bpy
from mathutils import Vector


def _point(value):
    p = Vector(value)
    if len(p) != 3 or not all(math.isfinite(v) for v in p):
        raise ValueError("Expected a finite 3D point")
    return p


def section(z, left, right, front, back, *, center=(0, 0), count=48):
    """Horizontal section. L is +X, front is -Y. The UV seam starts at the back."""
    if count < 4 or count % 4:
        raise ValueError("Use a multiple of four for count")
    if not all(math.isfinite(d) and d > 0 for d in (left, right, front, back)):
        raise ValueError("Use positive distances from the local center")
    cx, cy = center
    ring = []
    for i in range(count):
        angle = math.tau * i / count
        x, y = -math.sin(angle), math.cos(angle)
        ring.append(_point((cx + x * (left if x > 0 else right),
                            cy + y * (back if y > 0 else front), z)))
    return ring


def loft(rings, stations, *, corners=()):
    """Interpolate corresponding columns of artist-defined 3D sections.

    Station k is the exact ring k. Smooth segments are uniform cubic Hermite
    with centered tangents. A station named in corners has a separate chord
    on each side. Pass extra guide rings beyond the returned span to control
    entry and exit slopes. The input units, topology and seam are unchanged.
    """
    rows = [[_point(p) for p in ring] for ring in rings]
    if len(rows) < 2 or len(rows[0]) < 2 or any(len(row) != len(rows[0]) for row in rows):
        raise ValueError("Supply matching ordered rows of 3D points")
    stops = list(stations)
    if (not stops or not all(0 <= t <= len(rows)-1 for t in stops)
            or any(b <= a for a, b in zip(stops, stops[1:]))):
        raise ValueError("Specify increasing stations inside the source range")
    corners = set(corners)
    if any(type(k) is not int or k < 0 or k >= len(rows) for k in corners):
        raise ValueError("Corners must be indices of existing rings")
    result = []
    for t in stops:
        i = min(int(t), len(rows)-2)
        r = t-i
        if r in (0., 1.):
            result.append([p.copy() for p in rows[int(t)]])
            continue
        row = []
        for k, (a, b) in enumerate(zip(rows[i], rows[i+1])):
            u = .5*(b-rows[i-1][k]) if i and i not in corners else b-a
            v = .5*(rows[i+2][k]-a) if i+2 < len(rows) and i+1 not in corners else b-a
            row.append(_point(a.lerp(b, r*r*(3.-2.*r)) + u*(r*(1.-r)**2) + v*(r*r*(r-1.))))
        result.append(row)
    return result


def lock_sections(points, widths, depths, *, axis, count=10):
    """Sweep full widths and thicknesses along one root-to-tip guide.

    Transport the width direction along the guide to keep a curved lock
    from abruptly flipping. Keep both ends nonzero for editable topology.
    """
    path = [_point(p) for p in points]
    if len(path) < 2 or not len(path) == len(widths) == len(depths) or count < 3:
        raise ValueError("Supply a width and thickness at every guide point")
    if not all(math.isfinite(d) and d > 0 for d in [*widths, *depths]):
        raise ValueError("Width and thickness must stay positive")
    edges = [b - a for a, b in zip(path, path[1:])]
    if any(d.length < 1e-8 for d in edges):
        raise ValueError("Remove duplicate guide points")
    edges = [edge.normalized() for edge in edges]
    u = _point(axis)
    previous = None
    rings = []
    for i, (center, width, depth) in enumerate(zip(path, widths, depths)):
        direction = edges[max(0, i - 1)] + edges[min(i, len(edges) - 1)]
        if direction.length < 1e-5:
            raise ValueError("Split an abrupt reversal into separate guides")
        direction.normalize()
        if previous is not None:
            u = previous.rotation_difference(direction) @ u
        u -= direction * u.dot(direction)
        if u.length < 1e-7:
            raise ValueError("Choose a width axis perpendicular to the root tangent")
        u.normalize()
        v = direction.cross(u)
        ring = []
        for j in range(count):
            a = math.tau * j / count
            ring.append(center + u * (width * .5 * math.cos(a)) + v * (depth * .5 * math.sin(a)))
        rings.append(ring)
        previous = direction
    return rings


def surface(name, rows, *, wrap=True, flip=False, collection=None):
    """Join ordered rows with quads. Leave ends open for fitting and connections.

    Pass wrap=False for an open panel. Use corresponding vertex indices in
    every row. UVs use mean travel between rows and a seam at column 0.
    """
    rows = [[_point(p) for p in row] for row in rows]
    if len(rows) < 2:
        raise ValueError("Supply at least two rows")
    width = len(rows[0])
    if width < (3 if wrap else 2) or any(len(row) != width for row in rows):
        raise ValueError("All rows need the same number of points")
    edges = width if wrap else width - 1
    vertices = [p for row in rows for p in row]
    lengths = [0.0]
    for a, b in zip(rows, rows[1:]):
        step = sum((p - q).length for p, q in zip(a, b)) / width
        lengths.append(lengths[-1] + step)
    if lengths[-1] <= 0:
        raise ValueError("Rows overlap")
    faces, uvs = [], []
    for i in range(len(rows) - 1):
        s, t = lengths[i] / lengths[-1], lengths[i + 1] / lengths[-1]
        for j in range(edges):
            a = i * width + j
            b = i * width + (j + 1) % width
            corners = (a, b, b + width, a + width)
            p, q, r, v = (vertices[k] for k in corners)
            n0, n1 = (q - p).cross(r - p), (r - p).cross(v - p)
            if n0.length == 0 or n1.length == 0 or n0.dot(n1) <= 0:
                raise ValueError(f"Collapsed or folded quad at row {i}, column {j}")
            left, right = j / edges, (j + 1) / edges
            coords = ((left, s), (right, s), (right, t), (left, t))
            faces.append(corners[::-1] if flip else corners)
            uvs.extend(coords[::-1] if flip else coords)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    layer = mesh.uv_layers.new(name="UVMap")
    for loop, uv in zip(layer.data, uvs):
        loop.uv = uv
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    target = collection if collection is not None else bpy.context.collection
    target.objects.link(obj)
    return obj
