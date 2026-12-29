"""Use a lower thumb base and different widths on a synthetic character."""
import json
import sys
from pathlib import Path
import tempfile

import bpy
import numpy as np

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"skills/avatar-studio/scripts"))
import hand_cage as hc
from mesh_audit import Surface


def test(root):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    example = Path(hc.__file__).resolve().parents[1]/"assets/hand-study.json"
    src = json.loads(example.read_text())
    src["digits"]["Thumb"].update(points=[[-20,-5,20],[-43,-18,41],[-53,-26,59],[-59,-29,73]],
                                  dorsal=[-.95,.25,-.2], width=18, depth=18)
    src["thumb_socket"] = [13, 49]
    src["digits"]["Index"]["diameters"] = [[15,15], [12,13], [10,10]]
    dest = root/"sample.json"
    dest.write_text(json.dumps(src))
    data, palm = hc.measurements(dest)
    assert abs(palm["thumb_socket"][1]-.049) < 1.e-7
    profile = hc._profile(data["Index"], palm["diameters"]["Index"])
    assert abs(profile[3][1]*data["Index"].width*2-.015) < 1.e-7
    assert abs(profile[10][2]*data["Index"].depth*2-.010) < 1.e-7
    objects = [hc.build_hand("Palm."+side, data, side=side, levels=1, **palm) for side in "LR"]
    bpy.context.view_layer.update()
    base = [np.array([v.co[:] for v in o.data.vertices]) for o in objects]
    np.testing.assert_allclose(base[0], base[1]*[-1, 1, 1], atol=1.e-7)
    for target in palm["thumb_socket"]:
        assert (np.abs(base[0][:, 2]-target) < 1.e-6).sum() >= 4
    for ob in objects:
        result = Surface(ob).contacts()
        assert not result["pairs"], result
    for invalid in (dict(thumb_socket=(.03, .01)), dict(thumb_socket=(.05, .12)),
                    dict(diameters={"Index":[(0., .01)]*3}), dict(diameters={"Other":[] })):
        try:
            hc.build_hand("Wrong", data, **{**palm, **invalid})
        except ValueError:
            pass
        else:
            raise AssertionError(invalid)
    print("Low thumb and measured digit checks passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as root:
        test(Path(root))
