# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Payload audit for uncompressed studio GLBs. No Blender, network or URI resolution.

The inventory is checked first. Counts are per draw in the default scene, not
unique mesh storage. Gaps, overlap, appearance and playback require other tests.
"""
from math import isfinite, sqrt
import struct

COMPONENTS = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
CHANNELS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
DENOMINATOR = {5120: 127, 5121: 255, 5122: 32767, 5123: 65535}


def natural(n):
    if type(n) is not int or n < 0:
        raise ValueError(f"Expected a nonnegative integer, got {n!r}")
    return n


def fetch(seq, i):
    if natural(i) >= len(seq):
        raise ValueError(f"Index {i} outside a table of size {len(seq)}")
    return seq[i]


class Reader:
    def __init__(self, doc, payload):
        self.doc, self.data = doc, payload
        buffers = doc.get("buffers", [])
        if len(buffers) != 1 or "uri" in buffers[0] or not payload:
            raise ValueError("--deep needs a single embedded GLB BIN buffer")
        self.size = natural(buffers[0]["byteLength"])
        if self.size > len(payload):
            raise ValueError("Short BIN buffer")

    def info(self, index, expected=None, count=None):
        a = fetch(self.doc["accessors"], index)
        if (a["type"] not in CHANNELS or (expected and a["type"] != expected)
                or a["componentType"] not in COMPONENTS or not natural(a["count"])
                or (count is not None and a["count"] != count)):
            raise ValueError(f"Accessor {index}: unexpected type, format or count")
        if a.get("normalized") and a["componentType"] not in DENOMINATOR:
            raise ValueError(f"Accessor {index}: invalid normalization")
        return a

    def raw(self, part, count, kind, width, *, sparse=False):
        view = fetch(self.doc["bufferViews"], part["bufferView"])
        if view["buffer"] != 0 or set(view.get("extensions", {})) & {"EXT_meshopt_compression", "KHR_meshopt_compression"}:
            raise ValueError("Decode compressed geometry before --deep")
        fmt = struct.Struct("<"+COMPONENTS[kind]*width)
        base = natural(view.get("byteOffset", 0))
        end = base + natural(view["byteLength"])
        begin = base + natural(part.get("byteOffset", 0))
        stride = natural(view.get("byteStride", fmt.size))
        if (stride < fmt.size or (sparse and "byteStride" in view) or
                begin+(count-1)*stride+fmt.size > end or end > self.size):
            raise ValueError("Accessor exceeds buffer view or has an invalid stride")
        for pos in range(begin, begin+stride*count, stride):
            yield fmt.unpack_from(self.data, pos)

    def rows(self, index, expected=None, count=None):
        a = self.info(index, expected, count)
        kind, n, width = a["componentType"], a["count"], CHANNELS[a["type"]]
        raw = self.raw(a, n, kind, width) if "bufferView" in a else None
        zeros = (0,)*width
        if not raw and "sparse" not in a:
            raise ValueError(f"Accessor {index}: missing buffer view and sparse values")
        patches = iter(())
        if "sparse" in a:
            s = a["sparse"]
            num = natural(s["count"])
            it = s["indices"]["componentType"]
            if not 1 <= num <= n or it not in (5121, 5123, 5125):
                raise ValueError(f"Accessor {index}: invalid sparse indices or count")
            ix = self.raw(s["indices"], num, it, 1, sparse=True)
            values = self.raw(s["values"], num, kind, width, sparse=True)
            patches = zip((k for k, in ix), values)
        patch, replacement = next(patches, (None, None))
        scale = DENOMINATOR[kind] if a.get("normalized") else None
        for i in range(n):
            row = next(raw) if raw else zeros
            if i == patch:
                row = replacement
                patch, replacement = next(patches, (None, None))
                if patch is not None and patch <= i:
                    raise ValueError(f"Accessor {index}: unordered or duplicate sparse indices")
            if kind == 5126 and not all(map(isfinite, row)):
                raise ValueError(f"Accessor {index}: nonfinite values at {i}")
            if scale:
                row = tuple(max(-1., v/scale) for v in row)
            yield row
        if patch is not None:
            raise ValueError(f"Accessor {index}: out-of-range sparse index")


def check_weights(r, attrs, n, skin, label, errors):
    channels = {k.split("_", 1)[1] for k in attrs if k.startswith(("JOINTS_", "WEIGHTS_"))}
    if not skin:
        if channels:
            errors.append(f"{label}: weight attributes on a node with no skin")
        return 0., 0, set()
    if "0" not in channels:
        errors.append(f"{label}: skinned draw without joint/weight pairs")
        return 0., 0, set()
    stream = []
    for slot in sorted(channels):
        if not slot.isdecimal() or "JOINTS_"+slot not in attrs or "WEIGHTS_"+slot not in attrs:
            raise ValueError(f"{label}: unmatched JOINTS/WEIGHTS sets")
        j, w = attrs["JOINTS_"+slot], attrs["WEIGHTS_"+slot]
        ja, wa = r.info(j, "VEC4", n), r.info(w, "VEC4", n)
        if ja["componentType"] not in (5121, 5123) or ja.get("normalized"):
            raise ValueError(f"{label}: joint indices must be unsigned unnormalized integers")
        if wa["componentType"] != 5126 and (wa["componentType"] not in (5121, 5123) or not wa.get("normalized")):
            raise ValueError(f"{label}: invalid weight encoding")
        stream.append(zip(r.rows(j), r.rows(w)))
    worst, influences, used, bad = 0., 0, set(), set()
    for row in zip(*stream):
        total, active = 0., 0
        for js, ws in row:
            total += sum(ws)
            for j, w in zip(js, ws):
                if j >= len(skin["joints"]):
                    bad.add("joint index outside skin")
                elif w > 0:
                    used.add(skin["joints"][j])
                    active += 1
                if not 0 <= w <= 1:
                    bad.add("weight outside [0,1]")
        worst = max(worst, abs(total-1.))
        influences = max(influences, active)
    if worst > .001:
        bad.add(f"weight sum error {worst:.6g}")
    errors.extend(f"{label}: {e}" for e in sorted(bad))
    return worst, influences, used


def inspect_indices(rows, mode, limit=5):
    """Check index identity within one indexed draw. Do not weld by position."""
    seen, examples = {}, []
    worst, repeated, reversed_count, degenerate = -1, 0, 0, 0
    triple = []
    for i, (idx,) in enumerate(rows):
        worst = max(worst, idx)
        if mode != 4:
            continue
        triple.append(idx)
        if len(triple) < 3:
            continue
        a, b, c = triple
        triple = []
        example = None
        if a == b or a == c or b == c:
            degenerate += 1
            example = {"triangle": i//3, "kind": "repeated_index"}
        else:
            if b < a and b < c:
                a, b, c = b, c, a
            elif c < a and c < b:
                a, b, c = c, a, b
            key = (a, min(b, c), max(b, c))
            if key not in seen:
                seen[key] = (i//3, b < c)
            else:
                first, direction = seen[key]
                flipped = direction != (b < c)
                repeated += 1
                reversed_count += int(flipped)
                example = {"triangle": i//3, "first": first, "kind": "reverse" if flipped else "same"}
        if example and len(examples) < limit:
            examples.append(example)
    return worst, dict(repeated=repeated, reversed=reversed_count, degenerate=degenerate, examples=examples)


def audit(doc, payload, errors):
    r = Reader(doc, payload)
    nodes = doc["nodes"]
    todo = list(fetch(doc["scenes"], doc.get("scene", 0)).get("nodes", []))
    seen, used, checked, peak = set(), set(), set(), {}
    indexed = []
    vertices = triangles = uv_draws = influences = 0
    worst = 0.
    while todo:
        i = todo.pop()
        node = fetch(nodes, i)
        if i in seen:
            raise ValueError("A node was reached twice")
        seen.add(i)
        todo.extend(node.get("children", []))
        if "mesh" not in node:
            continue
        mesh = fetch(doc["meshes"], node["mesh"])
        names = mesh.get("extras", {}).get("targetNames", [])
        skin = fetch(doc["skins"], node["skin"]) if "skin" in node else None
        if skin and "inverseBindMatrices" in skin and node["skin"] not in checked:
            checked.add(node["skin"])
            for m in r.rows(skin["inverseBindMatrices"], "MAT4", len(skin["joints"])):
                if max(abs(a-b) for a,b in zip(m[3::4], (0., 0., 0., 1.))) > 1e-5:
                    raise ValueError(f"Skin on {i}: invalid affine inverse bind matrix")
        for index, p in enumerate(mesh["primitives"]):
            label = f"node {i}, draw {index}"
            if "KHR_draco_mesh_compression" in p.get("extensions", {}):
                raise ValueError("Decode Draco compression before --deep")
            attrs = p["attributes"]
            n = r.info(attrs["POSITION"], "VEC3")["count"]
            vertices += n
            uv_draws += int("TEXCOORD_0" in attrs)
            for semantic, a in attrs.items():
                if not semantic.startswith(("JOINTS_", "WEIGHTS_")):
                    expected = {"POSITION": "VEC3", "NORMAL": "VEC3", "TANGENT": "VEC4",
                                "TEXCOORD_0": "VEC2"}.get(semantic)
                    for _ in r.rows(a, expected, n):
                        pass
            elements = n
            mode = p.get("mode", 4)
            if "indices" in p:
                a = r.info(p["indices"], "SCALAR")
                if a["componentType"] not in (5121, 5123, 5125) or a.get("normalized"):
                    raise ValueError(f"{label}: invalid triangle indices")
                elements = a["count"]
                highest, overlap = inspect_indices(r.rows(p["indices"]), mode)
                if highest >= n:
                    errors.append(f"{label}: index outside vertex array")
                if overlap["repeated"] or overlap["degenerate"]:
                    indexed.append(dict(node=i, draw=index, mesh=node["mesh"], **overlap))
            if mode == 4:
                if elements % 3:
                    errors.append(f"{label}: incomplete triangle list")
                triangles += elements//3
            elif mode in (5, 6):
                triangles += max(0, elements-2)
            error, maximum, weighted = check_weights(r, attrs, n, skin, label, errors)
            worst, influences = max(error, worst), max(maximum, influences)
            used.update(weighted)
            for k, target in enumerate(p.get("targets", [])):
                for semantic, a in target.items():
                    if semantic != "POSITION":
                        for _ in r.rows(a, count=n):
                            pass
                        continue
                    key = names[k] if k < len(names) else f"mesh {node['mesh']} target {k}"
                    extent = max(x*x+y*y+z*z for x, y, z in r.rows(a, "VEC3", n))
                    peak[key] = max(peak.get(key, 0.), sqrt(extent))
    return dict(verticesAcrossDraws=vertices, trianglesAcrossDraws=triangles,
                indexOverlaps=indexed, drawsWithUV0=uv_draws, maximumInfluences=influences, weightedJointCount=len(used),
                maximumWeightSumError=worst, maxLocalPositionDelta=peak,
                zeroPositionDeltas=sorted(key for key, value in peak.items() if value == 0))
