"""Two synthetic, mirrored, re-rolled wrists, saved and tested after reopening."""
import sys
from dataclasses import replace
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

if __name__ == "__main__":
    sys.path[:0] = [str(Path(__file__).resolve().parents[1]/"skills/avatar-studio/scripts"),
                    str(Path(__file__).resolve().parent)]

from hand_cage import bind_preview, build_hand, reshape, sections
from hand_fixture import sample
from hand_pose import at, curl, install, solve, through, tracks
from mesh_audit import physical
import pose_sweep
from toon import outline


def rejects(func, *args, **kwargs):
    try:
        func(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError(func.__name__)


def make(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    hands = bpy.data.collections.new("Specimens")
    bpy.context.scene.collection.children.link(hands)
    knob = bpy.data.objects.new("Poses", None)
    hands.objects.link(knob)
    data, palm = sample()
    paths = {}
    for sign, side in ((1, "L"), (-1, "R")):
        digits = {key: replace(d, points=[(x, y, z*(1.+.09*sign)) for x, y, z in d.points])
                  for key, d in data.items()}
        obj = build_hand("Specimen."+side, digits, side=side, **palm)
        rows = list(sections(obj, digits, side))
        assert len(rows) == len(obj.data.vertices)
        assert {s.digit for s in rows} == set(digits) | {None}
        assert all(0 <= s.station <= 3 and 0 <= s.palm <= 1 for s in rows)
        original = [v.co.copy() for v in obj.data.vertices]

        def bad(s):
            if s.index == 101:
                return (1., 2., float("nan"))
            return (0., 0., 0.)

        def tip(s):
            if s.digit and s.station > 2.5:
                return s.offset(width=.95, depth=.98, lift=.0002, straighten=.1)
        rejects(reshape, obj, digits, bad, side)
        assert all(a == b.co for a, b in zip(original, obj.data.vertices))
        reshape(obj, digits, tip, side)
        assert any((a-b.co).length > .0001 for a, b in zip(original, obj.data.vertices))
        hands.objects.link(obj)
        obj.location = (sign*.2, .05, .12)
        obj.rotation_euler = (.3, .22*sign, -.26)
        rig = bind_preview(obj, digits, side)
        basis = Euler((1.1, -.32, sign*.72)).to_matrix()
        # Simulate a wrist integrated at an angle with independent joint rolls.
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode="EDIT")
        for b in rig.data.edit_bones:
            if b.parent:
                b.roll += .375*sign
        bpy.ops.object.mode_set(mode="OBJECT")
        rig.data.transform(basis.to_4x4())
        obj.data.transform(basis.to_4x4())
        bpy.context.view_layer.update()
        ring = through(digits["Ring"].points, [digits["Ring"].dorsal]*3)
        target = {"Index": curl(-12, 4, 5, 2), "Ring": ring}
        final = solve(rig, side, target, basis=basis)
        finger = "Index.01."+side
        mid = solve(rig, side, {"Index": curl(-8, 3, 1, 1)}, basis=basis)
        p = tracks(final, via={name: [(.4, q)] for name, q in mid.items()},
                   end={finger: .95})
        rejects(tracks, final, via={finger: [(.4, mid[finger]), (.1, mid[finger])]})
        rejects(solve, rig, side, target, basis=Matrix.Diagonal((-1, 1, 1)))
        rejects(through, [(0, 0, 0)]*4, [(0, 1, 0)]*3)
        rejects(at, p, 1.01)
        key = 'Open.'+side
        assert len(install(rig, knob, key, p)) == 9
        rejects(install, rig, knob, key, p)
        paths[side] = p, basis, target
        assert all(c.influence == 0 for c in rig.pose.bones[finger].constraints)
        hull = outline(obj, .00035, (.015, .03, .06))
        thick = obj.modifiers.new("Real cloth", "SOLIDIFY")
        try:
            with physical([obj], render=True) as omitted:
                assert omitted == [[obj.name, hull.name]]
                assert thick.show_render and thick.show_viewport
                assert not hull.show_render and not hull.show_viewport
                raise ArithmeticError
        except ArithmeticError:
            assert hull.show_viewport and hull.show_render
        obj.modifiers.remove(thick)
        rejects(lambda: physical([obj], omit=["No such modifier"]).__enter__())
        obj.shape_key_add(name="Basis")
        obj.shape_key_add(name="tip")
    file = folder/"gestures.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(file))
    scene = pose_sweep.load_model(file)
    check(scene, paths)


def check(scene, paths):
    plan = dict(rig="Specimen.L rig", pairs=[["@Spec*", "$self"], ["Specimen.L", "Specimen.R"]],
                gaps=[dict(name="pad", a="Specimen.L", source=["Ring.03.L"], target=["Hand.L"]),
                      dict(name="separation", a="Specimen.R", b="Specimen.L")],
                record_matrices=True, cases=[
                    dict(name="both", intervals=5, moves=["Index.01.L", "Index.02.L", "Index.03.L"], prop={"Poses:Open.L": 1, "Poses:Open.R": 1},
                         shape={"tip": .3}, rotate={"Specimen.R rig:Hand.R": [2, 3, 4]}),
                    dict(name="release", intervals=3)])
    # Exceptions midway must leave both mesh settings and rig controls untouched.
    orig = pose_sweep.frames
    rounds = []

    def stop(rig):
        rounds.append(rig)
        if len(rounds) == 3:
            raise ArithmeticError
        return orig(rig)
    try:
        pose_sweep.frames = stop
        pose_sweep.run(scene, plan)
    except ArithmeticError:
        assert len(rounds) == 3
    finally:
        pose_sweep.frames = orig
    assert scene.objects["Poses"]["Open.R"] == 0
    assert scene.objects["Specimen.R"].modifiers["Ink hull"].show_viewport
    assert scene.objects["Specimen.R"].data.shape_keys.key_blocks["tip"].value == 0
    data = pose_sweep.run(scene, plan)
    assert len(data["samples"]) == 10 and len(data["omitted"]) == 2
    assert not data["no_motion"], data["no_motion"]
    assert data["samples"][5]["local_change"]["Index.01.L"] > .01
    stale = dict(rig=plan["rig"], cases=[dict(name="parent", rotate={"Specimen.L rig:Hand.L": [23, 7, 19]},
                                             moves=["Hand.L", "Index.01.L"])])
    assert pose_sweep.run(scene, stale)["no_motion"] == [["parent", "Index.01.L"]]
    rejects(pose_sweep.run, scene, dict(plan, cases=[dict(plan["cases"][0], moves=["Unknown"])]))
    assert data["max_matrix_drift"] < 1e-6 and data["max_shape_drift"] == 0
    assert not any(r["invalid_drivers"] for r in data["samples"])
    assert not any(r["contacts"] for r in data["samples"]), [r["contacts"] for r in data["samples"]]
    for r in data["samples"]:
        pad = r["gaps"]["pad"]
        assert abs((Vector(pad["start"])-Vector(pad["end"])).length-pad["distance"]) < 1e-6
        assert r["gaps"]["separation"]["distance"] > .1
    assert len(data["samples"][2]["matrices"]["Index.01.L"]) == 16
    rejects(pose_sweep.run, scene, dict(plan, cases=[dict(name="bad", prop={"Poses:Open.L": 1.5})]))
    rejects(pose_sweep.run, scene, dict(plan, pairs=[["Wrong*", "$self"]]))
    control = scene.objects["Poses"]
    for side, (path, basis, target) in paths.items():
        rig = scene.objects["Specimen."+side+" rig"]
        for value in (0, .2, .4, .6, .9, .95, 1):
            control["Open."+side] = float(value)
            control.update_tag()
            bpy.context.view_layer.update()
            for key, q in at(path, value).items():
                b = rig.pose.bones[key]
                rel = b.parent.matrix.inverted() @ b.matrix
                rest = b.parent.bone.matrix_local.inverted() @ b.bone.matrix_local
                actual = (rest.inverted() @ rel).to_quaternion()
                assert abs(actual.dot(q)) > .999999, (side, value, key, q, actual)
        for name, directions in target.items():
            for i, (direction, dorsal) in enumerate(directions, 1):
                b = rig.pose.bones[f"{name}.{i:02d}.{side}"]
                aim = Vector(direction)
                aim.x *= 1 if side == "L" else -1
                assert (b.vector.normalized()-basis @ aim).length < .00001
    print("Gesture paths and saved sweep passed")


if __name__ == "__main__":
    import tempfile
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as d:
        make(Path(d))
