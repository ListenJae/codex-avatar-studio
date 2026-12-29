import sys
from pathlib import Path
import tempfile
import unittest

try:
    from PIL import Image
except ImportError:
    Image = None

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"skills/avatar-studio/scripts"))
from render_delta import inspect, islands


class Labels(unittest.TestCase):
    def test_edges_and_limit(self):
        # Last pixel in row zero and first pixel in row one must not join.
        mask = bytearray((0,0,0,1, 1,0,0,0, 1,1,0,0))
        r = islands(mask, (4,3), 1, 1, (5,4))
        self.assertEqual(r["regions"], 2)
        self.assertEqual(r["pixels"], 4)
        self.assertEqual(r["largest"], [dict(box=[5,5,7,7],pixels=3)])

    @unittest.skipIf(Image is None, "Install Pillow for PNG tests")
    def test_drop(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b = Path(tmp)/"one.png",Path(tmp)/"two.png"
            im = Image.new("RGBA",(64,48))
            im.paste((100,100,100,255),(4,4,60,44))
            im.save(a)
            im.paste((70,70,70,255),(7,9,11,12))
            im.paste((10,10,10,255),(4,24,6,34))
            im.paste((12,12,12,0),(12,22,19,25))
            im.save(b)
            r = inspect(a,b,box=[4,8,25,37])
            self.assertEqual(r["dark"]["largest"],[dict(pixels=12,box=[7,9,11,12])])
            self.assertEqual(r["missing"]["pixels"],21)
            self.assertEqual(inspect(a,b,drop=35)["dark"]["pixels"],0)
            self.assertEqual(inspect(a,a)["dark"]["regions"],0)
            for box in ([0,0,2,2], [20,30,3,5], [0,0,70,48]):
                with self.assertRaises(ValueError):
                    inspect(a,b,box=box)
            im.crop((0,0,16,8)).save(b)
            with self.assertRaises(ValueError):
                inspect(a,b)
