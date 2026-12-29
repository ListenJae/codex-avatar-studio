"""An open cut with a through-hole, support rows and separate trim."""
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Vector

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"skills/avatar-studio/scripts"))
from fold_mask import FoldMask, mask_png
import toon
import numpy as np
from garment import boundary, lined_panel, even_lining


def rejects(fn, *args, **opts):
    try:
        fn(*args, **opts)
    except ValueError:
        return
    raise AssertionError("Invalid panel accepted")


def test():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for ao in (0., .4):
        mat = toon.ramp("Skin", [(-1., (.1,.1,.1)), (1., (.5,.5,.5))], light=(0,1,1), occlusion=ao)
        tree = mat.node_tree
        layer = tree.nodes.new("ShaderNodeVertexColor")
        layer.layer_name = "Shadow"
        pigment = tree.nodes.new("ShaderNodeMixRGB")
        pigment.blend_type = "MULTIPLY"
        emit = next(n for n in tree.nodes if n.type == "EMISSION")
        base = emit.inputs[0].links[0].from_socket
        tree.links.new(base, pigment.inputs[1])
        tree.links.new(layer.outputs[0], pigment.inputs[2])
        tree.links.new(pigment.outputs[0], emit.inputs[0])
        factor = toon.tint_blend(mat, "Shadow", "Open")
        assert pigment.inputs[1].links[0].from_socket == base
        assert pigment.inputs[2].links[0].from_node == factor.node
        assert factor.node.inputs[1].links[0].from_node == layer
        assert factor.node.inputs[2].links[0].from_node.layer_name == "Open"
        assert factor.default_value == 0.
        rejects(toon.tint_blend, mat, "Shadow", "Open")
        rejects(toon.tint_blend, mat, "None", "Open")
    paint = FoldMask(8, 8)
    # Crossing the two triangles' common diagonal must not double the shadow.
    square = [(0., 0., .5), (1., 0., .5), (1., 1., .5), (0., 1., .5)]
    assert paint.plane(*square) == 64
    assert np.all(paint.pixels == .5)
    top = [(0., 1., .1), (.25, 1., .4), (.25, .75, .8), (0., .75, .5)]
    assert paint.plane(*reversed(top)) == 4
    assert 0 < paint.pixels[0, 0] < paint.pixels[1, 1] < paint.pixels[-1, -1]
    assert paint.plane(*([(1., 0., 1.)]*3)) == 0
    rejects(paint.plane, *top[:2])
    rejects(paint.plane, *top, (2., 0., .5))
    rejects(paint.plane, *top, (0., 0., float("nan")))
    rejects(mask_png, np.array([[1.]]), neutral=0.)
    rejects(mask_png, np.array([[-1.]]))
    # Check actual decoded Blender pixel positions and sRGB transfer.
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as tmp:
        file = Path(tmp)/"fold.png"
        file.write_bytes(paint.png(neutral=.73))
        img = bpy.data.images.load(str(file))
        actual = np.asarray(img.pixels[:]).reshape(8, 8, 4)
        assert img.colorspace_settings.name == "sRGB"
        # Blender's 8-bit image.pixels exposes normalized stored channel values.
        encoded = actual[::-1, :, 0]
        light = np.where(encoded <= .04045, encoded/12.92, ((encoded+.055)/1.055)**2.4)
        assert np.allclose(light, paint.pixels*.73, atol=.005)
        bpy.data.images.remove(img)
    grid = [0., .060, .157, .159, .226]
    outer = [Vector((x,0,z)) for z in grid for x in grid]
    lining = [p+Vector((.006 if i%5==2 else 0.,.004,0.)) for i,p in enumerate(outer)]
    uv = [(x/.226,z/.226) for z in grid for x in grid]
    faces = [(i, i+1, i+6, i+5) for i in range(20) if i%5 < 4 and i != 6]
    mats = [bpy.data.materials.new(k) for k in ("Outer", "Lining", "Piping")]
    assert sorted(len(v) for v in boundary(faces, 25)) == [4, 16]
    rejects(boundary, faces+[faces[1]], 25)
    rejects(boundary, faces[:-1]+[faces[-1][::-1]], 25)
    rejects(boundary, [(0,1,2), (2,3,4)], 5)
    rejects(lined_panel, "Fold", outer, lining, faces, mats)
    safe = even_lining(outer, lining, faces, slope=.3)
    rejects(lined_panel, "Inverted", outer, safe, faces, mats, flip=True)
    rejects(lined_panel, "Bad UV", outer, safe, faces, mats, pattern=uv[:10])
    rejects(lined_panel, "No gap", outer, outer, faces, mats)
    assert len(bpy.data.meshes) == 0
    panel = lined_panel("Hollow", outer, safe, faces, mats, pattern=uv)
    data = panel.data
    assert len(data.vertices) == 50 and len(data.polygons) == 50
    assert all(data.vertices[i].co == p for i,p in enumerate(outer))
    bm = bmesh.new()
    bm.from_mesh(data)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    assert bm.calc_volume(signed=True) > 0
    bm.free()
    layer = data.uv_layers.active
    for face in data.polygons:
        for i in face.loop_indices:
            u,v = layer.data[i].uv
            assert 0 < u < 1 and 0 < v < 1
            if face.material_index == 2:
                assert v < .1
            else:
                assert v > .1 and (u < .5) == (face.material_index == 0)
    print("Lining, hole and edge UV checks passed")


if __name__ == "__main__":
    test()
