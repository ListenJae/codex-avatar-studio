"""Tiny binary GLBs including interleaved attributes, quantized weights and sparse morphs."""
import json
from pathlib import Path
import struct
import tempfile
import unittest

from test_tools import run


def binary(doc, blob):
    data = json.dumps(doc).encode()
    data += b" "*(-len(data) % 4)
    blob = bytes(blob)+bytes(-len(blob) % 4)
    return (struct.pack("<4sIII4s", b"glTF", 2, 28+len(data)+len(blob), len(data), b"JSON")
            + data + struct.pack("<I4s", len(blob), b"BIN\0") + blob)


class Payload(unittest.TestCase):
    def setUp(self):
        self.blob = bytearray()
        for p in [(0,0,0), (1,0,0), (0,1,0)]:
            self.blob.extend(struct.pack("<3f8B", *p, 0,1,0,0, 111,144,0,0))
        self.blob.extend(struct.pack("<3Hxx", 0,1,2))
        self.blob.extend(struct.pack("<2Bxx6f", 0,2, .1,0,0, 0,.4,.3))
        self.d = {
            "asset": {"version": "2.0"},
            "scenes": [{"nodes": [0,1,2]}],
            "nodes": [{"mesh": 0, "skin": 0}, {"name": "A"}, {"name": "B"}],
            "skins": [{"joints": [1,2]}],
            "meshes": [{"extras": {"targetNames": ["test"]}, "primitives": [{
                "attributes": {"POSITION": 0, "JOINTS_0": 1, "WEIGHTS_0": 2},
                "indices": 3, "targets": [{"POSITION": 4}]}]}],
            "buffers": [{"byteLength": len(self.blob)}],
            "bufferViews": [
                {"buffer": 0, "byteLength": 60, "byteStride": 20},
                {"buffer": 0, "byteLength": 6, "byteOffset": 60},
                {"buffer": 0, "byteLength": 2, "byteOffset": 68},
                {"buffer": 0, "byteLength": 24, "byteOffset": 72}],
            "accessors": [
                {"bufferView": 0, "count": 3, "componentType": 5126, "type": "VEC3"},
                {"bufferView": 0, "byteOffset": 12, "count": 3, "componentType": 5121, "type": "VEC4"},
                {"bufferView": 0, "byteOffset": 16, "count": 3, "componentType": 5121,
                 "type": "VEC4", "normalized": True},
                {"bufferView": 1, "count": 3, "componentType": 5123, "type": "SCALAR"},
                {"count": 3, "componentType": 5126, "type": "VEC3", "sparse": {
                    "count": 2, "indices": {"bufferView": 2, "componentType": 5121},
                    "values": {"bufferView": 3}}}]}

    def check(self, code=0):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "actor.glb"
            path.write_bytes(binary(self.d, self.blob))
            r = run("check_glb.py", path, "--deep")
            self.assertEqual(r.returncode, code, r.stderr or r.stdout)
            return r.stderr if code == 2 else json.loads(r.stdout)

    def test_overlapping_indices_are_reported(self):
        block = struct.pack("<12H", 0, 1, 2, 1, 2, 0, 2, 1, 0, 1, 1, 2)
        self.d["bufferViews"][1].update(byteOffset=len(self.blob), byteLength=len(block))
        self.blob.extend(block)
        self.d["buffers"][0]["byteLength"] = len(self.blob)
        self.d["accessors"][3]["count"] = 12
        g = self.check()["geometry"]
        r, = g["indexOverlaps"]
        self.assertEqual((r["repeated"], r["reversed"], r["degenerate"]), (2, 1, 1))
        self.assertEqual([p["kind"] for p in r["examples"]], ["same", "reverse", "repeated_index"])
        self.assertEqual(r["examples"][1]["first"], 0)
        self.d["meshes"][0]["primitives"][0]["mode"] = 5
        self.assertFalse(self.check()["geometry"]["indexOverlaps"])

    def test_nonzero_motion(self):
        g = self.check()["geometry"]
        self.assertAlmostEqual(g["maxLocalPositionDelta"]["test"], .5)
        self.assertEqual(g["maximumInfluences"], 2)
        self.assertEqual(g["weightedJointCount"], 2)
        self.assertEqual(g["trianglesAcrossDraws"], 1)
        self.assertAlmostEqual(g["maximumWeightSumError"], 0)
        self.assertEqual(g["zeroPositionDeltas"], [])

    def test_inert_morph(self):
        self.blob[72:] = bytes(24)
        self.assertEqual(self.check()["geometry"]["zeroPositionDeltas"], ["test"])

    def test_bad_weight_and_joint(self):
        self.blob[13] = 7
        self.blob[16] = 119
        self.blob[60] = 3
        errors = self.check(1)["errors"]
        self.assertEqual(len(errors), 3)
        for token in ["joint index", "weight sum", "index outside vertex"]:
            self.assertTrue(any(token in e for e in errors))

    def test_bad_stride(self):
        self.d["bufferViews"][0]["byteStride"] = 28
        self.assertIn("stride", self.check(2))

    def test_invalid_sparse(self):
        self.blob[69] = 0
        self.assertIn("duplicate", self.check(2))
        self.blob[69] = 3
        self.assertIn("out-of-range", self.check(2))

    def test_nonfinite(self):
        self.blob[72:76] = struct.pack("<f", float("nan"))
        self.assertIn("nonfinite", self.check(2))

    def test_unsupported_data(self):
        self.d["bufferViews"][0]["extensions"] = {"EXT_meshopt_compression": {}}
        self.assertIn("compressed", self.check(2))
        self.d["buffers"][0]["uri"] = "not-an-embedded-buffer.bin"
        self.assertIn("embedded", self.check(2))
