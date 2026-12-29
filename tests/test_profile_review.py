"""Calibrated sheet overlays stay in image coordinates across render sizes."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]/"skills/avatar-studio"
sys.path.insert(0, str(ROOT/"scripts"))
import profile_review


@unittest.skipUnless(importlib.util.find_spec("PIL"), "Profile reports need Pillow")
class Profiles(unittest.TestCase):
    def setUp(self):
        from PIL import Image
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.plan = self.dir/"plan.json"
        self.out = self.dir/"result.html"
        self.cfg = dict(title="</script><script>failure", runs={"version A": "wide"},
                        marks="points.json", sheets={"front": {"image": "page.jpg"}})
        Image.new("RGB", (32, 20)).save(self.dir/"page.jpg")
        self.marks = dict(views={"front": dict(yaw=0, origin=[17, 16], scale=10)},
                          profiles={"front": [dict(y=10, name="neck", extent=[10, 20]),
                                              dict(y=2, name="hair", extent=[13, 20])]})
        folder = self.dir/"wide"
        folder.mkdir()
        image = Image.new("RGBA", (10, 8))
        for x in (2, 3, 4, 5, 6):
            image.putpixel((x, 4), (150, 20, 80, 255))
        image.save(folder/"mark.png")
        cam = dict(size=[10, 8], pitch=0, center=[0, 0, .7], height=1.6)
        frames = dict(camera=cam, views=[dict(yaw=0, file="mark.png")])
        (folder/"views.json").write_text(json.dumps(frames), encoding="utf-8")
        self.save()

    def save(self):
        self.plan.write_text(json.dumps(self.cfg), encoding="utf-8")
        (self.dir/"points.json").write_text(json.dumps(self.marks), encoding="utf-8")

    def test_alignment(self):
        data = profile_review.report(self.plan)
        run = data["views"][0]["runs"][0]
        self.assertEqual(run["rect"], [7, 1, 20, 16])
        self.assertEqual(run["rows"][0]["offset"], [2, 0])
        self.assertEqual(run["rows"][1]["issue"], "no_surface")
        self.assertEqual((run["valid"], run["median"]), (1, 1))
        profile_review.build(self.plan, self.out)
        html = self.out.read_text(encoding="utf-8")
        self.assertNotIn(self.cfg["title"], html)
        self.assertIn("data:image/jpeg;base64,", html)
        self.assertNotIn("/*DATA*/", html)
        with self.assertRaises(FileExistsError):
            profile_review.build(self.plan, self.out)

    def test_unmeasured(self):
        self.marks["profiles"]["front"][0].update(y=6)
        self.save()
        self.assertIsNone(profile_review.report(self.plan)["views"][0]["runs"][0]["median"])

    def test_reject_clipped_art(self):
        for box in ([0, 1, 32, 25], [11, 0, 29, 18], [0, 8, 30, 16]):
            self.cfg["sheets"]["front"]["crop"] = box
            self.save()
            with self.assertRaises(ValueError):
                profile_review.report(self.plan)
