"""Check the downloadable kit using the Python standard library, without a browser."""
from pathlib import Path
import re
import unittest
from xml.etree import ElementTree
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/avatar-studio"
TEMPLATES = ROOT / "templates"
KIT = "Avatar-Studio-Sheets-V2"
INDEX = "01_face 02_head 03_hair 04_base 05_outfit 06_layers 07_face_parts 08_props 09_hands 10_motion".split()


class SheetKit(unittest.TestCase):
    def test_only_public_templates(self):
        notices = ["LICENSES/MIT.txt", "LICENSES/Avatar-Studio-Template-1.0.txt"]
        expected = {"sheets.html", "START.md", KIT + ".pdf", *notices,
                    "example/08_props-example.svg", "example/08_props-example.png"}
        for ext in ("png", "psd", "svg"):
            expected.update(f"{ext.upper()}/{key}.{ext}" for key in INDEX)
        with ZipFile(TEMPLATES / (KIT + ".zip")) as bundle:
            self.assertCountEqual((f.filename for f in bundle.infolist() if not f.is_dir()),
                                  (f"{KIT}/{name}" for name in expected))
            for name, local in [("sheets.html", SKILL / "assets/sheets.html"),
                                *((name, SKILL / name) for name in notices),
                                ("START.md", TEMPLATES / "README.md"),
                                (KIT + ".pdf", TEMPLATES / (KIT + ".pdf")),
                                ("example/08_props-example.png", TEMPLATES / "preview-v2.png")]:
                self.assertEqual(bundle.read(f"{KIT}/{name}"), local.read_bytes(), name)

    def test_licenses_travel_with_the_skill_and_editor(self):
        licenses = SKILL / "LICENSES"
        self.assertEqual((ROOT / "LICENSE").read_bytes(),
                         (licenses / "GPL-3.0-or-later.txt").read_bytes())
        editor = (SKILL / "assets/sheets.html").read_text(encoding="utf-8")
        self.assertIn((licenses / "MIT.txt").read_text(encoding="utf-8").strip(), editor)
        self.assertIn("Avatar Studio Template License 1.0", editor)

    def test_v1_remains_available_under_its_original_terms(self):
        v1 = "Avatar-Studio-Sheets"
        with ZipFile(TEMPLATES / (v1 + ".zip")) as old:
            self.assertEqual(old.read(f"{v1}/LICENSES/CC-BY-4.0.txt"),
                             (SKILL / "LICENSES/CC-BY-4.0.txt").read_bytes())
            self.assertIn(b"avatar-studio/sheets/1", old.read(f"{v1}/sheets.html"))
            self.assertEqual(old.read(f"{v1}/{v1}.pdf"), (TEMPLATES / (v1 + ".pdf")).read_bytes())
            self.assertEqual(old.read(f"{v1}/example/08_props-example.png"),
                             (TEMPLATES / "preview.png").read_bytes())

    def test_blank_bilingual_vectors(self):
        with ZipFile(TEMPLATES / (KIT + ".zip")) as bundle:
            for key in INDEX:
                with self.subTest(sheet=key):
                    doc = ElementTree.fromstring(bundle.read(f"{KIT}/SVG/{key}.svg"))
                    self.assertIsNone(doc.find(".//{*}image"))
                    self.assertIsNone(doc.find(".//{*}script"))
                    labels = " ".join(doc.itertext())
                    self.assertIn(key + ".png", labels)
                    self.assertIn("V2  © 2026 ListenJae", labels)
                    self.assertIn("Avatar Studio Template License 1.0", labels)
                    self.assertIn("양식 자체 재판매 금지", labels)
                    self.assertIn("No template resale", labels)
                    self.assertRegex(labels, "[가-힣]")
                    self.assertIn("Character", labels)
                    self.assertIn("Version", labels)

    def test_sheet_index_and_downloads(self):
        for guide in (TEMPLATES / "README.md", SKILL / "references/sheets.md",
                      SKILL / "references/sheets.en.md"):
            text = guide.read_text(encoding="utf-8")
            self.assertEqual(re.findall(r"\b\d{2}_[a-z_]+(?=\.png|\x60)", text), INDEX, guide)
        for guide in (ROOT / "README.md", TEMPLATES / "README.md", SKILL / "SKILL.md"):
            text = guide.read_text(encoding="utf-8")
            for ext in ("pdf", "zip"):
                self.assertIn(f"/templates/{KIT}.{ext})", text, guide)

    def test_linked_guides(self):
        refs = SKILL / "references"
        for doc in refs.glob("*.md"):
            if not doc.name.endswith(".en.md"):
                en = doc.with_suffix(".en.md")
                self.assertIn(f"({en.name})", doc.read_text(encoding="utf-8"))
                self.assertIn(f"({doc.name})", en.read_text(encoding="utf-8"))
        for doc in [ROOT / "README.md", SKILL / "SKILL.md", *refs.glob("*.md")]:
            for link in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", doc.read_text(encoding="utf-8")):
                if not link.startswith("https://"):
                    self.assertTrue((doc.parent / link).exists(), f"{doc.name} -> {link}")


if __name__ == "__main__":
    unittest.main()
