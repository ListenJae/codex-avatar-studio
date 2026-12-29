"""Exercise the individual studies, GLB conversions and a saved-file review.

Run in Blender's factory-startup background process only. The optional --skill
argument points at an installed skill folder for an independent smoke test.
"""
from argparse import ArgumentParser, Namespace
from pathlib import Path
import sys
import tempfile

import bpy
import math

if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Use a disposable background process")

tests = Path(__file__).resolve().parent
p = ArgumentParser()
p.add_argument("--skill", type=Path, default=tests.parent/"skills/avatar-studio")
skill = p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []).skill.resolve(strict=True)
sys.path[:0] = [str(skill/"scripts"), str(tests)]

from check_glb import read_glb, inventory, check
from glb_geometry import audit
from hand_review import run
from render_views import load_model, configure_subject, series
import blender_smoke
import groom_fixture
import hand_fixture
import gesture_fixture
import face_fixture
import garment_fixture
import surface_fixture
import spring_fixture
import motion_fixture
import flex_fixture
import socket_fixture
import lid_fixture
import turn_fixture
import shape_fixture


def roundtrip(dest, contract, *, include=lambda ob: ob.type in {"ARMATURE", "MESH"}):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.context.scene.objects:
        if include(obj):
            obj.select_set(True)
    result = bpy.ops.export_scene.gltf(filepath=str(dest), export_format="GLB", use_selection=True,
                                       export_animations=False, export_apply=True)
    assert "FINISHED" in result
    doc, payload = read_glb(dest, with_data=True)
    report = inventory(doc)
    report["geometry"] = audit(doc, payload, report["errors"])
    check(report, dict(embedded=True, **contract))
    assert not report["errors"], report
    return load_model(dest), report


def test(root):
    blender_smoke.test()
    turn_fixture.test()
    shape_fixture.test(root)
    spring_fixture.test(root)
    motion_fixture.test(root)
    flex_fixture.test(root)
    socket_fixture.test(root)
    surface_fixture.test(root)
    garment_fixture.test()
    scene, data = roundtrip(root/"garment.glb", {})
    assert data["primitives"] == 3 and scene.objects["Hollow"].data.uv_layers
    face_fixture.test()
    scene, data = roundtrip(root/'portrait.glb', dict(morphs=['wink']))
    assert scene.objects['Portrait'].data.uv_layers
    gesture_fixture.make(root)
    hand_fixture.test(Namespace(save=root/"hand.blend"))
    scene, data = roundtrip(root/"hand.glb", dict(skinned=True, joints=["Thumb.03.L", "Index.02.R"]))
    assert data["jointCount"] == 32
    assert not any(b.custom_shape for ob in scene.objects if ob.type == "ARMATURE" for b in ob.pose.bones)
    for side in ("L", "R"):
        obj = scene.objects["Study."+side]
        assert obj.find_armature() is not None
        for v in obj.data.vertices:
            assert abs(sum(g.weight for g in v.groups)-1.) < 1e-4
    # Rotation and visibility must affect the evaluated object without touching the saved file.
    rig = scene.objects["Study.L rig"]
    end = rig.pose.bones["Index.03.L"].tail.copy()
    configure_subject(scene, Namespace(frame=None, rotate=["Study.L rig:Index.01.L=-20,0,0"],
                                      prop=[], shape=[], hide=[], only=["Study.L"]))
    assert (end-rig.pose.bones["Index.03.L"].tail).length > .003
    assert scene.objects["Study.R"].hide_render
    run(Namespace(model=root/"hand.blend", out=root/"details", side="R", rig="Study.R rig",
                  bones=None, landmarks=None, only=["Study.R"], mode="clay", size=128, span=3.,
                  offset=.8, samples=1, frame=6, shape=[], prop=[], hide=[], rotate=[],
                  check=[("Study.R", "Study.R")]))
    import json
    views = json.loads((root/"details/views.json").read_text(encoding="utf-8"))
    assert len(views["views"]) == 6 and not views["warnings"]
    assert views["views"][0]["label"] == "palm" and views["views"][2]["yaw"] == 90
    opts = Namespace(model=root/"hand.blend", out=root/"steps", mode="clay", samples=1,
                     prop=[], shape=[], rotate=[], only=[], check=[])
    path = "Study.R rig:Index.01.R"
    cfg = dict(size=[64, 64], center=[0., 0., 0.], height=.3, yaw=[0], pitch=0)
    hand = bpy.context.scene.objects["Study.R rig"].pose.bones["Index.01.R"]
    start = hand.tail.copy()
    initial = math.degrees(hand.matrix_basis.to_euler('XYZ').x)
    index = series(bpy.context.scene, opts, cfg, [
        dict(name="../test", intervals=2, rotate={path: [21., 0., 0.]}),
        dict(name="return")])
    assert [s["folder"] for s in index] == ["000", "001", "002"]
    assert abs(index[0]["inputs"]["rotate"][path][0]-(initial+21.)/2) < 1.e-4
    assert abs(index[2]["inputs"]["rotate"][path][0]-initial) < 1.e-4
    assert (hand.tail-start).length < 1.e-6
    assert (opts.out/"series.json").is_file()
    for row in index:
        d = opts.out/row["folder"]
        data = json.loads((d/"views.json").read_text(encoding="utf-8"))
        assert data["pose"] == row and (d/data["views"][0]["file"]).is_file()
    for single in (False, True):
        lid_fixture.test(Namespace(save=None, single=single))
        scene, data = roundtrip(root/f"eye{single}.glb", dict(morphs=["blink", "joy"]))
        assert ("blink.arc" in data["morphs"]) == (not single)
        keys = ["blink=.5"] if single else ["blink=.5", "blink.arc=1"]
        configure_subject(scene, Namespace(frame=None, rotate=[], prop=[], shape=keys, hide=[], only=[]))
        graph = bpy.context.evaluated_depsgraph_get()
        lids = [o.evaluated_get(graph) for o in scene.objects if o.name.startswith("Skin")]
        assert len(lids) == 2
        for lid in lids:
            # The test asset uses identity transforms and the same eye proxy after import.
            clearance = min(lid_fixture.front(v.co.x, v.co.z)-v.co.y for v in lid.data.vertices)
            assert clearance > .0004, clearance
    groom_fixture.test(Namespace(save=None, count=180))
    scene, data = roundtrip(root/"locks.glb", {}, include=lambda o: o.name.startswith("Portable"))
    assert data["images"] == 2 and data["primitives"] == 12
    assert all(o.type == "MESH" and o.data.uv_layers for o in scene.objects)


if __name__ == "__main__":
    for mod in ("hand_cage", "lid_fit", "shape_mix", "turn_chain", "strand_groom", "mesh_audit", "surfaces", "face_grid", "garment", "fold_mask", "pose_weights", "surface_fit", "triangle_fit",
                "render_views", "hand_pose", "motion_take", "motion_pair", "pose_sweep", "strand_audit", "spring_nodes", "strand_flex", "glb_geometry", "hand_review", "toon", "check_glb"):
        assert Path(sys.modules[mod].__file__).resolve().parent == skill/"scripts", mod
    # Blender expands braces and '#' in render paths, even in the OS temp directory.
    with tempfile.TemporaryDirectory(prefix="avatar-skill-", dir=Path.cwd()) as root:
        test(Path(root))
    print("All Blender and GLB checks passed for", skill)
