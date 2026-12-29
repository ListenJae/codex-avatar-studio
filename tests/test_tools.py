"""Offline regression tests. Fixtures are made in temporary directories."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/avatar-studio/scripts"


def run(script, *args):
    return subprocess.run([sys.executable, "-B", str(SCRIPTS / script), *map(str, args)],
                          encoding="utf-8", capture_output=True)


def write_fixture(path, doc):
    # Only the fields read by the handoff check are populated.
    raw = json.dumps(doc).encode()
    raw += b" " * (-len(raw) % 4)
    path.write_bytes(struct.pack("<4sIII4s", b"glTF", 2, len(raw) + 20, len(raw), b"JSON") + raw)


class GLBTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.model = Path(tmp.name) / "sample.glb"
        self.doc = {
            "asset": {"version": "2.0"},
            "scenes": [{"nodes": [0, 1]}],
            "nodes": [{"mesh": 0, "skin": 0}, {"name": "head"}, {"name": "unused"}],
            "skins": [{"joints": [1]}, {"joints": [2]}],
            "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "JOINTS_0": 1, "WEIGHTS_0": 2},
                                        "targets": [{"POSITION": 3}]}],
                        "extras": {"targetNames": ["wink"]}}],
        }
        self.req = self.model.with_suffix(".json")

    def verify(self, contract, code):
        write_fixture(self.model, self.doc)
        self.req.write_text(json.dumps(contract), encoding="utf-8")
        result = run("check_glb.py", self.model, "--contract", self.req)
        self.assertEqual(result.returncode, code, result.stderr or result.stdout)
        return json.loads(result.stdout) if code < 2 else result.stderr

    def test_only_default_scene(self):
        info = self.verify(dict(skinned=True, joints=["head"], morphs=["wink"]), 0)
        self.assertEqual(info["joints"], ["head"])
        self.assertEqual(info["morphs"], ["wink"])
        self.assertEqual(info["skinnedPrimitives"], 1)

    def test_joint_and_expression_names(self):
        info = self.verify(dict(joints=["unused"], morphs=["blinkLeft"]), 1)
        self.assertEqual(len(info["errors"]), 2)

    def test_external_images_and_weights(self):
        del self.doc["meshes"][0]["primitives"][0]["attributes"]["WEIGHTS_0"]
        self.doc["images"] = [{"uri": "missing-texture.png"}, {"uri": "data:image/png;base64,AA=="}]
        info = self.verify(dict(embedded=True, skinned=True), 1)
        self.assertEqual(info["external"], ["images[0]"])
        self.assertEqual(info["skinnedPrimitives"], 0)
        self.assertEqual(len(info["errors"]), 2)

    def test_reject_unknown_contract(self):
        self.assertIn("Unknown contract", self.verify({"joint": ["head"]}, 2))

    def test_corrupt_length(self):
        write_fixture(self.model, self.doc)
        self.model.write_bytes(self.model.read_bytes()[:-2])
        result = run("check_glb.py", self.model)
        self.assertEqual(result.returncode, 2)

    def test_bad_joint(self):
        self.doc["skins"][0]["joints"] = [-1]
        self.assertIn("Invalid joint", self.verify({}, 2))


class ReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.a = self.root / "A"
        self.b = self.root / "B"
        self.out = self.root / "check.html"
        self.meta = dict(camera=dict(size=[800, 900], center=[0, 0, 1], height=2, pitch=0, yaw=[0]),
                         views=[dict(yaw=0, file="front #1.png")])
        for folder in (self.a, self.b):
            folder.mkdir()
            (folder / "front #1.png").touch()
            (folder / "views.json").write_text(json.dumps(self.meta), encoding="utf-8")

    def page(self, *args):
        return run("compare_views.py", self.a, self.b, "--out", self.out, *args)

    def test_same_camera_and_no_overwrite(self):
        first = self.page()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn("A/front%20%231.png", self.out.read_text(encoding="utf-8"))
        old = self.out.read_bytes()
        self.assertNotEqual(self.page().returncode, 0)
        self.assertEqual(old, self.out.read_bytes())

    def test_camera_changed(self):
        self.meta["camera"]["center"][0] = .02
        (self.b / "views.json").write_text(json.dumps(self.meta), encoding="utf-8")
        self.assertIn("Different cameras", self.page().stderr)
        self.assertFalse(self.out.exists())

    def test_alignment(self):
        refs = self.root / "registration.json"
        (self.root / "sheet.jpg").touch()
        mapping = {"0": dict(image="sheet.jpg", source=[60, 50, 150], render=[100, 200, 400])}
        refs.write_text(json.dumps(mapping), encoding="utf-8")
        result = self.page("--refs", refs)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = self.out.read_text(encoding="utf-8").split("const data=", 1)[1]
        payload, _ = json.JSONDecoder().raw_decode(data)
        ref = payload["shots"][0]["ref"]
        self.assertEqual((ref["scale"], ref["dx"], ref["dy"]), (2, -20, 100))

    def test_hand_labels_and_warning_are_data(self):
        self.meta["camera"]["local_frame"] = "palm-v1-L"
        self.meta["views"][0]["label"] = "palm"
        (self.a / "views.json").write_text(json.dumps(self.meta), encoding="utf-8")
        self.meta["warnings"] = ["thumb edge touches frame"]
        (self.b / "views.json").write_text(json.dumps(self.meta), encoding="utf-8")
        name = "</script><script>bad()</script>"
        proc = self.page("--labels", "Base", name)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        raw = self.out.read_text(encoding="utf-8")
        self.assertNotIn(name, raw)
        payload, _ = json.JSONDecoder().raw_decode(raw.split("const data=", 1)[1])
        self.assertEqual(payload["labels"], ["Base", name])
        self.assertEqual(payload["shots"][0]["label"], "palm")
        self.assertIn("thumb edge", payload["warnings"][0])

    def test_hand_local_frame_mismatch(self):
        for folder, side in ((self.a, "L"), (self.b, "R")):
            self.meta["camera"]["local_frame"] = "palm-v1-" + side
            (folder / "views.json").write_text(json.dumps(self.meta), encoding="utf-8")
        self.assertIn("Different hand views", self.page().stderr)
        self.assertFalse(self.out.exists())

    def test_traversal(self):
        self.meta["views"][0]["file"] = "../A/front #1.png"
        (self.b / "views.json").write_text(json.dumps(self.meta), encoding="utf-8")
        self.assertNotEqual(self.page().returncode, 0)
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
