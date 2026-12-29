"""Pure geometry tests, plus an optional transparent mask fixture."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]/"skills/avatar-studio"
sys.path.insert(0, str(ROOT/"scripts"))
from sheet_fit import View, edges, fit, measure, read_view


class LandmarkTests(unittest.TestCase):
    def test_oblique(self):
        cams = {"a": View(48, (332, 785), 510, 12), "b": View(-36, (450, 960), 962, -27)}
        true = [-.38, .014, 1.23]
        samples = {name: cam.project(true) for name, cam in cams.items()}
        result = fit(cams, samples, [true[0]+.01, *true[1:]])
        self.assertEqual(result["rank"], 3)
        for a, b in zip(true, result["xyz"]):
            self.assertAlmostEqual(a, b)
        for record in result["views"].values():
            self.assertLess(record["fit"]["pixels"], 1.e-8)
            self.assertGreater(record["model"]["pixels"], 1.)

    def test_opposite(self):
        cams = dict(front=View(0, [0, 0], 1000), back=View(180, [0, 0], 250))
        result = fit(cams, dict(front=[50, -800, 3], back=[-15, -190]))
        self.assertAlmostEqual(result["xyz"][0], .0525)
        self.assertIsNone(result["xyz"][1])
        self.assertAlmostEqual(result["xyz"][2], .79)
        self.assertAlmostEqual(result["views"]["front"]["fit"]["offset"][0], 2.5)
        self.assertAlmostEqual(result["views"]["back"]["fit"]["offset"][1], -7.5)
        self.assertEqual(result["rank"], 2)

    def test_unknown(self):
        side = fit({"a": View(90, [0, 0], 2)}, {"a": [3, 4]})
        self.assertIsNone(side["xyz"][0])
        self.assertAlmostEqual(side["xyz"][1], 1.5)
        off = fit({"a": View(45, [0, 0], 2, 17)}, {"a": [3, 4]})
        self.assertEqual(off["xyz"], [None]*3)
        self.assertLess(off["views"]["a"]["fit"]["pixels"], 1.e-8)

    def test_invalid(self):
        cams = {"x": View(10, [10, 10], 10), "y": View(189, [11, 11], 12)}
        for marks in ({}, {"x":[0, 0], "y":[0, 0]}, {"x":[0, 0, 0]}, {"x":[float("nan"), 0]},
                      {"z":[0, 0]}, {"x":[1]}):
            with self.assertRaises(ValueError):
                fit(cams, marks)
        with self.assertRaises(ValueError):
            View(0, [0, 0], 0)
        with self.assertRaises(ValueError):
            View(0, [0, 0], 1, 90)

    def test_example(self):
        data = json.loads((ROOT/"assets/landmarks.json").read_text(encoding="utf8"))
        out = measure(data)
        self.assertTrue(out["profiles_deferred"])
        self.assertEqual(out["points"]["clasp"]["rank"], 2)
        self.assertEqual(out["points"]["ear.L"]["rank"], 3)
        with self.assertRaises(ValueError):
            measure(data, {"unknown":[0, 0, 0]})

    @unittest.skipUnless(importlib.util.find_spec("PIL"), "Optional edge scan uses Pillow")
    def test_scan(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            pic = Image.new("RGBA", (60, 40), (0, 0, 0, 0))
            pic.paste((33, 44, 99, 255), (12, 10, 21, 18))
            pic.paste((131, 21, 21, 150), (38, 10, 45, 15))
            pic.save(path/"test.png")
            cfg = dict(size=[60, 40], center=[1, 0, 2], height=4, pitch=0)
            data = dict(camera=cfg, views=[dict(yaw=360, file="test.png")])
            (path/"views.json").write_text(json.dumps(data))
            v = View(0, [100, 90], 20)
            cam, mask = read_view(path, v)
            self.assertEqual(cam.origin, (20, 40))
            pred = [dict(name="both", y=35, extent=[85, 149]), dict(name="left", y=35, extent=[87, 99],
                    window=[70, 111]), dict(name="clip", y=35, extent=[90, 96], window=[90, 100]),
                    dict(name="empty", y=19, extent=[85, 149]), dict(name="off", y=180, extent=[85, 149])]
            out = edges(v, cam, mask, pred)
            self.assertEqual(out[0]["offset"], [0, 0])
            self.assertEqual(out[1]["offset"], [-2, 2])
            self.assertEqual([r["issue"] for r in out[2:]], ["clipped", "no_surface", "off_frame"])
            with self.assertRaises(ValueError):
                read_view(path, View(20, [10, 10], 20))


if __name__ == "__main__":
    unittest.main()
