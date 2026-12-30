# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Isolate and render one hand in wrist coordinates, before or after rigging.

Usage and landmark conventions are documented in references/hands.md.
Only the throwaway background scene is changed. No model is saved.
"""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_views import checks, configure_subject, load_model, pose_arguments, render

POINTS = ("wrist", "index", "middle", "little")


def frame(landmarks, side):
    """Return origin, one palm unit, and a right-handed orthographic basis."""
    wrist, index, middle, little = (Vector(landmarks[k]) for k in POINTS)
    if side not in {"L", "R"} or any(len(p) != 3 or not all(map(math.isfinite, p))
                                    for p in (wrist, index, middle, little)):
        raise ValueError("Expected L/R and four finite 3D landmarks")
    along = middle - wrist
    across = little - index
    length = along.length
    outward = across.cross(along) * (1 if side == "L" else -1)
    if length < 1e-7 or outward.length < length * length * 1e-4:
        raise ValueError("The palm landmarks are coincident or collinear")
    up = along.normalized()
    normal = outward.normalized()
    right = up.cross(normal)
    return wrist, length, Matrix((right, -normal, up)).transposed()


def from_rig(scene, args):
    arm = scene.objects[args.rig]
    if arm.type != "ARMATURE":
        raise ValueError("Choose the armature object with --rig")
    hand = arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
    side = "left" if args.side == "L" else "right"
    sets = [[side + k for k in ("Hand", "IndexProximal", "MiddleProximal", "LittleProximal")],
            [k + "." + args.side for k in ("Hand", "Index.01", "Middle.01", "Little.01")]]
    if args.bones:
        sets = [args.bones]
    for group in sets:
        if all(k in hand.pose.bones for k in group):
            return {key: list(hand.matrix_world @ hand.pose.bones[bone].head)
                    for key, bone in zip(POINTS, group)}
    raise ValueError("Supply --bones WRIST INDEX_MCP MIDDLE_MCP LITTLE_MCP")


def coverage(path):
    image = bpy.data.images.load(str(path.resolve()), check_existing=False)
    try:
        w, h = image.size
        buf = np.empty(len(image.pixels), np.float32)
        image.pixels.foreach_get(buf)
        y, x = np.where(buf.reshape(h, w, -1)[:, :, -1] > .25)
        if not len(x):
            raise ValueError(f"{path.name} is empty. Check collection visibility and the hand landmarks")
        return [int(x.min()), int(h - 1 - y.max()), int(w - 1 - x.max()), int(y.min())]
    finally:
        bpy.data.images.remove(image)


def run(args):
    if args.out.exists() or args.samples < 1 or not 96 <= args.size <= 4096:
        raise ValueError("Use a new folder, positive samples and a size from 96 to 4096")
    if not (0 < args.span < 100 and math.isfinite(args.offset)):
        raise ValueError("Use a finite offset and a positive span in palm units")
    if args.bones and not args.rig:
        raise ValueError("--bones requires --rig")
    scene = load_model(args.model)
    configure_subject(scene, args)
    extra = checks(scene, args)
    points = (from_rig(scene, args) if args.rig else
              json.loads(args.landmarks.read_text(encoding="utf-8-sig")))
    wrist, length, basis = frame(points, args.side)
    # Normalise by metacarpal length only. Finger length and palm width remain visible.
    yaw = [0, -45, -90, 180, 90, 45]
    names = ["palm", "thumb oblique", "thumb edge", "back", "little edge", "little oblique"]
    if args.side == "R":
        yaw = [-v if v != 180 else 180 for v in yaw]
    cfg = dict(center=[0., 0., args.offset], height=args.span, pitch=0, yaw=yaw,
               size=[args.size, args.size], local_frame="palm-v1-" + args.side)
    world = dict(cfg, center=list(wrist + basis.col[2] * (length * args.offset)), height=length * args.span)
    args.out.mkdir(parents=True, exist_ok=False)
    views = render(scene, args, world, basis=basis)
    warnings = extra["warnings"]
    for view, label in zip(views, names):
        margins = coverage(args.out / view["file"])
        view.update(label=label, margins_ltrb=margins)
        if min(margins) <= 1:
            warnings.append(f"{label} touches the frame. Check for cropping or unrelated geometry.")
    data = dict(model=args.model.name, camera=cfg, views=views, mode=args.mode, samples=args.samples,
                frame=scene.frame_current, landmarks=points, palm_length=length,
                knuckle_span_over_palm=(Vector(points["index"]) - Vector(points["little"])).length / length,
                only=args.only, hidden=args.hide, properties=args.prop, shapes=args.shape, **extra)
    (args.out / "views.json").write_text(json.dumps(data, indent=2, allow_nan=False), encoding="utf-8")
    print("Hand review:", args.out, "palm", length, "warnings", warnings)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("model", type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--side", choices=("L", "R"), required=True)
    p.add_argument("--only", required=True, action="append", help="Object or collection glob. Repeat to include nails.")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--rig", help="Armature object")
    src.add_argument("--landmarks", type=Path, help="World coordinates in the current pose")
    p.add_argument("--bones", nargs=4)
    p.add_argument("--mode", choices=("scene", "studio", "clay"), default="clay")
    p.add_argument("--size", type=int, default=640)
    p.add_argument("--span", type=float, default=4.6)
    p.add_argument("--offset", type=float, default=.72)
    p.add_argument("--samples", type=int, default=6)
    p.add_argument("--frame", type=int)
    for key in ("shape", "hide", "prop"):
        p.add_argument("--" + key, action="append", default=[])
    pose_arguments(p)
    if not bpy.app.background or bpy.data.filepath:
        p.error("Use --factory-startup --disable-autoexec in an empty background process")
    run(p.parse_args(sys.argv[sys.argv.index("--") + 1:]))


if __name__ == "__main__":
    main()
