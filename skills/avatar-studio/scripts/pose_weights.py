# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Fit a fixed, small palette of linear skin weights to evaluated deformations.

Inputs are already aligned and matched by vertex. Use a different set of poses
for verification. No correspondence inference or editing of the source rig.
"""
from itertools import combinations
import numpy as np


def _simplex(h, g, prior):
    """Minimize w'Hw - 2g'w over the simplex, visiting every possible support."""
    n, count = prior.shape
    best = prior.copy()

    def score(w):
        return np.einsum("ni,nij,nj->n", w, h, w) - 2*np.sum(g*w, axis=1)

    low = score(best)
    # Each face has a unique constrained minimizer with positive regularization.
    # If it falls outside the face, its best feasible point is on a smaller face.
    for size in range(1, count+1):
        for subset in combinations(range(count), size):
            ids = list(subset)
            candidate = np.zeros((n, count))
            if size == 1:
                candidate[:, ids[0]] = 1.
            else:
                q = h[:, ids][:, :, ids]
                p = g[:, ids]
                # Eliminate the last coefficient using sum(w)=1.
                s = q[:, :-1] - q[:, -1:]
                A = s[:, :, :-1] - s[:, :, -1:]
                b = p[:, :-1] - p[:, -1:] - s[:, :, -1]
                v = np.linalg.solve(A, b[:, :, None])[:, :, 0]
                candidate[:, ids[:-1]] = v
                candidate[:, ids[-1]] = 1. - v.sum(axis=1)
            value = score(candidate)
            use = np.all(candidate >= 0., axis=1) & (value < low)
            best[use] = candidate[use]
            low[use] = value[use]
    return best


def fit(before, after, skin, prior, *, stiffness, batch=4096):
    """Return nonnegative weights summing to one, in the original joint order.

    before: (poses, points, 3) mesh positions including any pre-skin morphs.
    after: desired (poses, points, 3) positions, in the same space.
    skin: (poses, joints, 4, 4) affine transforms INCLUDING the inverse bind.
    prior: (points, joints) prior weights for the same 1 to 4 allowed joints.
    stiffness: positive length. A unit change in weight costs as much as
    that many scene units of RMS positional discrepancy.
    """
    x, y, t, w = [np.asarray(a, dtype=np.float64) for a in (before, after, skin, prior)]
    if x.ndim != 3 or x.shape[-1] != 3 or min(x.shape) < 1 or x.shape != y.shape:
        raise ValueError("Match nonempty pre-skin and target samples by pose and point")
    poses, count = x.shape[:2]
    if w.ndim != 2 or w.shape[0] != count or not 1 <= w.shape[1] <= 4:
        raise ValueError("Supply prior weights on one to four fixed joints")
    k = w.shape[1]
    if t.shape != (poses, k, 4, 4) or not np.allclose(t[:, :, 3], [0., 0., 0., 1.], atol=1.e-7, rtol=0.):
        raise ValueError("Expected affine matrices for each pose and joint")
    if not all(np.isfinite(a).all() for a in (x, y, t, w)):
        raise ValueError("Non-finite input")
    if np.any(w < 0.) or not np.allclose(w.sum(axis=1), 1., atol=1.e-5, rtol=0.):
        raise ValueError("Normalize the prior on the allowed joints")
    if type(batch) is not int or batch < 1 or not 0. < stiffness < np.inf:
        raise ValueError("Use a positive batch size and stiffness")
    w = w / w.sum(axis=1, keepdims=True)
    out = w.copy()
    penalty = float(stiffness)**2
    for start in range(0, count, batch):
        span = slice(start, start+batch)
        d = np.einsum("pkij,pnj->pnki", t[:, :, :3, :3], x[:, span])
        d += t[:, None, :, :3, 3]
        d -= y[:, span, None, :]
        h = np.einsum("pnki,pnli->nkl", d, d) / poses
        h += penalty*np.eye(k)
        out[span] = _simplex(h, penalty*w[span], w[span])
    if not np.isfinite(out).all() or np.any(out < 0.) or not np.allclose(out.sum(axis=1), 1.):
        raise ArithmeticError("Ill-conditioned fit. Check units, scales and stiffness")
    return out
