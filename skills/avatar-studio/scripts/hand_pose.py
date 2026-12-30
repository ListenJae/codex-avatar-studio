# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Transfer measured digit directions to a rolled FK chain and author native Blender presets.

The palm frame is the same one used by hand_cage. The drawing supplies the
directions, rolls and waypoints. No rest bend or gesture is built in.
"""
from math import cos, isfinite, radians, sin

import bpy
from mathutils import Matrix, Quaternion, Vector

DIGITS = ("Index", "Middle", "Ring", "Little", "Thumb")


def _unit(v):
    p = Vector(v)
    if len(p) != 3 or not all(map(isfinite, p)) or p.length < 1e-8:
        raise ValueError("Use a nonzero, finite 3D vector")
    return p.normalized()


def _frame(direction, dorsal, sign):
    forward, normal = _unit(direction), _unit(dorsal)
    forward.x *= sign
    normal.x *= sign
    across = forward.cross(normal)
    if across.length < .01:
        raise ValueError("Nail direction is parallel to its phalanx")
    across.normalize()
    return Matrix((across, forward, across.cross(forward))).transposed()


def through(points, dorsals):
    """Four measured joint stations, three nail-side directions in the unmirrored palm frame.

    Only the directions are used. FK preserves existing bone lengths, so always
    measure fingertip gaps on the posed mesh after fitting a contact gesture.
    """
    if len(points) != 4 or len(dorsals) != 3:
        raise ValueError("Use four points and three dorsal directions")
    p = [Vector(v) for v in points]
    return [(_unit(b-a), _unit(d)) for a, b, d in zip(p, p[1:], dorsals)]


def curl(spread, base, middle, tip):
    """Three segment frames for a long finger. Angles in degrees from straight.

    Positive spread goes towards the little side. Flexion bends towards the
    palm. For opposition, twist or nonplanar paths use through() instead.
    """
    if not all(map(isfinite, (spread, base, middle, tip))):
        raise ValueError("Use finite angles")
    a = radians(spread)
    values = []
    for angle in (base, base+middle, base+middle+tip):
        t = radians(angle)
        values.append(((sin(a)*cos(t), -sin(t), cos(a)*cos(t)),
                       (sin(a)*sin(t), cos(t), cos(a)*sin(t))))
    return values


def solve(rig, side, targets, *, basis=None, joints=None):
    """Compute local pose quaternions from desired absolute palm-space frames.

    basis is a proper palm-to-armature rotation, with the palm at rest. For
    hand_cage.bind_preview it is identity. For an integrated model supply the
    actual rotation at the wrist. joints maps each digit to three bone names.
    The optional L/R reflection is applied once, before composing with basis.
    """
    if rig.type != "ARMATURE" or side not in {"L", "R"}:
        raise ValueError("Expected an armature and L or R")
    if not targets or set(targets) - set(DIGITS):
        raise ValueError("Name one or more anatomical digits")
    axes = Matrix.Identity(3) if basis is None else Matrix(basis)
    if len(axes) != 3 or len(axes[0]) != 3 or not all(isfinite(x) for col in axes for x in col):
        raise ValueError("Use a 3x3 rotation")
    if axes.determinant() < 0 or any(abs(x) > 1e-5 for row in axes.transposed() @ axes - Matrix.Identity(3) for x in row):
        raise ValueError("Remove reflection, scale and shear from the wrist basis")
    if joints is None:
        joints = {d: [f"{d}.{i:02d}.{side}" for i in (1, 2, 3)] for d in targets}
    sign, output = (1 if side == "L" else -1), {}
    for name, target in targets.items():
        if len(target) != 3 or name not in joints or len(joints[name]) != 3:
            raise ValueError(f"Use three segments for {name}")
        parent_delta, previous = Matrix.Identity(3), None
        for key, (direction, dorsal) in zip(joints[name], target):
            bone = rig.data.bones.get(key)
            if bone is None or key in output or not bone.use_inherit_rotation:
                raise ValueError(f"Missing, repeated or non-inheriting bone {key!r}")
            if previous is not None and bone.parent != previous:
                raise ValueError(f"Use a continuous FK chain for {name}")
            rest = bone.matrix_local.to_3x3().normalized()
            goal = axes @ _frame(direction, dorsal, sign)
            # Undo inherited pose and the *actual* bone roll, including on the
            # first segment of curled rest shapes. Do not add to the old bend.
            q = (rest.transposed() @ parent_delta.transposed() @ goal).to_quaternion().normalized()
            if q.w < 0:
                q.negate()
            output[key] = q
            parent_delta, previous = goal @ rest.transposed(), bone
    return output


def _normal(q):
    if not isinstance(q, Quaternion) or not all(map(isfinite, q)) or q.magnitude < 1e-8:
        raise ValueError("Use finite, nonzero mathutils quaternions")
    return q.normalized()


def tracks(rotations, *, via=None, end=None):
    """Per-bone paths, with optional intermediate (fraction, local quaternion) knots."""
    via = {} if via is None else via
    end = {} if end is None else end
    if not rotations or (set(via) | set(end)) - set(rotations):
        raise ValueError("Waypoints and ends must name existing pose bones")
    paths = {}
    for name, q in rotations.items():
        path = [(0., Quaternion())]
        for t, pose in [*via.get(name, []), (end.get(name, 1.), q)]:
            if not isfinite(t) or not path[-1][0] < t <= 1.:
                raise ValueError(f"Use increasing pose fractions in (0,1] for {name}")
            path.append((float(t), _normal(pose)))
        paths[name] = path
    return paths


def at(paths, value):
    """Sample without installing constraints, e.g. for a thumb-clearance search."""
    if not 0 <= value <= 1:
        raise ValueError("Use a fraction in [0,1]")
    result = {}
    for key, path in paths.items():
        for (a, qa), (b, qb) in zip(path, path[1:]):
            t = min(1., max(0., (value-a)/(b-a)))
            result[key] = qa.slerp(qb, t*t*(3-2*t)).normalized()
            if value <= b:
                break
    return result


def install(rig, control, key, paths, *, collection=None):
    """Install one named 0..1 gesture in object mode. Native constraints survive reopening.

    Use one active preset per hand. All zero releases manual FK. Use a separate
    object as the controller. This does not replace existing rig constraints.
    """
    if rig.type != "ARMATURE" or bpy.context.mode != "OBJECT" or rig == control:
        raise ValueError("Use a separate controller and an armature in object mode")
    if not paths or not isinstance(key, str) or not key or len(key.encode()) > 60 or key in control:
        raise ValueError("Use nonempty tracks and a fresh, short control name")
    group = bpy.context.collection if collection is None else collection
    for name, path in paths.items():
        b = rig.pose.bones.get(name)
        if b is None or not b.matrix_basis.is_identity:
            raise ValueError(f"Install at zero local pose on {name}")
        if any(c.type != "COPY_TRANSFORMS" or not c.target or not c.target.get("studio_gesture")
               or c.influence != 0 for c in b.constraints):
            raise ValueError(f"Other constraints or active gesture on {name}")
        if len(path) < 2 or path[0][0] != 0 or _normal(path[0][1]).angle > 1e-5:
            raise ValueError(f"{name}: start the path at identity")
        for (a, _), (t, q) in zip(path, path[1:]):
            if not 0 <= a < t <= 1:
                raise ValueError("Invalid pose fractions")
            _normal(q)
    control[key] = 0.
    control.id_properties_ui(key).update(min=0., max=1., default=0., description="Gesture mix. Zero releases FK.")
    installed = []
    for name, path in paths.items():
        b = rig.pose.bones[name]
        for (a, _), (t, q) in zip(path, path[1:]):
            helper = bpy.data.objects.new(f"{key} | {name}", None)
            group.objects.link(helper)
            helper["studio_gesture"] = True
            helper.empty_display_size = .001
            helper.rotation_mode = "QUATERNION"
            helper.rotation_quaternion = q.normalized()
            helper.hide_render = helper.hide_select = True
            helper.hide_set(True)
            c = b.constraints.new("COPY_TRANSFORMS")
            c.name = key
            c.owner_space, c.target_space = "LOCAL", "WORLD"
            c.mix_mode = "REPLACE"
            c.target = helper
            c.influence = 0
            d = c.driver_add("influence").driver
            d.type = "SCRIPTED"
            v = d.variables.new()
            v.name, v.type = "p", "SINGLE_PROP"
            v.targets[0].id = control
            v.targets[0].data_path = '["' + bpy.utils.escape_identifier(key) + '"]'
            x = f"min(1,max(0,(p-{a:.10g})/{t-a:.10g}))"
            d.expression = f"{x}*{x}*(3-2*{x})"
            installed.append(c)
    control.update_tag()
    bpy.context.view_layer.update()
    return installed
