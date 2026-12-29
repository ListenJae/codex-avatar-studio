"""Unpaired input, frame and crop regressions. No DCC or image package needed."""
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"skills/avatar-studio/scripts"))
from motion_take import read, schedule
from motion_pair import pair


def key(frame, turn, blink):
    return dict(frame=frame, values={"turn": turn, "blink": blink})


class Motion(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.a = self.root/"a.json"
        self.b = self.root/"b.json"
        self.plan = dict(fps=24, keys=[key(1, [0, 0, 0], 0.), key(5, [-5, 0, 20], 1.)])
        self.rows = []
        for f, values in schedule(self.plan):
            name = f"frame{f}.png"
            # Header only for the metadata checker. The Blender suite creates real PNGs.
            (self.root/name).write_bytes(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR"+struct.pack(">II", 80, 100))
            self.rows.append(dict(frame=f, file=name, values=values))
        cam = dict(size=[80, 100], height=1., center=[0., 0., .8], pitch=0, yaw=[35.])
        self.data = dict(fps=24, rows=self.rows, camera=cam)
        self.a.write_text(json.dumps(self.data))

    def test_easing(self):
        self.assertEqual(self.rows[1]["values"], {"turn": [-1.25, 0., 5.], "blink": .25})
        entries = list(schedule(dict(self.plan, curve="smooth")))
        self.assertEqual(entries[1][1]["blink"], .15625)
        self.assertEqual(entries[-1], (5, self.plan["keys"][-1]["values"]))

    def test_inconsistent_keys(self):
        for end in [key(1, [0, 0, 0], 0), key(4, [0, 0], 1), key(3, [0]*3, float("nan")),
                    key(3, 4., 1.), dict(frame=4, values=dict(blink=1.))]:
            with self.assertRaises(ValueError):
                list(schedule(dict(fps=24, keys=[self.plan["keys"][0], end])))
        self.b.write_text('{"x": 1, "x": 2}')
        with self.assertRaises(ValueError):
            read(self.b)

    def review(self, **changes):
        self.b.write_text(json.dumps(dict(self.data, **changes)))
        return pair(self.a, self.b)

    def test_mismatch(self):
        self.assertEqual(len(self.review()[2]), 5)
        with self.assertRaisesRegex(ValueError, "fps"):
            self.review(fps=25)
        with self.assertRaisesRegex(ValueError, "camera"):
            self.review(camera=dict(self.data["camera"], yaw=[36.]))
        with self.assertRaisesRegex(ValueError, "control track"):
            self.rows[1]["values"]["blink"] = .95
            self.review()

    def test_metadata(self):
        with self.assertRaises(ValueError):
            self.review(camera=dict(self.data["camera"], height=-1.))
        with self.assertRaises(ValueError):
            self.review(rows=[dict(self.rows[0], max_error_value=.2)] + self.rows[1:])

    def test_skipped(self):
        with self.assertRaises(ValueError):
            self.review(rows=self.rows[0:1]+self.rows[2:])
        for replacement in ["", "../frame1.png", "frame2.png"]:
            with self.assertRaises(ValueError):
                self.review(rows=[dict(self.rows[0], file=replacement)] + self.rows[1:])
        with self.assertRaises(ValueError):
            self.review(no_motion=["Rig:Head"])
        (self.root/"frame3.png").write_bytes(b"empty")
        with self.assertRaises(ValueError):
            self.review()


if __name__ == "__main__":
    unittest.main()
