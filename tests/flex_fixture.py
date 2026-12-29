"""Bent curves preserve each control edge and its own root in a reloaded file."""
import sys
from pathlib import Path
import tempfile
import bpy
import numpy as np

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"skills/avatar-studio/scripts"))
from strand_flex import flex_group, attach


def test(root):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    curves = bpy.data.hair_curves.new("Fibres")
    curves.add_curves([4, 3, 4])
    curves.set_types(type="CATMULL_ROM")
    pos = np.array([(0, 0, 0), (0, 0, .02), (.001, .002, .063), (-.01, .02, .092),
                    (.06, .01, 0), (.048, .012, .062), (.04, .013, .103),
                    (.1, 0, 0), (.1, 0, .02), (.101, .002, .063), (.09, .02, .092)], dtype="f4")
    curves.attributes["position"].data.foreach_set("vector", pos.ravel())
    obj = bpy.data.objects.new("Locks", curves)
    signal = bpy.data.objects.new("Input", None)
    panel = bpy.data.objects.new("Controls", None)
    panel["Flex"] = 1.
    for item in (obj, signal, panel):
        scene.collection.objects.link(item)
    group = flex_group()
    attach(obj, group, signal, [1., .55, 0.], gain=.5, limit=12., control=(panel, "Flex"))
    path = root/"bend.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    obj = scene.objects["Locks"]
    panel = scene.objects["Controls"]
    signal = scene.objects["Input"]

    def bend(angles, strength=1.):
        panel["Flex"] = strength
        panel.update_tag()
        signal.location = angles
        bpy.context.view_layer.update()
        ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        xyz = np.empty_like(pos)
        ev.data.attributes["position"].data.foreach_get("vector", xyz.ravel())
        assert np.isfinite(xyz).all()
        assert np.max(np.abs(xyz[[0, 4, 7]]-pos[[0, 4, 7]])) < 1.e-7
        assert np.max(np.abs(xyz[7:]-pos[7:])) < 1.e-7
        for k, j in [(0, 4), (4, 7), (7, 11)]:
            lengths = lambda v: np.linalg.norm(np.diff(v[k:j], axis=0), axis=1)
            assert np.max(np.abs(lengths(pos)-lengths(xyz))) < 1.e-7
        return xyz

    np.testing.assert_allclose(bend((0, 0, 0)), pos, atol=1.e-7)
    a = bend((0, .8, 0))
    assert a[3, 0]-pos[3, 0] > .004 and a[6, 0]-pos[6, 0] > .002
    np.testing.assert_allclose(bend((0, 2., 0)), a, atol=1.e-7)
    np.testing.assert_allclose(bend((1., 0, -.1), 0.), pos, atol=1.e-7)
    b = bend((0, -.8, 0))
    assert b[3, 0] < pos[3, 0] < a[3, 0]
    half = bend((0, .8, 0), .5)
    assert pos[3, 0] < half[3, 0] < a[3, 0]
    print("Per-strand control length, limits and anchor tests passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as root:
        test(Path(root))
