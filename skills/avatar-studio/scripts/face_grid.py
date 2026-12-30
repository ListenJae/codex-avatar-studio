# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Build connected horizontal face rings with independent lid and lip margins.

Columns start at the back seam, proceeding past -X, front, +X and back.
Add horizontal sections from crown to chin. Front is -Y in Blender.
The drawing determines every ring, opening and depth, including asymmetry.
"""
from dataclasses import dataclass
from math import cos, isfinite, pi, sin


def _point(p):
    x, y, z = map(float, p)
    if not all(map(isfinite, (x, y, z))):
        raise ValueError("Nonfinite face point")
    return (x, y, z)


def section(count, z, *, left, right, front, back, center=(0., 0.), curvature=2., sculpt=None):
    """Four positive radii from center. Left means character left (+X).

    Optional sculpt(column, xyz) returns an adjusted XYZ. Curvature changes
    the anterior section only. Fix the back seam before cutting margins.
    """
    if type(count) is not int or count < 8 or count % 4:
        raise ValueError("Use a multiple of four columns")
    if not all(isfinite(x) and x > 0 for x in (left, right, front, back, curvature)):
        raise ValueError("Use finite positive radii and curvature")
    x0, y0 = center
    out = []
    for i in range(count):
        a = (2*i/count - 1)*pi
        u = sin(a)
        x = x0 + u*(left if u >= 0 else right)
        y = y0-back*cos(a) if cos(a) < 0 else y0-front*max(0., 1-abs(u)**curvature)**.5
        p = _point((x, y, z))
        out.append(_point(sculpt(i, p)) if sculpt else p)
    return out


@dataclass(frozen=True)
class Margin:
    """Two edges have common corners and independent interior vertices."""
    upper: tuple
    lower: tuple

    @property
    def loop(self):
        return self.upper + self.lower[-2:0:-1]


class FaceGrid:
    """Append-only mesh builder. A split stays open until the artist fits inner geometry."""
    def __init__(self, columns):
        if type(columns) is not int or columns < 8:
            raise ValueError("Use at least eight columns")
        self.columns = columns
        self.points = []
        self.faces = []
        self.rows = []
        self.margins = {}
        self._split = False
        self._finished = False

    def add(self, ring):
        """Return global vertex indices. Save the rows near each feature for shape keys."""
        points = [_point(p) for p in ring]
        if self._finished or len(points) != self.columns:
            raise ValueError("Use a complete ring on an unfinished grid")
        start = len(self.points)
        row = tuple(range(start, start+self.columns))
        self.points.extend(points)
        if self.rows:
            prev = self.rows[-1]
            for i in range(self.columns):
                j = (i+1) % self.columns
                self.faces.append((prev[i], row[i], row[j], prev[j]))
        else:
            self.faces.append(row)
        self.rows.append(row)
        self._split = False
        return row

    def split(self, openings):
        """After adding the upper margin ring, define {name: (first_corner, lower_interior_points)}.

        Each position replaces one interior column. Outside the spans, the
        lower ring reuses the preceding ring. No polygons cover the holes.
        Cut both eyes in the same call. Columns must not cross the seam.
        """
        if self._finished or len(self.rows) < 2 or self._split or not openings:
            raise ValueError("Split a new interior ring")
        spans = []
        for name, (start, values) in openings.items():
            pts = [_point(p) for p in values]
            end = start+1+len(pts) if type(start) is int else -1
            if (not isinstance(name, str) or not name or name in self.margins or not pts
                    or type(start) is not int or not 0 <= start < end < self.columns):
                raise ValueError("Each opening needs a new name and two corners in one ring")
            spans.append((start, end, name, pts))
        spans.sort()
        if any(a[1] >= b[0] for a, b in zip(spans, spans[1:])):
            raise ValueError("Opening spans may not overlap or share corners")
        upper = self.rows[-1]
        row = list(upper)
        for start, end, key, points in spans:
            first = len(self.points)
            self.points.extend(points)
            row[start+1:end] = range(first, first+len(points))
            self.margins[key] = Margin(upper[start:end+1], tuple(row[start:end+1]))
        self.rows.append(tuple(row))
        self._split = True
        return self.rows[-1]

    def finish(self):
        if self._finished or self._split or len(self.rows) < 2:
            raise ValueError("Close once, after at least two whole rings")
        self.faces.append(self.rows[-1][::-1])
        self._finished = True
        return self.points, self.faces

    def fair(self, weights, *, passes, max_travel):
        """Smooth rings using spacing-aware displacements.

        Weights are 0..1 per vertex. The end rings and all
        opening margins are pinned. The displacement of each vertex
        is capped from the starting shape, not just limited per iteration.
        """
        import numpy as np
        if type(passes) is not int or passes < 1 or not 0 < max_travel < float("inf"):
            raise ValueError("Use a positive pass count and travel limit")
        coeff = np.array(weights, dtype=float)
        if (coeff.shape != (len(self.points),) or not np.all((0 <= coeff) & (coeff <= 1))
                or len(self.rows) < 3):
            raise ValueError("Supply 0..1 per vertex on a grid with at least three rings")
        indices = np.asarray(self.rows, dtype=int)
        fixed = set(self.rows[0]) | set(self.rows[-1])
        for rim in self.margins.values():
            fixed.update(rim.loop)
        coeff[list(fixed)] = 0.
        start = np.asarray(self.points, dtype=float)
        current = start.copy()
        k = coeff[:, None]
        left, right, up, down = [np.arange(len(self.points)) for _ in range(4)]
        left[indices] = np.roll(indices, 1, 1)
        right[indices] = np.roll(indices, -1, 1)
        # Reused columns next to an opening have one shared ring. Skip the
        # repeated index, so smoothing can flow through the cheek and nape.
        prev, nxt = indices[:-1], indices[1:]
        jumps = prev != nxt
        down[prev[jumps]] = nxt[jumps]
        up[nxt[jumps]] = prev[jumps]

        def norm(x):
            return np.linalg.norm(x, axis=-1, keepdims=True)

        def step(a, b):
            # A straight segment is a fixed point, even with non-uniform samples.
            left, right = a-current, b-current
            u, v = norm(left), norm(right)
            den = u+v
            return (left*v+right*u)/np.where(den > 0, den, 1.)

        for _ in range(passes):
            dx = step(current[left], current[right])
            dy = step(current[up], current[down])
            proposed = (current-start)+.5*(dx+dy)*k
            current = start + proposed/np.maximum(1., norm(proposed)/max_travel)
        if not np.isfinite(current).all():
            raise ValueError("Unstable ring coordinates")
        for i, p in enumerate(current):
            if coeff[i]:
                self.points[i] = tuple(p)
        return float(norm(current-start).max())

    def uvs(self):
        """UVs in face loop order. Back seam and two caps use separate islands."""
        if not self._finished:
            raise ValueError("Finish the cage before assigning UVs")
        from math import dist
        stations = [0.]
        for a, b in zip(self.rows, self.rows[1:]):
            distances = [dist(self.points[i], self.points[j]) for i, j in zip(a, b) if i != j]
            stations.append(stations[-1]+sum(distances)/len(distances))
        if stations[-1] <= 0:
            raise ValueError("Coincident rings")
        uv = {}
        for ring, travel in zip(self.rows, stations):
            v = 1.-.83*travel/stations[-1]
            for j, idx in enumerate(ring):
                u = j/self.columns
                uv[idx] = u, v if idx not in uv else .5*(v+uv[idx][1])
        out = []
        for index, face in enumerate(self.faces):
            end = len(face) == 4 and any(uv[k][0] == 0 for k in face) and any(uv[k][0] > .5 for k in face)
            for k in face:
                u, v = uv[k]
                if index in (0, len(self.faces)-1):
                    cx = .1 if index == 0 else .3
                    out.append((cx+.072*sin(2*pi*u), .08+.072*cos(2*pi*u)))
                else:
                    out.append((1. if end and u == 0. else u, v))
        return out

    def object(self, name, *, collection=None):
        """Optional Blender mesh with polygon-corner UVs and a split back seam."""
        import bpy
        if not self._finished:
            self.finish()
        coords = self.uvs()
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.points, [], self.faces)
        mesh.update()
        layer = mesh.uv_layers.new(name="Face")
        for poly in mesh.polygons:
            poly.use_smooth = True
        for loop, uv in zip(layer.data, coords):
            loop.uv = uv
        obj = bpy.data.objects.new(name, mesh)
        (collection or bpy.context.collection).objects.link(obj)
        return obj
