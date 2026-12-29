import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"skills/avatar-studio/scripts"))
import freeze


class Files(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = p = Path(tmp.name)
        (p/"edit").mkdir()
        self.a = p/"edit/model.glb"
        self.b = p/"edit/preview.png"
        self.a.write_bytes(b"model")
        self.b.write_bytes(b"png")
        self.out = p/"files.json"

    def test_selection(self):
        self.assertEqual(freeze.create(self.root, ["edit", "edit/model.glb"], self.out), 2)
        with self.assertRaises(FileExistsError):
            freeze.create(self.root, ["edit"], self.out)
        (self.root/"elsewhere").write_bytes(b"ok")
        self.assertEqual(freeze.verify(self.root, self.out), 2)
        self.a.write_bytes(b"MODEL")
        self.b.unlink()
        (self.root/"edit/added").write_bytes(b"")
        with self.assertRaisesRegex(ValueError, r"added.*model.glb.*preview.png"):
            freeze.verify(self.root, self.out)

    def test_boundary(self):
        for item in (".", "../edit", "/tmp", "C:/project", "C:a", "edit\\model.glb", "edit/.."):
            with self.subTest(item=item), self.assertRaises(ValueError):
                freeze.create(self.root, [item], self.out)
        with self.assertRaises(ValueError):
            freeze.create(self.root, ["edit"], self.root/"edit/file.json")
        freeze.create(self.root, ["edit/model.glb"], self.out)
        doc = json.loads(self.out.read_text(encoding="utf8"))
        self.assertEqual(set(doc["sha256"]), {"edit/model.glb"})
        doc["selected"] = ["../elsewhere"]
        self.out.write_text(json.dumps(doc), encoding="utf8")
        with self.assertRaises(ValueError):
            freeze.verify(self.root, self.out)

    def test_link(self):
        try:
            (self.root/"edit/repeated").symlink_to(self.a)
        except OSError:
            # Windows developer mode may be off. Exercise the detector
            # even when the OS denies creating a link in the fixture.
            original = Path.is_symlink
            with patch.object(Path, "is_symlink", lambda p: p == self.a or original(p)):
                with self.assertRaisesRegex(ValueError, "link"):
                    freeze.create(self.root, ["edit"], self.out)
            return
        with self.assertRaises(ValueError):
            freeze.create(self.root, ["edit"], self.out)
