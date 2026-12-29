"""Different names on two rigs, the same continuous, visible control test."""
from argparse import Namespace
import hashlib
import json

import bpy

import motion_take
import motion_pair
from turn_chain import install


def make(root, tag):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.object.armature_add()
    rig = bpy.context.object
    rig.name = "Arm"
    joint = rig.data.bones[0]
    joint.name = "Pivot"
    control = install(rig, [joint.name], [1.])
    control.name = tag
    control["eye A"], control["eye B"] = 0., 0.
    control["power"] = .25
    bpy.ops.mesh.primitive_cube_add(size=.18, location=(.19, 0., .5))
    obj = bpy.context.object
    obj.parent = control
    control.rotation_mode = "XYZ"
    scene.frame_set(1)
    model = root/(tag+".blend")
    bpy.ops.wm.save_as_mainfile(filepath=str(model))
    binding = dict(channels={"rot": [tag], "close": [tag+":eye A", tag+":eye B"]},
                   hold={tag+":power": 1.}, watch=["Arm:Pivot"])
    text = root/(tag+".json")
    text.write_text(json.dumps(binding))
    return Namespace(model=model, plan=root/"path.json", binding=text, out=root/tag,
                     samples=1, check_only=False, frames=None)


def test(root):
    cam = dict(size=[128, 128], height=1., center=[0., 0., .5], pitch=0, yaw=[25.])
    keys = [dict(frame=f, values=dict(rot=[0, 0, v], close=v/24.))
            for f, v in [(1, 0), (3, 24), (5, 0)]]
    (root/"path.json").write_text(json.dumps(dict(fps=24, camera=cam, keys=keys)))
    takes = []
    for tag in ["First", "Second"]:
        opts = make(root, tag)
        digest = hashlib.sha256(opts.model.read_bytes()).digest()
        result = motion_take.run(opts)
        assert not result["no_motion"] and result["initial"][tag+":power"] == .25
        assert result["rows"][2]["movement"]["Arm:Pivot"] > .2
        assert result["rows"][-1]["movement"]["Arm:Pivot"] < 1e-5
        assert digest == hashlib.sha256(opts.model.read_bytes()).digest()
        assert (opts.out/"frame000001.png").read_bytes() != (opts.out/"frame000003.png").read_bytes()
        takes.append(opts.out/"take.json")
    movie = Namespace(first=takes[0], second=takes[1], labels=["First", "Second"],
                      font=None, out=root/"pair.mp4")
    motion_pair.compose(movie)
    assert movie.out.read_bytes()[4:8] == b"ftyp"
    opts.frames = [3]
    opts.out = root/"partial"
    partial = motion_take.run(opts)
    assert sum("file" in row for row in partial["rows"]) == 1
    assert partial["rows"][1]["movement"] == result["rows"][1]["movement"]
    try:
        motion_pair.pair(takes[0], opts.out/"take.json")
    except ValueError:
        pass
    else:
        raise AssertionError("Accepted missing frames")
    print("Motion review passed")
