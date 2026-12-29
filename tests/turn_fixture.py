"""A rolled and nonparallel FK chain under a rotated parent."""
import math
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Quaternion

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/avatar-studio/scripts"))
from turn_chain import install


def test():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    arm = bpy.data.armatures.new("Test")
    rig = bpy.data.objects.new("Rig", arm)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    chain = ["Spine", "Chest", "Neck", "Upper neck", "Head"]
    shares = [.06, .15, .22, .24, .33]
    bpy.ops.object.mode_set(mode="EDIT")
    last = arm.edit_bones.new("Root")
    last.head = (0., .1, .15)
    last.tail = (0., 0., .60)
    last.roll = .65
    for i, name in enumerate(chain):
        b = arm.edit_bones.new(name)
        b.head = last.tail
        b.tail = b.head + Euler((.14*i-.2, .03, 0.)).to_matrix().col[2]*(.05+.025*i)
        b.roll = .13*i-.3
        b.parent = last
        b.use_connect = i > 0
        last = b
    for x in (-1, 1):
        b = arm.edit_bones.new("Collar"+str(x))
        b.head = arm.edit_bones["Chest"].tail
        b.tail = (x*.25, 0., .71)
        b.parent = arm.edit_bones["Chest"]
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.rotation_euler = (.5, -.03, .57)
    rig.location = (1, -5, 1)
    control = install(rig, chain, shares)
    rig.pose.bones["Root"].rotation_quaternion = Euler((.18, -.15, -.58)).to_quaternion()
    for xyz in ((0, 0, 0), (0, 0, 45), (12, -7, -43), (-18, 12, 25), (0, 0, 0)):
        control.rotation_euler = tuple(map(math.radians, xyz))
        bpy.context.view_layer.update()
        want = control.rotation_euler.to_quaternion()
        root = rig.pose.bones["Root"]
        parent = root.matrix.to_quaternion() @ root.bone.matrix_local.to_quaternion().inverted()
        for i, key in enumerate(chain + ["Collar-1", "Collar1"]):
            pb = rig.pose.bones[key]
            rot = pb.matrix.to_quaternion() @ pb.bone.matrix_local.to_quaternion().inverted()
            progress = sum(shares[:i+1]) if i < len(chain) else sum(shares[:2])
            expected = parent @ Quaternion().slerp(want, progress)
            residual = rot.rotation_difference(expected)
            error = 2*math.atan2(math.hypot(residual.x, residual.y, residual.z), abs(residual.w))
            print(xyz, key, "error degrees", round(math.degrees(error), 6))
            assert error < .0001
            if pb.bone.use_connect:
                assert (pb.head-pb.parent.tail).length < 1.e-5
    print("Turn checks passed")


if __name__ == "__main__":
    test()
