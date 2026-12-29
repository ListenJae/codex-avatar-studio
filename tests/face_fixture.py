"""Procedural asymmetric three-opening head in a disposable scene."""
import math
from pathlib import Path
import sys

import bpy
import bmesh

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"skills/avatar-studio/scripts"))

from face_grid import FaceGrid, section
import lid_fit
from surfaces import loft


def test():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    n = 64
    cage = FaceGrid(n)

    def sample(height, radius=1.):
        return section(n, height, left=.128*radius, right=.092*radius, front=.109*radius, back=.118*radius,
                       curvature=2.4, sculpt=lambda i, p: (p[0], p[1]-.002*float(i==32), p[2]))

    def edge(z, start, end, gap):
        base = sample(z)
        for k in range(start+1, end):
            x, y, _ = base[k]
            base[k] = x, y, z+gap*math.sin(math.pi*(k-start)/(end-start))
        return base

    def lower(z, a, b):
        return a, edge(z, a, b, -.006)[a+1:b]

    cage.add(sample(.156, .1))
    cage.add(sample(.123, .68))
    top = cage.add(sample(.075))
    left, right = edge(.031, 35, 42, .018), edge(.031, 23, 30, .014)
    border = cage.add(right[:32]+left[32:])
    count = len(cage.points)
    for cases in [dict(a=lower(.03, 12, 22), b=lower(.03, 22, 24)), {"a": (64, [(0,0,0)])},
                  {"x": (30, [])}, {"a": (35, [(1., 2., float("nan"))])}]:
        try:
            cage.split(cases)
        except ValueError:
            pass
        else:
            raise AssertionError(cases)
        assert len(cage.points) == count and not cage.margins
    under = cage.split({"left":lower(.031, 35, 42), "right":lower(.031, 23, 30)})
    lower_row = cage.add(sample(.005))
    cage.add(sample(-.025))
    cage.add(edge(-.054, 28, 36, .004))
    cage.split({"mouth":lower(-.054, 28, 36)})
    cage.add(sample(-.083, .9))
    # A nonplanar, narrowing jaw followed by a continuous neck section.
    jaw = sample(-.114, .55)
    underside = [(x, y+.016, -.122+.16*y) for x,y,z in sample(-.12,.39)]
    neck = sample(-.146, .31)
    rim = sample(-.183, .34)
    profile = [jaw, underside, neck, rim]
    rows = loft(profile, [0., .5, 1., 1.5, 2., 2.5, 3.])
    assert len(rows) == 7 and len(rows[0]) == n
    assert max(abs(value-rows[2][k][j]) for k,p in enumerate(underside) for j,value in enumerate(p)) < 1.e-7
    for row in rows:
        cage.add(row)
    midpoint = loft(profile, [1.5], corners=[1, 2])[0][2]
    assert all(abs(a-(b+c)/2.) < 1.e-7 for a,b,c in zip(midpoint, underside[2], neck[2]))
    for bad in [[-1], [4], [.5, .3], [float("nan")]]:
        try:
            loft(profile, bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)
    original = list(cage.points)
    travel = cage.fair([.59]*len(cage.points), passes=8, max_travel=.001)
    assert .0001 < travel < .00100001
    for rim in cage.margins.values():
        assert all(cage.points[i] == original[i] for i in rim.loop)
    obj = cage.object("Portrait")
    assert not obj.data.validate()
    m = bmesh.new()
    try:
        m.from_mesh(obj.data)
        assert sum(e.is_boundary for e in m.edges) == 14+14+16
        assert not any(e.is_wire or (not e.is_boundary and not e.is_manifold) for e in m.edges)
        assert all(f.calc_area() > 1.e-8 for f in m.faces)
        assert all(v.normal.length > .98 for v in m.verts)
    finally:
        m.free()
    for poly in obj.data.polygons:
        u = [obj.data.uv_layers.active.data[j].uv.x for j in poly.loop_indices]
        if len(u) == 4:
            assert abs(max(u)-min(u)-1/n) < 1.e-6
    for name in ("left", "right", "mouth"):
        opening = cage.margins[name]
        assert set(opening.upper) & set(opening.lower) == {opening.upper[0], opening.upper[-1]}
        assert len(opening.loop) == len(set(opening.loop))
    rim = cage.margins["left"]
    assert set(border) - set(under) == set(border[24:30]+border[36:42])
    seam = [(cage.points[a][0], cage.points[a][1], .031) for a in rim.upper]
    key, _ = lid_fit.fit(obj, "wink", seam, [([rim.upper, top[35:43]],[1.,0.]),
                                             ([rim.lower, lower_row[35:43]],[1.,0.])])
    for a,b in zip(rim.upper, rim.lower):
        assert (key.data[a].co-key.data[b].co).length < 1.e-7
    for i in cage.margins["right"].loop:
        assert (key.data[i].co-obj.data.vertices[i].co).length == 0.
    print("Face grid and one-sided blink passed")


if __name__ == "__main__":
    test()
