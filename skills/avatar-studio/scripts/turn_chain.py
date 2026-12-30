# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""A live, native-constraint FK turn control. No frame handlers or external drivers."""
import math

import bpy
from mathutils import Matrix


def influences(shares):
    """Turn absolute per-segment shares into factors of remaining rotation."""
    if (not shares or not all(math.isfinite(x) and 0 <= x <= 1 for x in shares)
            or not math.isclose(sum(shares), 1., abs_tol=1e-6) or shares[-1] <= 0.):
        raise ValueError("Use nonnegative shares that sum to 1 with a positive head share")
    return [weight/sum(shares[i:]) for i, weight in enumerate(shares)]


def install(rig, chain, shares, *, name="Turn", collection=None):
    """Add a local XYZ control to a clean, unposed root-to-head FK chain.

    Input shares describe the additional fraction on each joint. Children
    inherit the turning parent. The head takes the remaining rotation.
    """
    if rig.type != "ARMATURE" or bpy.context.mode != "OBJECT":
        raise ValueError("Use an armature in object mode")
    if name in bpy.data.objects or len(chain) != len(shares) or len(set(chain)) != len(chain):
        raise ValueError("Use a fresh control name and one share per distinct joint")
    factors = influences(shares)
    bones = [rig.pose.bones[key] for key in chain]
    bpy.context.view_layer.update()
    scale = rig.matrix_world.to_scale()
    if min(scale) <= 0 or max(scale)-min(scale) > 1.e-5 or rig.matrix_world.determinant() <= 0:
        raise ValueError("Use a uniform, positive rig scale")
    for i, bone in enumerate(bones):
        if (i and bone.parent != bones[i-1]) or not bone.bone.use_inherit_rotation:
            raise ValueError("Use a direct parent chain with inherited rotation")
        if bone.constraints or not bone.matrix_basis.is_identity:
            raise ValueError(f"{bone.name} must be neutral and unconstrained")
    group = collection or bpy.context.collection
    control = bpy.data.objects.new(name, None)
    group.objects.link(control)
    control.parent = rig
    if bones[0].parent:
        # Compensation is relative to the chain parent, not the world.
        # A turn of the hips must move a neutral head with it.
        parent = bones[0].parent.bone
        control.parent_type = "BONE"
        control.parent_bone = parent.name
        if not parent.use_relative_parent:
            tip = parent.matrix_local @ Matrix.Translation((0., parent.length, 0.))
            control.matrix_parent_inverse = tip.inverted()
    control.location = bones[-1].bone.head_local.copy()
    control.rotation_mode = "XYZ"
    control.empty_display_type = "CIRCLE"
    control.empty_display_size = sum(b.length for b in bones)*.4
    control.lock_location = (True,)*3
    control.lock_scale = (True,)*3
    for bone, weight in zip(bones, factors):
        # The target is the rotated *rest frame* of this bone. Copying the
        # raw controller would discard roll and force all bones parallel.
        target = bpy.data.objects.new(f"{name} / {bone.name}", None)
        group.objects.link(target)
        target.parent = control
        target.rotation_mode = "QUATERNION"
        target.rotation_quaternion = bone.bone.matrix_local.to_quaternion()
        target.empty_display_size = control.empty_display_size*.05
        target.hide_select = target.hide_render = True
        constraint = bone.constraints.new("COPY_ROTATION")
        constraint.name = name
        constraint.target = target
        constraint.owner_space = constraint.target_space = "WORLD"
        constraint.mix_mode = "REPLACE"
        constraint.influence = weight
    bpy.context.view_layer.update()
    return control
