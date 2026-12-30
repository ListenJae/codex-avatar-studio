# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Choose one fixed pair of triangles per quad over a set of deformed poses.

Run with NumPy, e.g. inside Blender. The mapping to the original quad corners
also permits applying the same permutation to split normals, UVs and colors.
"""
import numpy as np


def split_quads(quads, poses):
    """Return fixed triangles, loop indices and the weakest score per quad.

    Pose arrays are XYZ in one consistent vertex order. The score penalizes
    disagreement between the two normals and sliver triangles. A negative
    score flags a fold larger than 90 degrees or a collapsed triangle.
    Check self-intersections separately.
    """
    quads = np.asarray(quads)
    if (quads.ndim != 2 or quads.shape[1] != 4 or not len(quads)
            or quads.dtype.kind not in "iu" or quads.min() < 0
            or np.any(np.diff(np.sort(quads, axis=1), axis=1) == 0)):
        raise ValueError("Expected a nonempty array of four distinct indices per face")
    size = None
    peak = np.full((2, len(quads)), np.inf)
    for sample in poses:
        xyz = np.asarray(sample, dtype=np.float64)
        if (xyz.ndim != 2 or xyz.shape[1] != 3 or not np.isfinite(xyz).all()
                or len(xyz) <= quads.max() or size is not None and len(xyz) != size):
            raise ValueError("Each pose must supply finite XYZ for the same vertices")
        size = len(xyz)
        a, b, c, d = xyz[quads].transpose(1, 0, 2)
        for k in (0, 1):
            first, u = _metric(a, b, c)
            second, v = _metric(a, c, d)
            dot = np.einsum("ij,ij->i", first, second)
            score = np.where(dot > 0, dot*(.72+.28*np.minimum(u, v)), dot)
            score = np.where(np.minimum(u, v) > 1.e-9, score, -2.)
            peak[k] = np.minimum(peak[k], score)
            a, b, c, d = b, c, d, a
    if size is None:
        raise ValueError("Include at least one sample, normally the neutral shape")
    option = np.array([[0, 1, 2, 0, 2, 3], [1, 2, 3, 1, 3, 0]])
    offset = np.arange(len(quads))[:, None]*4
    loops = (option[peak.argmax(axis=0)]+offset).reshape(-1, 3)
    return quads.reshape(-1)[loops], loops, peak.max(axis=0)


def _metric(a, b, c):
    x, y, z = b-a, c-a, c-b
    normal = np.cross(x, y)
    double_area = np.linalg.norm(normal, axis=1)
    per = np.sum(x*x+y*y+z*z, axis=1)
    normal /= np.where(double_area > 0, double_area, 1.)[:, None]
    return normal, np.sqrt(12.)*double_area/np.where(per > 0, per, 1.)
