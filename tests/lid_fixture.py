"""An isolated curved eye study to check a closure in depth, not just in projection."""
import argparse
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/avatar-studio/scripts"))
from lid_fit import chord_guard, ellipsoid, fit
from surfaces import surface


front = ellipsoid((0., .011, 0.), (.032, .017, .029))
X = [i / 40 for i in range(-48, 49)]
APERTURE = X[8:-8]


def color(rgb):
    m = bpy.data.materials.new("Study")
    m.use_nodes = True
    m.diffuse_color = (*rgb, 1.)
    shader = m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = m.diffuse_color
    shader.inputs["Roughness"].default_value = .68
    shader.inputs["Emission Color"].default_value = m.diffuse_color
    shader.inputs["Emission Strength"].default_value = .31
    return m


def point(x, z, gap=0.):
    return Vector((x, front(x, z)-gap, z))


def dot(name, x, z, rx, rz, offset, mat):
    path = [point(x + rx*math.cos(a*.1), z + rz*math.sin(a*.1), offset) for a in range(63)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(path+[point(x, z, offset)], [], [(63, i, (i+1)%63) for i in range(63)])
    mesh.materials.append(mat)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)


def eye():
    rows = [[point(u*.020, z) for u in APERTURE] for z in [i*.0005 for i in range(-23, 24)]]
    globe = surface("Eye shell", rows, wrap=False)
    globe.data.materials.append(color((.87, .88, .93)))
    ring = []
    for r in (.00001, .0034, .0041, .0059, .0072, .0077, .0084):
        ring.append([point(r*math.cos(k*math.tau/80), .001+r*1.14*math.sin(k*math.tau/80), .00018)
                     for k in range(80)])
    iris = surface("Iris", ring, flip=True)
    for rgb in [(.012,.013,.048), (.017,.06,.11), (.02,.134,.20), (.026,.314,.39),
                (.082,.58,.6), (.24,.89,.75)]:
        iris.data.materials.append(color(rgb))
    for p in iris.data.polygons:
        k, i = divmod(p.index, 80)
        height = math.sin(i*math.tau/80)
        p.material_index = (0, 1, 2 + (height < -.3), 3+int(height < -.28)+int(height < -.85),
                            2 + int(height < 0), 0)[k]
    white = color((1.,1.,1.))
    dot("Catch", -.0038, .004, .00181, .00158, .00036, white)
    dot("Pin", .00455, -.0024, .00071, .00078, .00036, white)
    return globe


def edge(u, sign):
    return .0021*u + (.0096 if sign > 0 else -.0064)*max(0., 1.-u*u)**.82


def seam(u, happy, gap):
    z = .0021*u + (.0041 if happy else -.0032)*max(0., 1-u*u)
    return point(u*.020, z, gap)


def lids(single):
    ink = color((.026, .014, .029))
    skin = color((.86,.485,.349))
    lids, parts = [], []
    guards = {}
    if single:
        margins = [[point(u*.020, edge(u, sign), .00067) for u in X] for sign in (1, -1)]
        for happy in (False, True):
            guards[happy] = chord_guard(margins, [seam(u, happy, .00067) for u in X],
                                        front, clearance=.00051)
    for sign in (1, -1):
        for line in (False, True):
            samples = APERTURE if line else X
            margin = [edge(u, sign) for u in samples]
            gap = .00108 if line else .00067
            if line:
                fs = (0., .5, 1.)
                far = [v + sign*.00198*(.82+u*.46)*(1.01-u*u)**.44*(1 if sign>0 else .25)
                       for u, v in zip(samples, margin)]
            else:
                fs = tuple(i/10 for i in range(11))
                far = [sign*.017]*len(margin)
            rows = [[point(u*.020, z+f*(end-z), gap) for u, z, end in zip(samples, margin, far)] for f in fs]
            obj = surface("Line" if line else "Skin", rows, wrap=False, flip=sign < 0)
            obj.data.materials.append(ink if line else skin)
            idx = [[j*len(samples)+i for i in range(len(samples))] for j in range(len(fs))]
            influence = [1. if line else 1-f for f in fs]
            for happy, key in enumerate(("blink", "joy")):
                guard = guards[happy][8:-8] if single and line else guards.get(happy)
                fit(obj, key, [seam(u, happy, gap) for u in samples], [(idx, influence)],
                    profile=front, guard=guard)
            parts.append(obj)
            if not line:
                lids.append(obj)
    return lids, parts


def test(args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    eye()
    skin, parts = lids(args.single)
    graph = bpy.context.evaluated_depsgraph_get()
    for key in ("blink", "joy"):
        for weight in (0., .25, .5, .75, .93, 1., 0.):
            for obj in parts:
                obj.data.shape_keys.key_blocks[key].value = weight
            bpy.context.view_layer.update()
            meshes = [obj.evaluated_get(graph).data for obj in skin]
            clearance = min(front(v.co.x, v.co.z)-v.co.y for m in meshes for v in m.vertices)
            error = max((m.vertices[i].co-seam(u, key == "joy", .00067)).length
                        for m in meshes for i, u in enumerate(X))
            print(key, weight, "clearance", round(clearance, 7), "edge error", round(error, 7))
            assert clearance > .0004
            assert all(p.normal.y < 0 for mesh in meshes for p in mesh.polygons)
            if weight == 1:
                assert error < (.0025 if args.single else 1.e-6)
                assert all((meshes[0].vertices[i].co-meshes[1].vertices[i].co).length < 1e-6
                           for i in range(len(X)))
                # Probe visibility of the underlying shell through the closed eye.
                trees = [BVHTree.FromObject(obj, graph) for obj in skin]
                for u in APERTURE[::2]:
                    for z in range(-10, 11):
                        p = point(u*.020, z*.001)
                        for d in ((0,-1,0), (1.08,-1,0), (-1.08,-1,0)):
                            assert any(t.ray_cast(p, Vector(d))[0] is not None for t in trees)
    if args.save:
        if args.save.exists():
            raise FileExistsError(args.save)
        bpy.ops.wm.save_as_mainfile(filepath=str(args.save.resolve()))
    print("Lid checks passed")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--single", action="store_true")
    ap.add_argument("--save", type=Path)
    test(ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []))
