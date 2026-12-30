# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Draw measured shadow planes on a garment UV map. No source image needed.

Values are multipliers in linear light. UV (0, 0) is the lower-left corner.
The returned PNG starts with the top scanline and uses the sRGB transfer.
"""
import struct
import zlib

import numpy as np


def mask_png(field, *, neutral=1.):
    """Encode a top-down field as an RGB PNG. Decode as sRGB and divide by neutral."""
    pixels = np.asarray(field, dtype=np.float32)
    if (pixels.ndim != 2 or pixels.size == 0 or not 0. < neutral <= 1.
            or not np.all(np.isfinite(pixels)) or pixels.min() < 0.):
        raise ValueError("Use a nonempty, finite, nonnegative field and 0 < neutral <= 1")
    linear = np.minimum(pixels*neutral, 1.)
    srgb = np.where(linear < .0031308, 12.92*linear, 1.055*linear**(1./2.4)-.055)
    samples = np.rint(srgb*255.).astype("u1")
    rows = np.pad(np.repeat(samples, 3, axis=1), ((0, 0), (1, 0)))

    def chunk(tag, data):
        return struct.pack(">I", len(data))+tag+data+struct.pack(">I", zlib.crc32(tag+data))

    header = struct.pack(">2I5B", samples.shape[1], samples.shape[0], 8, 2, 0, 0, 0)
    compressed = zlib.compress(rows.tobytes(), 8)
    return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR", header)+chunk(b"sRGB", b"\0")
            +chunk(b"IDAT", compressed)+chunk(b"IEND", b""))


class FoldMask:
    """A grayscale UV atlas. Separate strokes multiply where they overlap."""

    def __init__(self, width, height):
        if any(type(n) is not int or n < 1 for n in (width, height)):
            raise ValueError("Use positive integer dimensions")
        self.pixels = np.ones((height, width), dtype="f4")

    def plane(self, *corners):
        """Fill a triangle or ordered convex fan of (u, v, multiplier) corners.

        Return the number of painted texels. A shared diagonal is painted
        only once inside a single fan. A subpixel sliver may paint nothing.
        """
        p = np.array(corners, dtype="f8")
        if (p.ndim != 2 or p.shape[1] != 3 or len(p) < 3 or not np.isfinite(p).all()
                or p.min() < 0. or p[:, :2].max() > 1.):
            raise ValueError("Use finite UVs in [0, 1] and nonnegative multipliers")
        h, w = self.pixels.shape
        p[:, 0] = p[:, 0]*w-.5
        p[:, 1] = (1.-p[:, 1])*h-.5
        left, top = np.maximum(0, np.ceil(p[:, :2].min(0)-1e-8)).astype(int)
        right, bottom = np.minimum([w, h], np.floor(p[:, :2].max(0)+1e-8)+1).astype(int)
        if right <= left or bottom <= top:
            return 0
        target = self.pixels[top:bottom, left:right]
        drawn = np.zeros(target.shape, dtype=bool)
        x = np.arange(left, right, dtype="f8")[None, :]
        y = np.arange(top, bottom, dtype="f8")[:, None]
        for k in range(2, len(p)):
            u, v, gain = p[[0, k-1, k]].T
            det = (v[1]-v[2])*(u[0]-u[2])+(u[2]-u[1])*(v[0]-v[2])
            if abs(det) < 1.e-12:
                continue
            a = ((v[1]-v[2])*(x-u[2])+(u[2]-u[1])*(y-v[2]))/det
            b = ((v[2]-v[0])*(x-u[2])+(u[0]-u[2])*(y-v[2]))/det
            c = 1.-a-b
            use = (np.minimum(np.minimum(a, b), c) >= -1.e-10) & ~drawn
            value = a*gain[0]+b*gain[1]+c*gain[2]
            target[use] *= np.maximum(0., value[use])
            drawn |= use
        return int(drawn.sum())

    def png(self, *, neutral=1.):
        return mask_png(self.pixels, neutral=neutral)
