# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Read a local GLB 2.0 inventory and optionally compare exact runtime names.

This is a narrow handoff check, not a glTF validator or a rendering test.
It never resolves URIs or reads texture files.
"""
import argparse
import json
from pathlib import Path
import struct
import sys


def read_glb(path, *, with_data=False):
    with path.open("rb") as stream:
        size = path.stat().st_size
        if size < 20:
            raise ValueError("Truncated GLB")
        magic, version, total = struct.unpack("<4sII", stream.read(12))
        if magic != b"glTF" or version != 2 or total != size:
            raise ValueError("Expected a GLB 2.0 header with the actual file length")
        doc, binary, payload = None, None, b""
        while stream.tell() < total:
            header = stream.read(8)
            if len(header) != 8:
                raise ValueError("Truncated chunk header")
            length, kind = struct.unpack("<I4s", header)
            if length % 4 or stream.tell() + length > total:
                raise ValueError("Invalid chunk length")
            if doc is None and kind != b"JSON":
                raise ValueError("First chunk must be JSON")
            if kind == b"JSON":
                if doc is not None or length > 64 * 1024 * 1024:
                    raise ValueError("Duplicate or oversized JSON chunk")
                doc = json.loads(stream.read(length).decode("utf-8"))
                if not isinstance(doc, dict) or doc.get("asset", {}).get("version") != "2.0":
                    raise ValueError("Missing glTF 2.0 asset")
            else:
                if kind == b"BIN\0":
                    if binary is not None:
                        raise ValueError("Duplicate BIN chunk")
                    binary = length
                    if with_data:
                        payload = stream.read(length)
                        continue
                stream.seek(length, 1)
    for i, buf in enumerate(doc.get("buffers", [])):
        if "uri" not in buf:
            if i or binary is None or not 0 <= binary - buf["byteLength"] <= 3:
                raise ValueError("BIN length does not match buffer")
    return (doc, payload) if with_data else doc


def lookup(items, index, label):
    if type(index) is not int or not 0 <= index < len(items):
        raise ValueError(f"Invalid {label} index {index!r}")
    return items[index]


def external_resources(doc):
    return [f"{section}[{i}]" for section in ("buffers", "images")
            for i, item in enumerate(doc.get(section, ()))
            if "uri" in item and not item["uri"].lower().startswith("data:")]


def inventory(doc):
    nodes, meshes = doc.get("nodes", []), doc.get("meshes", [])
    scene = lookup(doc.get("scenes", []), doc.get("scene", 0), "scene")
    todo = list(scene.get("nodes", []))
    seen, joints, morphs = set(), set(), set()
    draws = skinned = unnamed = 0
    errors = []
    while todo:
        i = todo.pop()
        node = lookup(nodes, i, "node")
        if i in seen:
            raise ValueError("A scene node was reached twice")
        seen.add(i)
        todo.extend(node.get("children", []))
        if "mesh" not in node:
            continue
        mesh = lookup(meshes, node["mesh"], "mesh")
        skin = None
        if "skin" in node:
            skin = lookup(doc.get("skins", []), node["skin"], "skin")
            for index in skin["joints"]:
                lookup(nodes, index, "joint")
                joints.add(index)
        names = mesh.get("extras", {}).get("targetNames", [])
        for primitive in mesh["primitives"]:
            attrs = primitive["attributes"]
            if "POSITION" not in attrs:
                errors.append(f"Mesh node {i} has no POSITION")
            draws += 1
            if skin and skin["joints"] and {"WEIGHTS_0", "JOINTS_0"} <= attrs.keys():
                skinned += 1
            count = len(primitive.get("targets", []))
            if names and len(names) != count:
                errors.append(f"Mesh node {i} has inconsistent targetNames")
            if count and not names:
                unnamed += count
            morphs.update(names[:count])
    if not draws:
        errors.append("No primitives in the default scene")
    if joints - seen:
        errors.append("Skin refers to joints outside the default scene")
    joint_names = sorted({nodes[i]["name"] for i in joints if nodes[i].get("name")})
    return dict(primitives=draws, skinnedPrimitives=skinned, jointCount=len(joints),
                joints=joint_names, morphs=sorted(morphs), unnamedTargets=unnamed,
                images=len(doc.get("images", [])), external=external_resources(doc),
                animations=len(doc.get("animations", [])), cameras=len(doc.get("cameras", [])),
                errors=errors)


def check(report, required):
    known = {"skinned", "embedded", "joints", "morphs"}
    if not isinstance(required, dict) or set(required) - known:
        raise ValueError("Unknown contract. Allowed fields: " + ", ".join(sorted(known)))
    for name in ("skinned", "embedded"):
        if not isinstance(required.get(name, False), bool):
            raise ValueError(f"{name} must be true or false")
    if required.get("skinned") and report["skinnedPrimitives"] != report["primitives"]:
        report["errors"].append("The contract requires skin weights on every primitive")
    if required.get("embedded") and report["external"]:
        report["errors"].append("External image or buffer URI")
    for name in ("joints", "morphs"):
        items = required.get(name, [])
        if not isinstance(items, list) or not all(isinstance(v, str) and v for v in items):
            raise ValueError(f"{name} must be a list of names")
        missing = sorted(set(items) - set(report[name]))
        if missing:
            report["errors"].append(f"Missing {name}: " + ", ".join(missing))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("model", type=Path)
    ap.add_argument("--contract", type=Path, help="JSON requirements for the intended loader")
    ap.add_argument("--deep", action="store_true", help="Decode embedded, uncompressed vertex and morph data")
    args = ap.parse_args()
    try:
        if args.deep:
            from glb_geometry import audit
            doc, blob = read_glb(args.model, with_data=True)
            report = inventory(doc)
            report["geometry"] = audit(doc, blob, report["errors"])
        else:
            report = inventory(read_glb(args.model))
        if args.contract:
            check(report, json.loads(args.contract.read_text(encoding="utf-8-sig")))
        print(json.dumps(report, indent=2))
        return int(bool(report["errors"]))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, struct.error, OverflowError) as exc:
        print("GLB check failed:", exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
