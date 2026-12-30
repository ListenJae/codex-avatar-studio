# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Compare two poses in calibrated world coordinates in a Blender QA session."""
from pathlib import Path
import re

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

_HEADER = re.compile(rb"ply\nformat binary_little_endian 1.0\nelement vertex ([0-9]+)\n"
                     rb"property float x\nproperty float y\nproperty float z\n"
                     rb"element face ([0-9]+)\nproperty list uchar uint vertex_indices\nend_header\n")


class Sample:
    """Posed triangle soup for one anatomical region. No auto-alignment."""
    def __init__(self, vertices, faces):
        v = np.asarray(vertices, dtype="f4")
        f = np.asarray(faces)
        if v.ndim != 2 or v.shape[1] != 3 or not len(v) or not np.isfinite(v).all():
            raise ValueError("Expected nonempty, finite XYZ")
        if (f.ndim != 2 or f.shape[1] != 3 or not len(f) or f.dtype.kind not in "ui"
                or f.min() < 0 or f.max() >= len(v)):
            raise ValueError("Expected in-range triangles")
        self.v, self.f = v, f
        self.tree = BVHTree.FromPolygons(v.tolist(), f.tolist(), all_triangles=True)

    @classmethod
    def ply(cls, path):
        """Read only the exact little-endian triangle format of three_surface.mjs."""
        raw = Path(path).read_bytes()
        header = _HEADER.match(raw)
        if not header:
            raise ValueError("Unexpected header")
        n, m = map(int, header.groups())
        if header.end()+12*n+13*m != len(raw):
            raise ValueError("Wrong byte count")
        v = np.frombuffer(raw, "<f4", 3*n, header.end()).reshape(n, 3)
        f = np.frombuffer(raw, [("n", "u1"), ("ids", "<u4", (3,))], m, header.end()+12*n)
        if not np.all(f["n"] == 3):
            raise ValueError("Only triangle lists are supported")
        return cls(v, f["ids"])

    @classmethod
    def evaluated(cls, meshes, graph=None):
        """Sample explicit Blender meshes after the caller has set pose and skin."""
        graph = graph or bpy.context.evaluated_depsgraph_get()
        points, triangles, offset = [], [], 0
        for obj in meshes:
            if obj.type != "MESH":
                raise ValueError(f"{obj.name} is not a mesh")
            ev = obj.evaluated_get(graph)
            data = ev.data
            v = np.empty(len(data.vertices)*3, dtype="f4")
            data.vertices.foreach_get("co", v)
            data.calc_loop_triangles()
            f = np.empty(len(data.loop_triangles)*3, dtype="i4")
            data.loop_triangles.foreach_get("vertices", f)
            if not len(f):
                raise ValueError(f"{obj.name} has no evaluated triangles")
            matrix = np.asarray(ev.matrix_world, dtype="f8")
            points.append(v.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3])
            triangles.append(f.reshape(-1, 3)+offset)
            offset += len(v)//3
        if not triangles:
            raise ValueError("No source meshes")
        return cls(np.vstack(points), np.vstack(triangles))

    def distances(self, other, *, centroids=True):
        """Unsigned, one-way vertex and optional triangle-centre samples in scene units.

        This is not an exact Hausdorff distance or a correspondence test.
        """
        points = self.v[np.unique(self.f)]
        if centroids:
            points = np.vstack((points, self.v[self.f].mean(axis=1)))
        distances = np.empty(len(points), dtype="f8")
        nearest = other.tree.find_nearest
        for i, p in enumerate(points.tolist()):
            hit = nearest(p)
            if hit[0] is None:
                raise ValueError("No nearest surface")
            distances[i] = hit[3]
        if not np.isfinite(distances).all():
            raise ValueError("Non-finite distance")
        k = int(distances.argmax())
        near, _, face, distance = nearest(points[k].tolist())
        return dict(samples=len(points), median=float(np.median(distances)),
                    p95=float(np.percentile(distances, 95)), maximum=float(distance),
                    start=points[k].tolist(), end=list(near), face=int(face))

    def compare(self, other, **options):
        return dict(forward=self.distances(other, **options),
                    reverse=other.distances(self, **options))

    def protect(self, faces, *, margin=0., expand=1.):
        """Bounding balls [x,y,z,r] around rest triangles to preserve during reduction.

        Supply triangle IDs from posed samples of this same mesh and order.
        A positive margin, in scene units, also covers neighbouring vertices.
        Check the new reduction again, since this mask only protects vertices.
        """
        if not (np.isfinite(margin) and margin >= 0. and np.isfinite(expand) and expand >= 1.):
            raise ValueError("Bad expansion or margin")
        ids = np.asarray(faces)
        if not ids.size:
            return []
        if ids.dtype.kind not in "iu" or ids.min() < 0 or ids.max() >= len(self.f):
            raise ValueError("Expected rest triangle indices")
        tri = self.v[self.f[np.unique(ids)]].astype("f8")
        center = tri.mean(axis=1)
        radius = np.linalg.norm(tri-center[:, None, :], axis=2).max(axis=1)
        return np.column_stack((center, radius*expand+margin)).tolist()

    def topology(self, *, limit=8):
        """Count overlaps and edges both with raw IDs and equal XYZ corners.

        Equal positions can be either split streams or real contact. This
        operation never edits the mesh or treats a candidate as safe.
        """
        points, labels = np.unique(self.v, axis=0, return_inverse=True)
        joined = labels.reshape(-1)[self.f]

        def edges(faces):
            sides = np.stack((faces, faces[:, [1, 2, 0]]), axis=-1)
            _, counts = np.unique(np.sort(sides.reshape(-1, 2), axis=1), axis=0, return_counts=True)
            return dict(boundary=int(np.sum(counts == 1)), multiple=int(np.sum(counts > 2)))

        def nonadjacent(pairs, faces):
            a, b = pairs.T
            return pairs[~(faces[a, :, None] == faces[b, None, :]).any(axis=(1, 2))]

        pairs = np.array(self.tree.overlap(self.tree), dtype="i4").reshape(-1, 2)
        pairs = nonadjacent(pairs[pairs[:, 0] < pairs[:, 1]], self.f)
        distinct = nonadjacent(pairs, joined)
        return dict(points=len(self.v), distinct_points=len(points),
                    raw_edges=edges(self.f), coincident_edges=edges(joined),
                    pairs=len(pairs), coincident_corner_pairs=len(pairs)-len(distinct),
                    other_examples=distinct[:limit].tolist())

class ContactSweep:
    """Collect posed intersections on a fixed topology and find rest patches to pin.

    Supply one Sample per region in a common coordinate system. A self-test uses
    the same region name twice. A split corner is only counted separately if
    the *same* two indices coincide in both neutral and current coordinates.
    Such candidates still require inspection. No automatic welding or tolerance.
    """
    def __init__(self, rest, pairs, *, attachments=None):
        self.rest = dict(rest)
        self.pairs = []
        self.frames = {}
        self.hits, self.splits = {}, {}
        seen = set()
        for a, b in pairs:
            if a not in self.rest or b not in self.rest:
                raise ValueError(f"Missing region in {a!r}, {b!r}")
            if frozenset((a, b)) in seen:
                raise ValueError(f"Duplicate check {a!r}, {b!r}")
            seen.add(frozenset((a, b)))
            self.pairs.append((a, b))
        active = {name for pair in self.pairs for name in pair}
        if not active or active != self.rest.keys():
            raise ValueError("Specify at least one check for every region")

        self.attachments = {}
        if attachments is not None:
            from types import SimpleNamespace
            from mesh_audit import Attachment
            from pose_sweep import attachment_rows

            def surface(k):
                item = self.rest[k]
                return SimpleNamespace(name=k, verts=item.v, faces=item.f, tree=item.tree)

            for (a, b), areas in attachment_rows(self.pairs, attachments).items():
                self.attachments[a, b] = [
                    Attachment(surface(a), surface(b), center, radius)
                    for center, radius in areas]

    @staticmethod
    def _internal(base, posed):
        pairs = np.asarray(posed.tree.overlap(posed.tree), dtype="i4").reshape(-1, 2)
        pairs = pairs[pairs[:, 0] < pairs[:, 1]]
        a, b = pairs.T
        full = pairs[~(posed.f[a, :, None] == posed.f[b, None, :]).any(axis=(1, 2))]
        if not len(full):
            return full, full
        a, b = full.T
        lhs, rhs = posed.f[a, :, None], posed.f[b, None, :]
        same = (base.v[lhs] == base.v[rhs]).all(axis=-1)
        same &= (posed.v[lhs] == posed.v[rhs]).all(axis=-1)
        aliases = same.any(axis=(1, 2))
        return full[~aliases], full[aliases]

    def test(self, name, parts, *, moving=(), epsilon=0., examples=4):
        """Compare topology, verify expected movement, then check each pair."""
        if not isinstance(name, str) or not name or name in self.frames:
            raise ValueError("Supply a unique, nonempty pose name")
        if self.rest.keys() != parts.keys():
            raise ValueError("Regions differ from neutral")
        if not (epsilon >= 0. and np.isfinite(epsilon) and
                isinstance(examples, int) and examples >= 0):
            raise ValueError("Invalid tolerance or sample count")
        for key, base in self.rest.items():
            item = parts[key]
            if base.v.shape != item.v.shape or not np.array_equal(base.f, item.f):
                raise ValueError(f"Topology changed in {key}")
        for key in moving:
            if key not in parts:
                raise ValueError(f"Unknown region {key}")
            base = self.rest[key]
            delta = (parts[key].v-base.v)[np.unique(base.f)]
            if np.max(np.linalg.norm(delta, axis=1)) <= epsilon:
                raise ValueError(f"No motion in {key} at {name}")
        frame = []
        for a, b in self.pairs:
            if a == b:
                hits, splits = self._internal(self.rest[a], parts[a])
            else:
                hits = np.asarray(parts[a].tree.overlap(parts[b].tree), dtype="i4").reshape(-1, 2)
                splits = np.empty((0, 2), dtype="i4")
            row = dict(a=a, b=b, pairs=len(hits)+len(splits), shared_corners=len(splits))
            if (a, b) in self.attachments:
                zones = self.attachments[a, b]
                outside = [pair.tolist() for pair in hits
                           if not any(zone.contains(*pair) for zone in zones)]
                row.update(outside_attachment=len(outside), outside_examples=outside[:examples])
            for pairs, dest, label in ((hits, self.hits, "examples"),
                                       (splits, self.splits, "corner_examples")):
                if len(pairs):
                    row[label] = pairs[:examples].tolist()
                    for key, ids in zip((a, b), pairs.T):
                        dest.setdefault(key, set()).update(ids.tolist())
            frame.append(row)
        self.frames[name] = frame
        return frame

    def protect(self, *, include_corners=False, **options):
        """Return rest patches on both sides, including intentional joins."""
        if not self.frames:
            raise ValueError("Test a pose before requesting patches")
        result = {}
        for key, sample in self.rest.items():
            ids = set(self.hits.get(key, ()))
            if include_corners:
                ids.update(self.splits.get(key, ()))
            if ids:
                result[key] = sample.protect(sorted(ids), **options)
        return result
