# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Package image-space profile measurements with their original art and renders.

The offline HTML contains the full input pictures, including outside crop boxes.
"""
from argparse import ArgumentParser
from base64 import b64encode
import json
from pathlib import Path
from statistics import median

from sheet_fit import View, read_frame, edges, fields, vector


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Expected nonempty text")
    return value


def report(plan):
    from PIL import Image
    cfg = read(plan)
    fields(cfg, {"title", "marks", "runs", "sheets", "labels"})
    base = plan.resolve().parent
    marks = read(base/cfg["marks"])
    assets, views = {}, []

    def include(path):
        path = path.resolve(strict=True)
        if path not in assets:
            with Image.open(path) as im:
                if im.format not in ("PNG", "JPEG") or im.width < 1 or im.height < 1:
                    raise ValueError("Expected a still PNG or JPEG")
                if getattr(im, "is_animated", False) or im.getexif().get(274, 1) != 1:
                    raise ValueError("Use a static image at its original pixel orientation")
                im.load()
                mime = "jpeg" if im.format == "JPEG" else "png"
                src = "data:image/"+mime+";base64,"+b64encode(path.read_bytes()).decode("ascii")
                assets[path] = (len(assets), im.width, im.height, src)
        return assets[path][:3]

    if not cfg["sheets"] or not cfg["runs"]:
        raise ValueError("Need at least one sheet and one render set")
    for key, item in cfg["sheets"].items():
        fields(item, {"image", "label", "crop"})
        index, width, height = include(base/item["image"])
        crop = vector(item.get("crop", [0, 0, width, height]), 4)
        l, t, r, b = crop
        if not (0 <= l < r <= width and 0 <= t < b <= height):
            raise ValueError("Crop must lie within the sheet")
        view = View(**marks["views"][key])
        rows = marks["profiles"][key]
        runs = []
        for name, folder in cfg["runs"].items():
            path, camera, alpha = read_frame(base/folder, view)
            frame, w, h = include(path)
            scale = view.scale/camera.scale
            x, y = (o-c*scale for o, c in zip(view.origin, camera.origin))
            data = edges(view, camera, alpha, rows)
            values = []
            for row in data:
                if not (l <= row["source"][0] <= row["source"][1] < r and t <= row["y"] < b):
                    raise ValueError(f"Mark outside sheet crop: {row['name']}")
                row["name"] = text(cfg.get("labels", {}).get(row["name"], row["name"]))
                if "issue" not in row:
                    values.extend(abs(n) for n in row["offset"])
            runs.append(dict(name=text(name), index=frame, rect=[x, y, w*scale, h*scale], rows=data,
                             median=median(values) if values else None, valid=len(values)//2))
        views.append(dict(name=text(item.get("label", key)), crop=crop, index=index,
                          size=[width, height], runs=runs))
    return dict(title=text(cfg["title"]), views=views, assets=[v[3] for v in assets.values()])


def build(plan, output):
    data = report(plan)
    body = json.dumps(data, ensure_ascii=True, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")
    page = (Path(__file__).resolve().parents[1]/"assets/profile.html").read_text(encoding="utf-8")
    with output.open("x", encoding="utf-8", newline="\n") as fp:
        fp.write(page.replace("/*DATA*/", body))
    print(len(data["views"]), "views,", len(data["assets"]), "embedded images, including full sheets")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    build(args.plan, args.out)
