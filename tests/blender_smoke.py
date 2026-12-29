"""Run with blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/blender_smoke.py"""
from pathlib import Path
import sys

import bpy

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/avatar-studio/scripts"))
from surfaces import section, lock_sections, surface
from toon import outline, ramp


def reject(call):
    before = len(bpy.data.meshes)
    try:
        call()
    except ValueError:
        assert len(bpy.data.meshes) == before
        return
    raise AssertionError("Expected ValueError")


def test():
    group = bpy.data.collections.new("Fixture")
    bpy.context.scene.collection.children.link(group)
    n = 12
    rings = [section(z, 0.3, 0.2, 0.1, 0.17, count=n) for z in [0, 0.4, 0.9]]
    obj = surface("Sections", rings, collection=group)
    mesh = obj.data
    assert obj.name in group.objects
    assert len(mesh.polygons) == n * 2 and len(mesh.vertices) == n * 3
    assert abs(max(v.co.x for v in mesh.vertices) - 0.3) < 1e-5
    assert abs(min(v.co.x for v in mesh.vertices) + 0.2) < 1e-5
    assert all(p.normal.xy.dot(p.center.xy) > 0 for p in mesh.polygons)
    assert not mesh.validate()
    seam = {round(mesh.uv_layers.active.data[l.index].uv.x, 4)
            for l in mesh.loops if l.vertex_index == 0}
    assert seam == {0, 1}

    path = [(0, 0, .75), (.02, -.04, .5), (.08, -.05, .26), (.13, .01, 0)]
    lock = lock_sections(path, [.06, .1, .07, .003], [.01, .03, .01, .002], axis=(1, 0, 0))
    tuft = surface("Guide", lock)
    assert len(tuft.data.polygons) == 30
    assert not tuft.data.validate()
    assert all(p.area > 0 for p in tuft.data.polygons)
    panel = surface("Panel", [[(x, 0, z) for x in range(3)] for z in range(2)], wrap=False, flip=True)
    assert len(panel.data.polygons) == 2 and panel.data.polygons[0].normal.y > 0

    reject(lambda: section(0, 1, 0, 2, 3))
    reject(lambda: surface("Collapsed", [rings[0], rings[0]]))
    reject(lambda: surface("Broken", [rings[0], rings[1][:-1]]))
    reject(lambda: lock_sections([(0, 0, 0), (0, 0, 1)], [1, 1], [1, 1], axis=(0, 0, 1)))
    mat = ramp("Swatch", [(-1., (.05,.02,.03)), (.3, (.6,.2,.1)), (1., (1.,.7,.5))],
               light=(1, -1, 1), occlusion=.2, distance=.12)
    panel.data.materials.append(mat)
    shell = outline(panel, .002, (.025, .01, .012))
    graph = bpy.context.evaluated_depsgraph_get()
    faces = panel.evaluated_get(graph).data.polygons
    assert shell.use_flip_normals and len(faces) == 4
    assert {p.material_index for p in faces} == {0, 1}
    reject(lambda: ramp("Invalid", [(1, (1,0,0)), (0, (0,1,0))], light=(0,0,1)))
    print("Blender surface checks passed")


if __name__ == "__main__":
    test()
