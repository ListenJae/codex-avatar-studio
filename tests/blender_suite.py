"""Exercise the individual studies, GLB conversions and a saved-file review.

Run in Blender's factory-startup background process only. The optional --skill
argument points at an installed skill folder for an independent smoke test.
"""
from argparse import ArgumentParser, Namespace
from pathlib import Path
import sys
import tempfile

import bpy

if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Use a disposable background process")

tests = Path(__file__).resolve().parent
p = ArgumentParser()
p.add_argument("--skill", type=Path, default=tests.parent/"skills/avatar-studio")
skill = p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []).skill.resolve(strict=True)
sys.path[:0] = [str(skill/"scripts"), str(tests)]

from check_glb import read_glb, inventory, check
from hand_review import run
from render_views import load_model, configure_subject
import blender_smoke
import groom_fixture
import hand_fixture
import lid_fixture
import turn_fixture


def roundtrip(dest, contract, *, include=lambda ob: ob.type in {"ARMATURE", "MESH"}):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.context.scene.objects:
        if include(obj):
            obj.select_set(True)
    result = bpy.ops.export_scene.gltf(filepath=str(dest), export_format="GLB", use_selection=True,
                                       export_animations=False, export_apply=True)
    assert "FINISHED" in result
    report = inventory(read_glb(dest))
    check(report, dict(embedded=True, **contract))
    assert not report["errors"], report
    return load_model(dest), report


def test(root):
    blender_smoke.test()
    turn_fixture.test()
    hand_fixture.test(Namespace(save=root/"hand.blend"))
    scene, data = roundtrip(root/"hand.glb", dict(skinned=True, joints=["Thumb.03.L", "Index.02.R"]))
    assert data["jointCount"] == 32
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
    for mod in ("hand_cage", "lid_fit", "turn_chain", "strand_groom", "mesh_audit", "surfaces",
                "render_views", "hand_review", "toon", "check_glb"):
        assert Path(sys.modules[mod].__file__).resolve().parent == skill/"scripts", mod
    # Blender expands braces and '#' in render paths, even in the OS temp directory.
    with tempfile.TemporaryDirectory(prefix="avatar-skill-", dir=Path.cwd()) as root:
        test(Path(root))
    print("All Blender and GLB checks passed for", skill)
