# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Shape a measured lid margin and its surrounding loops without changing topology.

Local X runs horizontally, -Y is towards the camera, Z is up. The optional
profile is a callable returning the front Y of the eye at (x, z).
"""
import math

from mathutils import Vector


def ellipsoid(center, radii):
    """A depth field for an ellipsoidal eye or fitting proxy."""
    cx, cy, cz = center
    rx, ry, rz = radii
    if not all(math.isfinite(v) for v in (cx, cy, cz)) or not all(0 < r < math.inf for r in radii):
        raise ValueError("Use a finite centre and positive radii")
    def front(x, z):
        q = 1-((x-cx)/rx)**2-((z-cz)/rz)**2
        if q < -1e-6:
            raise ValueError("Lid point is off the proxy. Use a wider measured profile.")
        return cy-ry*math.sqrt(max(0., q))
    return front


def _arc_driver(key, source):
    drv = key.driver_add("value").driver
    var = drv.variables.new()
    var.name = "weight"
    var.type = "SINGLE_PROP"
    var.targets[0].id_type = "KEY"
    var.targets[0].id = source.id_data
    var.targets[0].data_path = source.path_from_id("value")
    drv.type = "SCRIPTED"
    drv.expression = "4*weight*(1-weight)"


def chord_guard(margins, seam, profile, *, clearance, samples=40):
    """Per-column forward offsets for a one-channel export, in local units.

    Use the same offsets on lower, upper and lash bands. Only the open to
    closed margin chord is fitted. Verify adjacent rows and oblique views.
    """
    if not margins or not seam or any(len(m) != len(seam) for m in margins):
        raise ValueError("Supply matching upper and lower open edges and one seam")
    if not 0 <= clearance < math.inf or not isinstance(samples, int) or samples < 2:
        raise ValueError("Use a nonnegative clearance and at least two samples")
    offsets = []
    for j, end in enumerate(seam):
        offset = 0.
        for edge in margins:
            start = Vector(edge[j])
            if profile(start.x, start.z)-start.y < clearance-1.e-7:
                raise ValueError("The open lid already violates the requested clearance")
            for step in range(1, samples+1):
                t = step/samples
                p = start.lerp(Vector(end), t)
                offset = max(offset, (p.y-profile(p.x, p.z)+clearance)/t)
        offsets.append(offset)
    return offsets


def fit(obj, name, seam, bands, *, profile=None, drive=True, guard=None):
    """Create a closure and optional midpoint correction, relative to Basis.

    bands = [(ordered rows starting at the margin, influence per row), ...].
    Supply the same target edge for both lids. A lash follower may use one
    band, a slightly offset seam and unit influence on every row.
    """
    if obj.type != "MESH" or obj.mode != "OBJECT" or obj.data.users > 1:
        raise ValueError("Fit a single-user mesh in object mode")
    keys = obj.data.shape_keys
    if not name or len((name+".arc").encode()) > 63 or name == "Basis":
        raise ValueError("Use a unique shape key name up to 59 bytes")
    if keys and (not keys.use_relative or name in keys.key_blocks or name+".arc" in keys.key_blocks):
        raise ValueError("Use relative shapes with new names")
    boundary = [Vector(p) for p in seam]
    if len(boundary) < 3 or any(len(p) != 3 or not all(map(math.isfinite, p)) for p in boundary):
        raise ValueError("Supply a 3D seam with at least three finite positions")
    if guard is not None and (len(guard) != len(boundary) or not all(0 <= n < math.inf for n in guard)):
        raise ValueError("Supply one nonnegative forward offset per margin point")
    data = keys.reference_key.data if keys else obj.data.vertices
    goal, arc = {}, {}
    for rows, weights in bands:
        if (not rows or len(rows) != len(weights) or weights[0] != 1.
                or any(len(r) != len(boundary) for r in rows) or not all(0 <= w <= 1 for w in weights)):
            raise ValueError("Check margin correspondence, weights and support loop widths")
        if not all(isinstance(i, int) and 0 <= i < len(data) for row in rows for i in row):
            raise ValueError("Use valid vertex indices")
        for row, strength in zip(rows, weights):
            for col, (i, margin, target) in enumerate(zip(row, rows[0], boundary)):
                p, edge = data[i].co.copy(), data[margin].co.copy()
                q = p+(target-edge)*strength
                delta = Vector((0., 0., 0.))
                if profile is not None and strength:
                    # Slide along the measured bulge and preserve standoff at
                    # both ends. A linear chord alone would cut through the eye.
                    residual = (target.y-profile(target.x, target.z)) - (edge.y-profile(edge.x, edge.z))
                    q.y = p.y + profile(q.x, q.z)-profile(p.x, p.z)+strength*residual
                    mid = (p+q)*.5
                    delta.y = profile(mid.x, mid.z) - (profile(p.x, p.z)+profile(q.x, q.z))*.5
                if guard is not None:
                    q.y -= guard[col]*strength
                if not all(map(math.isfinite, (*q, *delta))):
                    raise ValueError("Non-finite eye profile")
                if i in goal and ((goal[i]-q).length > 1e-6 or (arc[i]-delta).length > 1e-6):
                    raise ValueError(f"Conflicting lid targets at shared vertex {i}")
                goal[i], arc[i] = q, delta
    if not goal:
        raise ValueError("Supply one or more margin bands")
    if not keys:
        obj.shape_key_add(name="Basis", from_mix=False)
    close = obj.shape_key_add(name=name, from_mix=False)
    for i, co in goal.items():
        close.data[i].co = co
    corrective = None
    if profile is not None and guard is None:
        corrective = obj.shape_key_add(name=name+".arc", from_mix=False)
        for i, change in arc.items():
            corrective.data[i].co = close.relative_key.data[i].co+change
        if drive:
            _arc_driver(corrective, close)
    obj.data.update()
    return close, corrective
