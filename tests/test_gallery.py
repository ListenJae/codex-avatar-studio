"""Create small matched frames and exercise report generation without a browser."""
import base64
import json
from pathlib import Path
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]/"skills/avatar-studio/scripts"
sys.path.insert(0, str(SCRIPTS))
import review_gallery as gallery


class Gallery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.file = root/"plan.json"
        self.out = root/"demo.html"
        self.left = root/"one"
        self.right = root/"two"
        self.config = dict(title="Study", note="</script><b>unsafe</b>", sections=[
            dict(title="Faces", runs={"a": "one", "b": "two"}, angles=[45, 0])])
        self.camera = dict(center=[0, 0, 2], pitch=0, size=[1, 1], yaw=[0, 45], height=.5)
        self.file.write_text(json.dumps(self.config), encoding="utf-8")
        for folder in (self.left, self.right):
            folder.mkdir()
            self.write(folder, self.camera)

    def write(self, folder, camera):
        views = []
        png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/lVUAAAAASUVORK5CYII=")
        for yaw in camera["yaw"]:
            name = f"view {yaw}.png"
            views.append(dict(yaw=yaw, file=name))
            (folder/name).write_bytes(png)
        record = json.dumps(dict(camera=camera, views=views))
        (folder/"views.json").write_text(record, encoding="utf-8")

    def test_link_and_embed(self):
        self.assertEqual(gallery.build(self.file, self.out), (1, 4))
        page = self.out.read_text(encoding="utf-8")
        self.assertIn("one/view%2045.png", page)
        self.assertNotIn("<b>unsafe", page)
        self.assertNotIn("/*PLAN*/", page)
        self.assertNotIn("/*ASSETS*/", page)
        with self.assertRaises(FileExistsError):
            gallery.build(self.file, self.out)
        dest = self.out.with_name("inline.html")
        gallery.build(self.file, dest, embed=True)
        self.assertEqual(dest.read_text(encoding="utf-8").count("data:image/png;base64,"), 4)

    def test_reject_different_cameras(self):
        for patch in [dict(yaw=[0]), dict(center=[0, 1, 2]), dict(height=.48),
                      dict(size=[1, 2]), dict(yaw=[0, 0]), dict(pitch=20)]:
            with self.subTest(**patch):
                self.write(self.right, {**self.camera, **patch})
                with self.assertRaises(ValueError):
                    gallery.build(self.file, self.out)
                self.assertFalse(self.out.exists())

    def test_local_frames(self):
        manifest = self.right/"views.json"
        record = json.loads(manifest.read_text(encoding="utf-8"))
        record["views"][0]["file"] = "../one/view 0.png"
        manifest.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaises(ValueError):
            gallery.build(self.file, self.out, embed=True)
