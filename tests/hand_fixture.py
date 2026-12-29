"""Synthetic landmarks in millimetres. Exercise the tool without a character."""
import argparse
from dataclasses import replace
from pathlib import Path
import sys

import bmesh
import bpy

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/avatar-studio/scripts"))
import hand_cage
from hand_cage import measurements, build_hand, bind_preview, landmarks, pose_preview
from hand_review import frame
from mesh_audit import Surface


def sample():
    path = Path(hand_cage.__file__).resolve().parents[1]/"assets/hand-study.json"
    return measurements(path)


def material(name, color, roughness):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*color, 1)
    node = mat.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value = mat.diffuse_color
    node.inputs["Roughness"].default_value = roughness
    return mat


def inspect(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    try:
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
        assert all(v.is_manifold for v in bm.verts)
        assert len(bm.verts)-len(bm.edges)+len(bm.faces) == 2
        assert bm.calc_volume(signed=True) > 0
        assert all(f.calc_area() > 0. for f in bm.faces)
    finally:
        bm.free()


def grip(rig, side, t):
    # Example motion for this specimen only. The thumb travels around the
    # other fingers. Linear simultaneous interpolation cuts through the index.
    limits = {"Index": (73, 87, 59), "Middle": (80, 84, 62),
              "Ring": (81, 85, 65), "Little": (75, 81, 59)}
    curl = {key: tuple(v*t for v in angles) for key, angles in limits.items()}
    curl["Thumb"] = (24.5*t**3, 43*t**3, 23*t**3)
    pose_preview(rig, side, curl, spread={"Thumb": -36*t})


def variations():
    source, _ = sample()
    for length, width in ((.92, .82), (1.12, .93), (.90, 1.08)):
        shape = {}
        for name, d in source.items():
            z0 = d.points[0][2]
            points = [(x*.90, y*.92, (z0+length*(z-z0))*.9) for x,y,z in d.points]
            shape[name] = replace(d, width=d.width*.9*width, depth=d.depth*.9, points=points)
        hand = build_hand("Variation", shape, wrist=(.041, .028), cuff=.015, web=.2)
        inspect(hand.data)
        assert len(hand.data.materials) == 3
        assert {p.material_index for p in hand.data.polygons} == {0, 1, 2}
        rig = bind_preview(hand, shape)
        assert not Surface(hand).contacts()["pairs"]
        pose_preview(rig, "L", {"Index": (2,5,2), "Middle": (4,6,3), "Ring": (6,7,4),
                              "Little": (8,8,5), "Thumb": (8,5,3)},
                     spread={"Index": 5, "Middle": 1, "Ring": -2, "Little": -6, "Thumb": -7})
        assert not Surface(hand).contacts()["pairs"]
    # An intentionally bad grip must not produce a false clean report.
    pose_preview(rig, "L", {"Thumb": (38, 35, 25)}, spread={"Thumb": 22})
    assert Surface(hand).contacts()["pairs"] > 0


def test(args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    variations()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = [material("Skin", (.86,.5,.345), .68), material("Nails", (.97,.57,.49), .24),
            material("Cuticle", (.49,.215,.16), .53)]
    data, palm = sample()
    for side in ("L", "R"):
        obj = build_hand("Study."+side, data, side=side, materials=mats, **palm)
        inspect(obj.data)
        assert all(abs(sum(w.weight for w in v.groups)-1) < 1.e-5 for v in obj.data.vertices)
        assert len(obj.vertex_groups) == 16
        assert {p.material_index for p in obj.data.polygons} == {0, 1, 2}
        obj.location.x = .086 if side == "L" else -.086
        bpy.context.view_layer.update()
        pts = landmarks(data, side, obj.matrix_world)
        wrist, length, basis = frame(pts, side)
        assert abs(basis.determinant()-1) < .0001 and basis.col[1].y > .9
        rig = bind_preview(obj, data, side)
        bpy.context.view_layer.update()
        assert (rig.matrix_world.translation-wrist).length < 1.e-5
        assert (obj.matrix_world.translation-wrist).length < 1.e-5
        graph = bpy.context.evaluated_depsgraph_get()
        inspect(obj.evaluated_get(graph).data)
        for step in range(11):
            grip(rig, side, step/10)
            snap = Surface(obj, graph)
            result = snap.contacts()
            assert result["pairs"] == 0, (side, step, result)
            if step == 10:
                gaps = [snap.gap([n+".03."+side], ["Hand."+side]) for n in data if n != "Thumb"]
                gaps.append(snap.gap(["Thumb.02."+side, "Thumb.03."+side],
                                     [n+"."+j+"."+side for n in ("Index", "Middle") for j in ("02", "03")]))
                print("Sampled grip gaps (mm)", [round(d*1000, 2) for d in gaps])
                assert max(gaps) < .0013
            if args.save:
                for bone in rig.pose.bones:
                    if not bone.name.startswith("Hand."):
                        bone.keyframe_insert(data_path="rotation_euler", frame=step+1)
        grip(rig, side, 0.)
        print(side, len(obj.data.vertices), "cage vertices. Rest to grip passed")
    bpy.context.scene.frame_set(1)
    bpy.context.scene.frame_end = 11
    if args.save:
        if args.save.exists():
            raise FileExistsError(args.save)
        bpy.ops.wm.save_as_mainfile(filepath=str(args.save.resolve()))
    print("Hand fixture passed")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--save", type=Path)
    test(ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []))
