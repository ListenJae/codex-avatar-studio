# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Write an offline comparison of two local render_views.py runs."""
import argparse
import json
import math
import os
from pathlib import Path
from urllib.parse import quote


def local_image(path, output):
    if path.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp") or not path.is_file():
        raise ValueError(f"Expected a local PNG, JPEG or WebP image: {path}")
    relative = os.path.relpath(path.resolve(), output.parent.resolve())
    return quote(Path(relative).as_posix(), safe="/.")


def manifest(path, output):
    data = json.loads((path / "views.json").read_text(encoding="utf-8-sig"))
    camera = data["camera"]
    if not data["views"] or [v["yaw"] for v in data["views"]] != camera["yaw"]:
        raise ValueError(f"Inconsistent view angles in {path}")
    if len(camera["size"]) != 2 or not all(type(n) is int and n > 0 for n in camera["size"]):
        raise ValueError("Invalid camera size")
    images = []
    for view in data["views"]:
        file = (path / view["file"]).resolve()
        if file.parent != path.resolve():
            raise ValueError("Review renders must be inside their own folder")
        images.append(local_image(file, output))
    warnings = data.get("warnings", [])
    if not isinstance(warnings, list) or not all(isinstance(w, str) for w in warnings):
        raise ValueError("Expected a list of warning messages")
    return camera, images, [v.get("label") for v in data["views"]], warnings


def references(config, camera, output):
    if not config:
        return {}
    raw = json.loads(config.read_text(encoding="utf-8-sig"))
    refs = {}
    for angle, row in raw.items():
        yaw = float(angle)
        if yaw not in camera["yaw"] or yaw in refs:
            raise ValueError(f"Unexpected or duplicate reference angle {angle}")
        # Two vertical landmarks determine *one* scale for both axes.
        # Preserve their horizontal offset instead of warping individual features.
        sx, sy, sy2 = row["source"]
        tx, ty, ty2 = row["render"]
        if (not all(math.isfinite(v) for v in (sx, sy, sy2, tx, ty, ty2))
                or sy2 <= sy or ty2 <= ty):
            raise ValueError("Expected [center_x, top_y, bottom_y] in pixels, top to bottom")
        scale = (ty2 - ty) / (sy2 - sy)
        refs[yaw] = dict(src=local_image(config.parent / row["image"], output),
                         scale=scale, dx=tx - sx * scale, dy=ty - sy * scale)
    return refs


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("before", type=Path)
    ap.add_argument("after", type=Path)
    ap.add_argument("--labels", nargs=2, metavar=("BEFORE", "AFTER"), default=["수정 전 · Before", "수정 후 · After"])
    ap.add_argument("--refs", type=Path, help="Optional per-angle JSON registration")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    try:
        if args.out.suffix.lower() != ".html":
            raise ValueError("Choose a new .html file")
        camera, before, labels, warnings = manifest(args.before, args.out)
        after_camera, after, other_labels, other_warnings = manifest(args.after, args.out)
        if camera != after_camera or labels != other_labels:
            if "local_frame" in camera or "local_frame" in after_camera:
                raise ValueError("Different hand views. Match --side, --size, --span and --offset in hand_review.py")
            raise ValueError("Different cameras. Render the second run with --match first/views.json")
        refs = references(args.refs, camera, args.out)
        shots = [dict(yaw=yaw, label=label, a=a, b=b, ref=refs.get(yaw))
                 for yaw, label, a, b in zip(camera["yaw"], labels, before, after)]
        page = (Path(__file__).resolve().parent.parent / "assets/review.html").read_text(encoding="utf-8")
        data = dict(size=camera["size"], shots=shots, labels=args.labels,
                    warnings=([f"{args.labels[0]} · {w}" for w in warnings] +
                              [f"{args.labels[1]} · {w}" for w in other_warnings]), before=args.before.resolve().name,
                    after=args.after.resolve().name)
        payload = json.dumps(data, allow_nan=False).replace("<", r"\u003c")
        args.out.parent.mkdir(exist_ok=True, parents=True)
        with args.out.open("x", encoding="utf-8") as out:
            out.write(page.replace("/*REVIEW_DATA*/null", payload))
        print(f"Local comparison: {args.out} ({len(shots)} views, {len(refs)} references)")
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    main()
