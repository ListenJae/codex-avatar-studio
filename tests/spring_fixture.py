"""A controlled turn in a saved Blender file, evaluated without any Python callbacks."""
import sys
from pathlib import Path
from math import radians
import tempfile

import bpy
from mathutils import Euler, Vector, Quaternion

if __name__ == "__main__":
    sys.path[:0] = [str(Path(__file__).resolve().parents[1]/"skills/avatar-studio/scripts"),
                    str(Path(__file__).resolve().parent)]
from spring_nodes import install, response_matrix, Oscillator, angles_for, clearance_offset, install_clearance
from spring_nodes import swing_rule, install_swing
import turn_chain


def test(root):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 30
    arm = bpy.data.armatures.new("Fixture")
    rig = bpy.data.objects.new("Rig", arm)
    scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for key, parent, a, b in [
        ("Base", None, (0,0,0), (0,0,.9)), ("TurnBone", "Base", (0,0,.9), (.01,0,1.14)),
        ("Bristle", "TurnBone", (.01,0,1.14), (.12,.01,1.21)),
        ("Leg", "Base", (-.09,0,.8), (-.11,.04,.39)),
        ("Knee", "Leg", (-.11,.04,.39), (-.07,-.09,.05)),
        ("Fabric", "Base", (.14,0,.9), (.22,.02,.45))]:
        bone = arm.edit_bones.new(key)
        bone.head, bone.tail = a, b
        bone.roll = .37
        if parent:
            bone.parent = arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    source = turn_chain.install(rig, ["TurnBone"], [1.])
    panel = bpy.data.objects.new("Strength", None)
    scene.collection.objects.link(panel)
    spec = dict(responses=dict(quick=dict(hz=2.65, damping=.46), slow=dict(hz=1.45, damping=.52)),
                targets={k: dict(response=b, strength=k, limits=(4., 4., 8.),
                                 matrix=response_matrix(rig, k, (.33, -.12, .5)))
                         for k,b in [("Bristle", "quick"), ("Fabric", "slow")]})
    signals = install(rig, source, panel, spec)
    correction = clearance_offset(rig, "Bristle", (.002, -.001, .007),
                                  [(.9,-.5,1.), (-1.,.7,-.6)])
    install_clearance(rig, source, "Bristle", correction)
    try:
        install_clearance(rig, source, "Bristle", correction)
    except ValueError:
        pass
    else:
        raise AssertionError("Replaced a live correction")
    rule = swing_rule(rig, "Fabric", (1.,0.,0.), 48., [40.,90.],
                      [[("Knee","X",-1.), ("Leg","X",-.8)]])
    swing = install_swing(rig, rule).name
    try:
        swing_rule(rig, "Leg", (1,0,0), 20., [10,50], [[("Knee","X",-1.)]])
    except ValueError:
        pass
    else:
        raise AssertionError("Accepted cyclic dependency")
    saved = {k: o.name for k, o in signals.items()}
    for frame, angle in [(1,0.), (8,35.), (18,35.), (33,0.)]:
        source.rotation_euler = tuple(map(radians, (angle*.35, -angle*.19, angle)))
        source.keyframe_insert(data_path="rotation_euler", frame=frame)
    scene.frame_set(1)
    path = str(root/"motion.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path, load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    source, rig, panel = (scene.objects[k] for k in ("Turn", "Rig", "Strength"))
    refs = {k: Oscillator(**v) for k, v in spec["responses"].items()}
    extremes, error = [], 0.
    for frame in range(1, 91):
        scene.frame_set(frame)
        lag = {k: v.step(source.rotation_euler, 1./scene.render.fps) for k, v in refs.items()}
        for key, name in saved.items():
            got = scene.objects[name].matrix_world.translation
            error = max(error, (lag[key]-got).length)
            assert error < 3e-6, (frame, key, lag[key], got)
        extremes.append(lag["quick"].z)
        if frame == 27:
            panel["Fabric"] = 0.
            panel.update_tag()
            bpy.context.view_layer.update()
        for key, target in spec["targets"].items():
            goal = angles_for(target, lag[target["response"]], panel[key])
            b = rig.pose.bones[key]
            rel = b.parent.matrix.inverted() @ b.matrix
            rest = b.parent.bone.matrix_local.inverted() @ b.bone.matrix_local
            actual = (rest.inverted() @ rel).to_quaternion()
            if key == "Bristle":
                k = max(0., min(1., max(Vector(row).dot(source.rotation_euler[:])
                                        for row in correction["responses"])))
                assert ((rest.inverted() @ rel).translation - k*Vector(correction["delta"])).length < 5.e-7
            expected = Euler(goal).to_quaternion()
            assert 1.-abs(expected.dot(actual)) < 1.e-6, (frame, key, expected, actual)
        for obj in scene.objects:
            if obj.animation_data:
                assert all(f.is_valid and f.driver.is_valid for f in obj.animation_data.drivers)
    assert min(extremes) < -.1 and max(extremes) > .05 and abs(extremes[-1]) < 1.e-5
    scene.frame_set(1)
    assert all(scene.objects[n].matrix_world.translation.length < 1.e-6 for n in saved.values())
    for flex, hip, expected in [(20.,0.,0.), (65.,0.,24.), (73.,10.,24.), (94.,0.,48.), (0.,0.,0.)]:
        for part, value in [("Leg",hip), ("Knee",-flex)]:
            b = rig.pose.bones[part]
            b.rotation_quaternion = Quaternion((1.,0.,0.), radians(value))
        b = rig.pose.bones["Fabric"]
        manual = Quaternion((0.,0.,1.), radians(12.))
        b.rotation_quaternion = manual
        bpy.context.view_layer.update()
        rel = b.parent.matrix.inverted() @ b.matrix
        rest = b.parent.bone.matrix_local.inverted() @ b.bone.matrix_local
        dq = (rest.inverted() @ rel).to_quaternion()
        wanted = Quaternion(Vector(rule["axis"]), radians(expected)) @ manual
        assert abs(scene.objects[swing].rotation_axis_angle[0] - radians(expected)) < 1.e-6
        assert 1.-abs(wanted.dot(dq)) < 1.e-6, (dq,wanted)
    print("Spring playback passed", error)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as folder:
        test(Path(folder))
