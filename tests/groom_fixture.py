"""Synthetic layered tufts. No drawings or character meshes required."""
import argparse
from pathlib import Path
import sys

import bpy
import numpy as np

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/avatar-studio/scripts"))
from strand_groom import Guide, groom, portable_lock, strand_material, fibre_palette


def sample():
    # Root to tip. The same widths, depths and comb lines drive both representations.
    for path, width, depth, tone in [
        ([(-4, 0, 72), (20, 0, 57), (39, 1, 21), (58, 0, -8), (83, -1, -11)], 48, 25, 0),
        ([(-9, 5, 69), (-39, 4, 45), (-55, 3, 13), (-65, 0, -23), (-54, 1, -59)], 47, 24, 0),
        ([(-2, -14, 73), (12, -19, 52), (19, -20, 25), (29, -22, -5), (56, -24, -38)], 39, 20, 1),
        ([(-6, -15, 72), (-28, -24, 45), (-36, -26, 11), (-43, -23, -11), (-64, -18, -26)], 31, 19, 1),
        ([(-4, -27, 72), (1, -33, 41), (-6, -36, 1), (-3, -34, -41), (26, -27, -66)], 43, 24, 0),
        ([(-3, -43, 69), (-13, -48, 28), (-25, -48, -9), (-30, -41, -35), (-17, -37, -68)], 16, 12, 1),
    ]:
        yield Guide([tuple(c*.001 for c in p) for p in path],
                    [width*t*.001 for t in (.20,.93,1.,.65,.022)],
                    [depth*t*.001 for t in (.30,.91,1.,.84,.04)], (1.,0.,0.)), tone


def positions(data):
    arr = np.empty(3*len(data.points), dtype=np.float32)
    data.attributes["position"].data.foreach_get("vector", arr)
    return arr.reshape(len(data.curves), -1, 3)


def test(args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    palette = ((.073, .107, .202), (.55, .186, .084))
    colors = [fibre_palette("Fibre", rgb, sheen=.32) for rgb in palette]
    cards = [strand_material("Lock "+str(i), c, seed=i, sheen=.32, size=512)
             for i, c in enumerate(palette)]
    for i, (guide, tone) in enumerate(sample()):
        seed = 39+i
        path = groom(guide, args.count, .000105, seed=seed)
        assert np.isfinite(path.points).all() and (path.radii > 0).all()
        mats = colors[tone]
        obj = path.curves("Render", mats)
        preview = path.curves("Preview", mats, stride=7)
        portable = portable_lock("Portable", guide, [cards[tone]], seed=seed, sides=24, scale=.90)
        wisps = path.wisps("Portable accents", guide, count=17, width=.00055, material=cards[tone], samples=20)
        assert len(wisps.data.polygons) == 17*19*3 and not wisps.data.validate()
        assert all(p.area > 0 for p in wisps.data.polygons)
        assert obj.type == "CURVES" and len(obj.data.curves) == args.count
        assert np.array_equal(positions(obj.data)[::7], positions(preview.data))
        assert len(obj.data.attributes["material_index"].data) == args.count
        assert len(portable.data.uv_layers[0].data) == 23*24*4
        assert all(p.area > 0 for p in portable.data.polygons)
        assert not portable.data.validate()
        if i == 0:
            again = groom(guide, args.count, .000105, seed=seed)
            assert np.array_equal(path.points, again.points)
            assert np.array_equal(path.radii, again.radii)
    if args.save:
        if args.save.exists():
            raise FileExistsError(args.save)
        bpy.ops.wm.save_as_mainfile(filepath=str(args.save.resolve()))
    print("Groom checks passed", args.count*6, "render fibres")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--save", type=Path)
    ap.add_argument("--count", type=int, default=180)
    test(ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []))
