"""Synthetic layered tufts. No drawings or character meshes required."""
import argparse
from pathlib import Path
import sys

import bpy
import numpy as np

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/avatar-studio/scripts"))
from strand_groom import Guide, comb_palette, groom, surface_groom, flow_uv, strand_grain, portable_lock, strand_material, fibre_palette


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


def tangles():
    """A plane between two strands must not hit a tip-to-next-root segment."""
    from strand_groom import Strands
    from mesh_audit import Surface
    import strand_audit
    xyz = np.array([[(-.4,-.3,1),(-.4,0,.8),(-.4,.3,.7)],
                    [(.4,-.3,-1),(.4,0,-.8),(.4,.3,-.7)]], dtype=np.float32)
    bundle = Strands(xyz, np.full((2,3), .0001), np.array([0.,0.]))
    ob = bundle.curves("Threads")
    bpy.ops.mesh.primitive_plane_add(size=2)
    proxy = bpy.context.object
    bpy.context.view_layer.update()
    assert strand_audit.select(bpy.context.scene, [["Thre*", "Pla*"]]) == [(ob.name, proxy.name)]
    grid = Surface(proxy)
    assert not strand_audit.Bundle(ob).crosses(grid)["crossings"]
    ob.location.z = .76
    bpy.context.view_layer.update()
    hit = strand_audit.Bundle(ob).crosses(grid)
    assert hit["crossings"] == hit["hit_strands"] == 1, hit
    assert hit["examples"][0]["strand"] == 1 and hit["examples"][0]["point"] == 1
    assert abs(hit["examples"][0]["world"][2]) < 1.e-6

    # All four knots clear the floor. The bowed center passes through it.
    points = np.array([[(-.45,0,.189), (-.15,0,.019), (.15,0,.019), (.45,0,.189)]], dtype="f")
    bowed = Strands(points, np.full((1,4), .003, dtype="f"), np.array([.5])).curves("Arch")
    bpy.context.view_layer.update()
    test = strand_audit.Bundle(bowed)
    assert test.crosses(grid, clearance=0.)["hit_strands"] == 0
    assert test.crosses(grid, clearance=.017)["grazes"] >= 1
    mid = test.crosses(grid, clearance=0., catmull=True)
    assert mid["grazes"] == 1 and mid["examples"][0]["along"] == .5, mid
    assert strand_audit.Bundle(ob).crosses(grid, clearance=0., catmull=True)["hit_strands"] == 1
    bowed.location.z = .08
    bpy.context.view_layer.update()
    assert not strand_audit.Bundle(bowed).crosses(grid, clearance=0., catmull=True)["hit_strands"]


def test(args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tangles()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    grain = strand_grain(seed=55, width=256, height=96)
    assert grain.shape == (96, 256) and .15 <= grain.min() < grain.max() <= 2.201
    assert np.array_equal(grain, strand_grain(seed=55, width=256, height=96))
    assert .02 < np.std(grain) < .36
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
        # Match the exact asymmetric mesh, including the non-elliptic ridge.
        rings = np.array([v.co[:] for v in portable.data.vertices]).reshape(24, 24, 3)
        layer = flow_uv(portable.data, 24, seam=.15, repeat=.8)
        for poly in portable.data.polygons:
            u = [layer.data[k].uv.x for k in poly.loop_indices]
            assert abs(max(u)-min(u)-.8/24) < 1.e-6
        portable.data.uv_layers.remove(layer)
        opt = dict(lift=.00055, spread=.0012, turns=(-.1, .62), seed=seed, steps=19)
        grid = np.linspace(.2, 1.6, 24)[:, None]*np.ones((24,24))
        sheen = surface_groom(rings, 75, .00008, light=grid, **opt)
        assert np.allclose(sheen.light[:, 0], .2) and np.all(np.diff(sheen.light, axis=1) > 0)
        assert np.max(sheen.light) <= 1.6001
        normal = rings-rings.mean(axis=1, keepdims=True)
        comb = surface_groom(rings, 75, .00008, light=grid, normals=normal, tone_group=.8, **opt)
        assert np.array_equal(comb.points, sheen.points)
        assert np.allclose(np.linalg.norm(comb.normals, axis=2), 1.)
        if i == 0:
            tones = comb_palette("Blade", [(-1., palette[0]),(1., palette[1])], light=(0.,-1.,1.))
            comb = comb.split_tips(guide, [(-.001, 0., 0.), (.001, 0., 0.)])
            native = comb.curves("Comb", tones, stride=3).data
            stored = np.empty_like(comb.normals[::3])
            native.attributes["flow_normal"].data.foreach_get("vector", stored.ravel())
            assert np.array_equal(stored, comb.normals[::3])
            assert len(tones) == 5 and all(n.attribute_name.startswith("flow_")
                                          for n in tones[0].node_tree.nodes if n.type == "ATTRIBUTE")
            for args_bad in (dict(normals=normal*0.), dict(normals=normal[:2]), dict(tone_group=-1)):
                try:
                    surface_groom(rings, 75, .00008, **args_bad, **opt)
                except ValueError:
                    pass
                else:
                    raise AssertionError("Invalid comb attributes accepted")
        try:
            surface_groom(rings, 75, .00008, light=grid[:, :11], **opt)
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid light field was accepted")
        assert np.array_equal(sheen.points, surface_groom(rings, 75, .00008, **opt).points)
        assert np.all(np.isfinite(sheen.points)) and np.min(sheen.radii) > 0
        assert np.all(sheen.radii[:, -1] < .1*sheen.radii[:, 0])
        origin = rings[0].mean(axis=0)
        roots = np.linalg.norm(sheen.points[:, 0]-origin, axis=1)
        radii = np.linalg.norm(rings[0]-origin, axis=1)
        assert roots.max() < radii.max() and roots.min() > .7*radii.min()
        tips = [(-.003, .0005, 0.), (.001, .002, 0.), (.003, .0002, .002)]
        swept = sheen.split_tips(guide, tips, start=.64, shares=[1., 2., 2.], soften=0.)
        assert np.array_equal(swept.points[:, :12], sheen.points[:, :12])
        lengths = np.linalg.norm(swept.points[:, -1]-sheen.points[:, -1], axis=1)
        expected = np.repeat(np.linalg.norm(tips, axis=1), [15, 30, 30])
        assert np.allclose(np.sort(lengths), np.sort(expected), atol=2.e-7)
        assert np.array_equal(swept.light, sheen.light)
        assert not np.shares_memory(swept.radii, sheen.radii)
        for bad in [dict(start=.99), dict(shares=[1., 0., 1.]), dict(soften=2.)]:
            try:
                sheen.split_tips(guide, tips, **bad)
            except ValueError:
                pass
            else:
                raise AssertionError("Invalid split accepted")
        mats = fibre_palette("Tint", palette[tone], surface_light=True)
        assert all(any(n.type == "ATTRIBUTE" and n.attribute_name == "flow_light"
                       for n in m.node_tree.nodes) for m in mats)
        full = sheen.curves("Overcoat", mats)
        draft = sheen.curves("Detail", mats, stride=5)
        assert np.array_equal(positions(full.data)[::5], positions(draft.data))
        buff = np.empty(sheen.light[::5].size, dtype=np.float32)
        draft.data.attributes["flow_light"].data.foreach_get("value", buff)
        assert np.array_equal(buff, sheen.light[::5].ravel())
        try:
            surface_groom(rings[:, [0, 1, 2, 0]], 75, .00008, **opt)
        except ValueError:
            pass
        else:
            raise AssertionError("Duplicated seam was accepted")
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
