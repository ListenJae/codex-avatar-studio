# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Fit hand-marked orthographic landmarks. Compare selected silhouette edges with transparent renders.

All inputs are authored for the current subject. A rank-deficient view never
produces a made-up depth. Optional profile measurement uses Pillow.
"""
from argparse import ArgumentParser
from dataclasses import dataclass
import json
from math import cos, dist, isfinite, radians, sin, sqrt
from pathlib import Path


def number(x):
    if type(x) not in (int, float) or not isfinite(x):
        raise ValueError(f"Expected a finite number: {x!r}")
    return float(x)


def vector(values, n):
    if not isinstance(values, (tuple, list)) or len(values) != n:
        raise ValueError(f"Expected {n} components: {values!r}")
    return tuple(map(number, values))


def fields(row, allowed):
    if not isinstance(row, dict) or row.keys() - allowed:
        raise ValueError(f"Expected a mapping with keys from {sorted(allowed)}: {row!r}")


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


@dataclass
class View:
    """Camera matching render_views' default world basis. Origin is the projected world zero."""
    yaw: float
    origin: tuple
    scale: float
    pitch: float = 0.
    weight: float = 1.

    def __post_init__(self):
        yaw, tilt = map(radians, map(number, (self.yaw, self.pitch)))
        self.origin = vector(self.origin, 2)
        if number(self.scale) <= 0 or number(self.weight) <= 0 or abs(self.pitch) >= 90:
            raise ValueError("Require positive pixels/unit and weight, and -90 < pitch < 90")
        self.right = (cos(yaw), sin(yaw), 0.)
        self.down = (sin(yaw)*sin(tilt), -cos(yaw)*sin(tilt), -cos(tilt))
        self.ray = (sin(yaw)*cos(tilt), -cos(yaw)*cos(tilt), sin(tilt))

    def project(self, xyz):
        return [u+self.scale*dot(d, xyz) for u, d in zip(self.origin, [self.right, self.down])]

    def plane(self, pixel):
        return [(x-o)/self.scale for x, o in zip(vector(pixel, 2), self.origin)]


def solve(matrix, rhs):
    """Three-variable normal equations with column indexing and row pivoting."""
    a = [v.copy()+[r] for v, r in zip(matrix, rhs)]
    largest = max(abs(x) for row in matrix for x in row)
    for i in range(3):
        pivot = max(range(i, 3), key=lambda k: abs(a[k][i]))
        a[i], a[pivot] = a[pivot], a[i]
        if abs(a[i][i]) <= 1.e-10*largest:
            raise ValueError("Unstable view separation or weights")
        a[i] = [x/a[i][i] for x in a[i]]
        for k in range(3):
            if k != i:
                a[k] = [x-a[k][i]*y for x, y in zip(a[k], a[i])]
    return [row[3] for row in a]


def fit(views, marks, xyz=None):
    """Weighted least squares in world units. Optional third pixel component multiplies view weight."""
    if not marks or not isinstance(marks, dict) or marks.keys() - views.keys():
        raise ValueError("Each point needs marks in known views")
    if xyz is not None:
        xyz = vector(xyz, 3)
    a, b = [[0.]*3 for _ in range(3)], [0.]*3
    samples = []
    for name, mark in marks.items():
        v = views[name]
        if not isinstance(mark, (list, tuple)) or len(mark) not in (2, 3):
            raise ValueError("Use [u,v] or [u,v,weight]")
        w = v.weight * (number(mark[2]) if len(mark) == 3 else 1.)
        if not isfinite(w) or w <= 0:
            raise ValueError("Landmark weight must be positive and finite")
        uv = vector(mark[:2], 2)
        for direction, pos in zip((v.right, v.down), v.plane(uv)):
            for i in range(3):
                b[i] += w * direction[i] * pos
                for j in range(3):
                    a[i][j] += w * direction[i] * direction[j]
        samples.append((name, v, uv, w))
    ray = samples[0][1].ray
    separation = max(1-abs(dot(ray, v.ray)) for _, v, _, _ in samples)
    ambiguous = separation < 1.e-13
    if ambiguous:
        # Solve in the visible plane. Null-space components stay explicitly unknown below.
        for i in range(3):
            for j in range(3):
                a[i][j] += sum(w for *_, w in samples) * ray[i] * ray[j]
    elif separation < 1.-cos(radians(3)):
        raise ValueError("Nearly parallel rays. Add a distinct view before estimating depth.")
    p = solve(a, b)
    axes = [None if ambiguous and abs(ray[i]) > 1.e-7 else x for i, x in enumerate(p)]
    result = dict(xyz=axes, rank=2 if ambiguous else 3, views={})
    for name, v, uv, w in samples:
        def error(q):
            pixel = v.project(q)
            return dict(pixel=pixel, offset=[x-y for x, y in zip(pixel, uv)], pixels=dist(pixel, uv))
        entry = dict(drawing=uv, weight=w, fit=error(p))
        if xyz is not None:
            entry["model"] = error(xyz)
        result["views"][name] = entry
    if xyz is not None:
        result["model"] = xyz
    return result


def read_frame(folder, v):
    """Return verified local path, camera coordinates and alpha for one view."""
    from PIL import Image
    folder = Path(folder).resolve()
    data = json.loads((folder/"views.json").read_text(encoding="utf-8-sig"))
    cfg = data["camera"]
    if "local_frame" in cfg or abs(number(cfg["pitch"])-v.pitch) > 1.e-5:
        raise ValueError("Match the world camera and pitch")
    files = [e["file"] for e in data["views"] if abs((number(e["yaw"])-v.yaw+180)%360-180) < 1.e-5]
    if len(files) != 1:
        raise ValueError(f"Expected one render for {v.yaw} degrees")
    path = (folder/files[0]).resolve()
    if path.parent != folder or path.suffix.lower() != ".png":
        raise ValueError("Use a local PNG from the render folder")
    w, h = cfg["size"]
    scale = number(h)/number(cfg["height"])
    center = vector(cfg["center"], 3)
    origin = [w/2-scale*dot(v.right, center), h/2-scale*dot(v.down, center)]
    with Image.open(path) as im:
        if im.size != (w, h) or "A" not in im.getbands() or im.getchannel("A").getextrema()[0] == 255:
            raise ValueError("Expected a transparent image at the recorded resolution")
        alpha = im.getchannel("A")
    return path, View(v.yaw, origin, scale, v.pitch), alpha


def read_view(folder, v):
    _, camera, alpha = read_frame(folder, v)
    return camera, alpha


def edges(view, camera, image, rows):
    """Samples left and right extents inside optional windows. Pixel centers are n+0.5."""
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected at least one named scan row")
    w, h = image.size
    pixels = image.load()
    ratio = view.scale / camera.scale
    x0, y0 = camera.origin

    def from_x(i):
        return view.origin[0]+(i+.5-x0)*ratio

    result = []
    for row in rows:
        fields(row, {"name", "y", "extent", "window"})
        if not isinstance(row["name"], str) or not row["name"]:
            raise ValueError("Name the scanned region")
        y = number(row["y"])
        left, right = vector(row["extent"], 2)
        lo, hi = vector(row["window"], 2) if "window" in row else (-float("inf"), float("inf"))
        if not lo <= left <= right <= hi or lo >= hi:
            raise ValueError(f"Invalid extent or sampling window at {y}")
        scan = round(y0+(y-view.origin[1])/ratio-.5)
        entry = dict(name=row["name"], y=y, source=[left, right], scan=scan)
        result.append(entry)
        if not 0 <= scan < h:
            entry["issue"] = "off_frame"
            continue
        columns = [i for i in range(w) if lo <= from_x(i) <= hi]
        if not columns:
            entry["issue"] = "empty_window"
            continue
        visible = [i for i in columns if pixels[i, scan] >= 128]
        if not visible:
            entry["issue"] = "no_surface"
            continue
        if visible[0] == columns[0] or visible[-1] == columns[-1]:
            entry["issue"] = "clipped"
        l, r = from_x(visible[0]), from_x(visible[-1])
        entry.update(render=[l, r], offset=[l-left, r-right], width_error=r-l-(right-left))
    return result


def measure(plan, model=None, folder=None):
    fields(plan, {"views", "points", "profiles"})
    views = {k: View(**v) for k, v in plan["views"].items()}
    points = plan.get("points", {})
    model = {} if model is None else model
    if not views or not (points or plan.get("profiles")):
        raise ValueError("Supply calibrated views and landmarks or profiles")
    fields(model, set(points))
    results = {k: fit(views, marks, model.get(k)) for k, marks in points.items()}
    out = dict(axes="+X actor left, +Y back, +Z up", units="source pixel offsets", points=results)
    if folder is not None:
        out["profiles"] = {}
        for key, rows in plan.get("profiles", {}).items():
            v = views[key]
            cam, alpha = read_view(folder, v)
            out["profiles"][key] = edges(v, cam, alpha, rows)
    elif plan.get("profiles"):
        out["profiles_deferred"] = True
    return out


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--model", type=Path, help="Optional JSON mapping point names to world [X,Y,Z]")
    parser.add_argument("--renders", type=Path, help="render_views directory for selected edge scans")
    parser.add_argument("--out", type=Path, required=True)
    a = parser.parse_args()

    def read(file):
        return json.loads(file.read_text(encoding="utf-8-sig"))

    data = measure(read(a.plan), read(a.model) if a.model else None, a.renders)
    text = json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("x", encoding="utf-8") as f:
        f.write(text+"\n")
    print("Landmarks:", len(data["points"]), "unresolved depth:",
          sum(p["rank"] == 2 for p in data["points"].values()))
    if data.get("profiles_deferred"):
        print("Supply --renders to compare edge profiles.")
    for key, rows in data.get("profiles", {}).items():
        print(key, "scan rows:", len(rows), "need inspection:", sum("issue" in r for r in rows))


if __name__ == "__main__":
    main()
