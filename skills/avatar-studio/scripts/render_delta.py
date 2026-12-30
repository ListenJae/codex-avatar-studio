# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Locate new dark or transparent spots in registered, same-light PNGs.

Intended for before/after reducing a mesh or repacking an identical render.
Does not compare differently drawn characters or produce a similarity score.
"""
import argparse
import json
from pathlib import Path


def islands(mask, size, area, limit, offset):
    """Count 8-connected regions above area. Boxes use exclusive right/bottom."""
    w, h = size
    rows = []
    count = total = 0
    for at, value in enumerate(mask):
        if not value:
            continue
        mask[at] = 0
        todo = [at]
        n = 0
        lo, top, hi, bottom = w, h, -1, -1
        while todo:
            i = todo.pop()
            x, y = i % w, i // w
            n += 1
            lo, top = min(lo, x), min(top, y)
            hi, bottom = max(hi, x), max(bottom, y)
            for v in range(max(y-1,0), min(y+2,h)):
                for j in range(v*w+max(x-1,0), v*w+min(x+2,w)):
                    if mask[j]:
                        mask[j] = 0
                        todo.append(j)
        if n >= area:
            count += 1
            total += n
            a,b = offset
            if len(rows) < limit or rows[-1]["pixels"] < n:
                rows.append(dict(pixels=n, box=[a+lo,b+top,a+hi+1,b+bottom+1]))
                rows.sort(key=lambda row: -row["pixels"])
                del rows[limit:]
    return dict(regions=count, pixels=total, largest=rows)


def inspect(reference, candidate, *, box=None, inset=2, drop=18, area=4, limit=12):
    from PIL import Image, ImageChops, ImageFilter

    def read(file):
        with Image.open(file, formats=["PNG"]) as im:
            return im.convert("RGBA")
    a, b = read(reference), read(candidate)
    if a.size != b.size:
        raise ValueError("Use identical camera and output dimensions")
    if not (type(inset) is int and 0 <= inset <= 12 and type(drop) is int and 1 <= drop <= 255
            and type(area) is int and area > 0 and type(limit) is int and 1 <= limit <= 500):
        raise ValueError("Invalid inset, luma drop, area or report limit")
    if box is None:
        box = [0,0,*a.size]
    if (len(box) != 4 or any(type(k) is not int for k in box)
            or not (0 <= box[0] < box[2] <= a.width and 0 <= box[1] < box[3] <= a.height)):
        raise ValueError("Select a nonempty rectangle within the frame")
    opaque = a.getchannel("A").point(lambda x: 255 if x >= 250 else 0)
    if inset:
        opaque = opaque.filter(ImageFilter.MinFilter(2*inset+1))
    opaque, a, b = (im.crop(box) for im in (opaque, a, b))
    if not opaque.getbbox():
        raise ValueError("No opaque reference interior in the selected area")
    solid = b.getchannel("A").point(lambda x: 255 if x >= 250 else 0)
    lost = ImageChops.multiply(opaque, b.getchannel("A").point(lambda x: 255 if x <= 127 else 0))
    delta = ImageChops.subtract(a.convert("L"), b.convert("L")).point(lambda x: 255 if x >= drop else 0)
    dark = ImageChops.multiply(ImageChops.multiply(opaque, solid), delta)

    def measure(im):
        return islands(bytearray(im.tobytes()), im.size, area, limit, box[:2])

    return dict(box=list(box), min_area=area, inset=inset, drop=drop,
                dark=measure(dark), missing=measure(lost))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference", type=Path)
    p.add_argument("candidate", type=Path)
    p.add_argument("--box", nargs=4, type=int, metavar=("LEFT","TOP","RIGHT","BOTTOM"))
    p.add_argument("--inset", type=int, default=2)
    p.add_argument("--drop", type=int, default=18)
    p.add_argument("--area", type=int, default=4)
    p.add_argument("--limit", type=int, default=12)
    p.add_argument("--out", type=Path, required=True)
    options = vars(p.parse_args())
    out = options.pop("out")
    report = inspect(**options)
    report["images"] = [options[k].name for k in ("reference","candidate")]
    with out.open("x", encoding="utf8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print("Inspect:", report["dark"]["regions"], "dark,",
          report["missing"]["regions"], "alpha-loss regions")


if __name__ == "__main__":
    main()
