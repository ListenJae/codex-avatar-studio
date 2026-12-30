# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Compare several sets of calibrated PNG turnarounds in one offline report."""
from argparse import ArgumentParser
from base64 import b64encode
import json
import math
from pathlib import Path
import struct

from compare_views import local_image


def label(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Expected nonempty text")
    return value


def finite(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError("Expected a finite number")
    return v


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def run(folder):
    """Read camera and local frames. Resolve files relative to their own manifest."""
    record = read(folder/"views.json")
    cam = record["camera"]
    angles = list(map(finite, cam["yaw"]))
    if not angles or len(set(angles)) != len(angles) or angles != [v["yaw"] for v in record["views"]]:
        raise ValueError(f"Bad angles in {folder}")
    center = list(map(finite, cam["center"]))
    if len(center) != 3 or finite(cam["height"]) <= 0:
        raise ValueError("Need an orthographic centre and vertical span")
    w, h = cam["size"]
    if any(type(n) is not int or n <= 0 for n in (w, h)):
        raise ValueError("Bad camera dimensions")
    files = {}
    for view in record["views"]:
        file = (folder / view["file"]).resolve(strict=True)
        if file.parent != folder.resolve() or file.suffix.lower() != ".png":
            raise ValueError(f"Keep PNGs in their render folder: {file}")
        with file.open("rb") as f:
            header = f.read(24)
        if len(header) < 24 or header[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR":
            raise ValueError(f"Invalid PNG header in {file}")
        x, y = struct.unpack(">II", header[16:])
        if min(x, y) < 1 or x*h != y*w:
            raise ValueError(f"Image and camera aspect ratios differ: {file}")
        files[view["yaw"]] = file
    return [*center, cam["height"], finite(cam["pitch"]), w/h], files


def build(plan, output, *, embed=False):
    spec = read(plan)
    sections, assets, paths = [], [], {}
    for row in spec["sections"]:
        title = label(row["title"])
        if len(row["runs"]) < 2:
            raise ValueError(f"Need at least two renders for {title}")
        datasets = [(label(k), *run(plan.parent/v)) for k, v in row["runs"].items()]
        camera = datasets[0][1]
        if any(not all(math.isclose(a, b, rel_tol=1.e-7, abs_tol=1.e-8)
                       for a, b in zip(camera, other)) for _, other, _ in datasets):
            raise ValueError(f"Different camera, pitch or aspect ratio in {title}")
        if "angles" in row:
            angles = list(map(finite, row["angles"]))
        else:
            angles = list(datasets[0][2])
        if not angles or len(set(angles)) != len(angles):
            raise ValueError(f"Expected unique angles in {title}")
        runs = []
        for name, _, files in datasets:
            frames = []
            for angle in angles:
                if angle not in files:
                    raise ValueError(f"Missing {angle} in {name}")
                p = files[angle]
                if p not in paths:
                    paths[p] = len(assets)
                    src = ("data:image/png;base64," + b64encode(p.read_bytes()).decode("ascii")
                           if embed else local_image(p, output))
                    assets.append(src)
                frames.append(paths[p])
            runs.append(dict(name=name, frames=frames))
        sections.append(dict(title=title, note=str(row.get("note", "")), camera=camera,
                             angles=angles, runs=runs))
    if not sections:
        raise ValueError("Empty gallery")
    data = dict(title=label(spec["title"]), note=str(spec.get("note", "")), sections=sections)
    template = Path(__file__).resolve().parent.parent / "assets" / "gallery.html"
    html = template.read_text(encoding="utf-8")

    def script(value):
        return json.dumps(value, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")

    # Replace the asset placeholder before inserting labels, so that arbitrary
    # label text cannot cause a second substitution.
    html = html.replace("/*ASSETS*/null", script(assets)).replace("/*PLAN*/null", script(data))
    output.parent.mkdir(exist_ok=True, parents=True)
    with output.open("x", encoding="utf-8") as f:
        f.write(html)
    return len(sections), len(assets)


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--embed", action="store_true", help="Include all displayed PNGs inside the report")
    a = p.parse_args()
    if a.out.suffix.lower() != ".html" or a.out.exists():
        p.error("Choose a new .html report file")
    sections, count = build(a.plan, a.out, embed=a.embed)
    print("Gallery:", sections, "sections,", count, "images")


if __name__ == "__main__":
    main()
