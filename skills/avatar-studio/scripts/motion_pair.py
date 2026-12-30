# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Composite two verified, contiguous PNG takes at the same pixels per unit and frame rate."""
import argparse
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion_take import finite, read, schedule


def inspect(path):
    take = read(path)
    if take.get("no_motion"):
        raise ValueError("A requested joint did not move")
    rows = take["rows"]
    if not rows or any(row["frame"] != i for i, row in enumerate(rows, 1)):
        raise ValueError("Frames must be in order with no gaps")
    frames = list(schedule(dict(fps=take["fps"], keys=rows)))
    if len(rows) < 2:
        raise ValueError("Include every frame beginning with frame 1")
    camera = take["camera"]
    size = camera["size"]
    if (len(size) != 2 or not all(type(n) is int and 32 <= n <= 8192 for n in size)
            or len(camera["yaw"]) != 1 or len(camera["center"]) != 3
            or not all(map(finite, [*camera["center"], *camera["yaw"], camera["height"], camera["pitch"]]))
            or abs(camera["pitch"]) >= 90 or not 0 < camera["height"] < 1e6):
        raise ValueError("Expected the same orthographic camera fields as motion_take")
    folder, files = path.resolve().parent, []
    for row in rows:
        if not (0 <= row.get("max_error_deg", 0) <= .0001
                and 0 <= row.get("max_error_value", 0) <= .00001):
            raise ValueError("Unmatched control values")
        name = row.get("file", "")
        image = folder / name
        if (not name or ":" in name or image.name != name or image.suffix.lower() != ".png"
                or image.is_symlink() or image.resolve().parent != folder):
            raise ValueError(f"Expected a local PNG at frame {row['frame']}")
        with image.open("rb") as stream:
            raw = stream.read(24)
        if (raw[:8] != b"\x89PNG\r\n\x1a\n" or raw[12:16] != b"IHDR"
                or list(struct.unpack(">II", raw[16:24])) != size):
            raise ValueError(f"Wrong PNG dimensions at {name}")
        files.append(image)
    if len(set(files)) != len(files):
        raise ValueError("Use a distinct PNG file per frame")
    return (camera, take["fps"], frames), files


def pair(a, b):
    spec, left = inspect(a)
    other, right = inspect(b)
    for key, x, y in zip(("camera", "fps", "control track"), spec, other):
        if x != y:
            raise ValueError(f"Different {key} between takes")
    return spec[0], spec[1], left, right


def compose(args):
    import bpy

    dest = args.out.resolve()
    if args.out.is_symlink() or dest.exists() or dest.suffix.lower() != ".mp4":
        raise ValueError("Choose a new .mp4 path")
    if any(ch in str(dest) for ch in "#{}%"):
        raise ValueError("Avoid render path expansion characters")
    camera, fps, left, right = pair(args.first, args.second)
    w, h = camera["size"]
    n = len(left)
    scene = bpy.data.scenes.new("Review takes")
    scene.frame_start, scene.frame_end = 1, n
    r = scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
    r.fps, r.fps_base = fps, 1.
    r.use_sequencer, r.use_compositing = True, False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.sequencer_colorspace_settings.name = "sRGB"
    strips = scene.sequence_editor_create().strips
    font = bpy.data.fonts.load(str(args.font.resolve(strict=True))) if args.font else None

    def box(channel, x, y, width, height, color):
        strip = strips.new_effect("Paper", "COLOR", channel, 1, frame_end=n+1)
        strip.color = color
        strip.blend_type = "ALPHA_OVER"
        strip.transform.scale_x, strip.transform.scale_y = width/1920, height/1080
        strip.transform.offset_x, strip.transform.offset_y = x-960, 540-y
        return strip

    def title(channel, x, label):
        if not label.strip() or len(label) > 24 or not label.isprintable():
            raise ValueError("Use short, single-line labels of up to 24 characters")
        txt = strips.new_effect("Caption", "TEXT", channel, 1, frame_end=n+1)
        if font:
            txt.font = font
        txt.text = label
        txt.font_size = 34
        txt.color = (.08, .13, .20, 1.)
        txt.anchor_x, txt.anchor_y = "LEFT", "CENTER"
        txt.location = (x/1920, 1.-41/1080)
        txt.wrap_width = 0.
        txt.blend_type = "ALPHA_OVER"

    box(1, 960, 540, 1920, 1080, (.85, .875, .91))
    box(2, 960, 41, 1920, 82, (.98, .985, .99))
    box(3, 960, 540, 2, 1080, (.72, .76, .82))
    for i, files in enumerate((left, right)):
        strip = strips.new_image("Take", str(files[0]), 4+i, 1, fit_method="ORIGINAL")
        for path in files[1:]:
            strip.elements.append(path.name)
        strip.frame_final_duration = n
        strip.transform.offset_x = (i*2-1)*480
        strip.transform.offset_y = -37.
        strip.transform.scale_x = strip.transform.scale_y = min(950/w, 990/h)
        strip.blend_type = "ALPHA_OVER"
        strip.alpha_mode = "STRAIGHT"
        box(6+i, 42+i*960, 41, 8, 32, (.0, .42, .39) if i else (.32, .39, .5))
        title(8+i, 68+960*i, args.labels[i])
    line = box(10, 960, 1076, 1920, 8, (.0, .42, .39))
    for frame, x in [(1, -1920+1920/n), (n, 0.)]:
        line.transform.offset_x = x
        line.transform.keyframe_insert(data_path="offset_x", frame=frame)
    for curve in scene.animation_data.action.fcurves:
        for key in curve.keyframe_points:
            key.interpolation = "LINEAR"
    r.filepath = str(dest)
    r.use_file_extension = False
    r.image_settings.file_format = "FFMPEG"
    r.ffmpeg.format = "MPEG4"
    r.ffmpeg.codec = "H264"
    r.ffmpeg.audio_codec = "NONE"
    r.ffmpeg.constant_rate_factor = "PERC_LOSSLESS"
    r.ffmpeg.ffmpeg_preset = "GOOD"
    r.ffmpeg.gopsize = min(fps, 15)
    if "FINISHED" not in bpy.ops.render.render(scene=scene.name, animation=True) or not dest.is_file():
        raise RuntimeError("Movie export failed")
    print(f"Paired {n} frames at {fps} fps in {dest}")


if __name__ == "__main__":
    import bpy

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--labels", nargs=2, default=["A", "B"])
    parser.add_argument("--font", type=Path)
    if not bpy.app.background or bpy.data.filepath:
        parser.error("Use an empty disposable Blender background process")
    compose(parser.parse_args(sys.argv[sys.argv.index("--")+1:]))
