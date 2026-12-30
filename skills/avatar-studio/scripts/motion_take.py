# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Check a shared control track in order, including frames omitted from the render."""
import argparse
import json
import math
from pathlib import Path
import sys


def read(path):
    def unique(pairs):
        data = dict(pairs)
        if len(data) != len(pairs):
            raise ValueError("Duplicate key in the motion plan or binding")
        return data

    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def vector(value):
    return value if isinstance(value, list) else [value]


def finite(value):
    return type(value) in (float, int) and math.isfinite(value)


def schedule(plan):
    """Absolute local XYZ degrees or a scalar per channel. Do not interpolate missing values."""
    fps, keys = plan["fps"], plan["keys"]
    if type(fps) is not int or not 1 <= fps <= 240 or not isinstance(keys, list) or not keys:
        raise ValueError("Expected 1–240 fps and nonempty keys")
    shape = {}
    prior = 0
    for item in keys:
        frame = item["frame"]
        if type(frame) is not int or not prior < frame <= 999999 or (prior == 0 and frame != 1):
            raise ValueError("Use ascending integer frames beginning at 1")
        fields = item["values"]
        if not isinstance(fields, dict) or not fields or (prior and fields.keys() != shape.keys()):
            raise ValueError("Supply every channel at every key")
        for name, value in fields.items():
            row = vector(value)
            if (not name or len(row) != (3 if isinstance(value, list) else 1)
                    or len(row) != shape.setdefault(name, len(row)) or not all(map(finite, row))):
                raise ValueError(f"Use a finite XYZ list or a single number for {name}")
        prior = frame
    curve = plan.get("curve", "linear")
    if curve not in ("linear", "smooth"):
        raise ValueError("Choose linear or smooth")
    yield 1, keys[0]["values"]
    for a, b in zip(keys, keys[1:]):
        for f in range(a["frame"] + 1, b["frame"] + 1):
            t = (f - a["frame"]) / (b["frame"] - a["frame"])
            if curve == "smooth":
                t = t*t*(3.-2.*t)
            values = {}
            for name, start in a["values"].items():
                end = b["values"][name]
                v = [(1-t)*x+t*y for x, y in zip(vector(start), vector(end))]
                values[name] = v if len(v) == 3 else v[0]
            yield f, values


def bind(scene, binding, initial):
    """Only key unbound numeric controls on the disposable copy of the loaded scene."""
    import bpy

    groups = binding["channels"]
    if groups.keys() != initial.keys():
        raise ValueError("The plan and binding need the same logical channel names")
    used, controls, fixed = set(), [], []

    def address(key, rotation=False):
        if not isinstance(key, str) or not key:
            raise ValueError("Use a control name")
        name, prop = (key, None) if rotation else key.rsplit(":", 1)
        obj = scene.objects[name]
        if rotation:
            if obj.rotation_mode != "XYZ":
                raise ValueError(f"Use a local XYZ Euler object for {name}")
            path = "rotation_euler"
        else:
            if type(obj[prop]) is not float:
                raise ValueError(f"Use a floating-point custom property for {key}")
            path = '["' + bpy.utils.escape_identifier(prop) + '"]'
        if (obj.name, path) in used:
            raise ValueError(f"Multiple inputs for {key}")
        used.add((obj.name, path))
        anim = obj.animation_data
        if anim and (anim.action or anim.nla_tracks or any(d.data_path == path for d in anim.drivers)):
            raise ValueError(f"Use an unbound control for {key}")
        return obj, prop, path

    for channel, names in groups.items():
        if not isinstance(names, list) or not names:
            raise ValueError(f"Supply one or more targets for {channel}")
        for name in names:
            controls.append((channel, *address(name, isinstance(initial[channel], list))))
    for name, value in binding.get("hold", {}).items():
        if not finite(value):
            raise ValueError("Hold values must be finite")
        obj, prop, path = address(name)
        fixed.append((name, obj, prop, obj[prop], float(value)))
        obj[prop] = float(value)
        obj.update_tag()
    return controls, fixed


def key_controls(controls, track):
    for frame, row in track:
        for channel, obj, prop, path in controls:
            if prop is None:
                obj.rotation_euler = tuple(map(math.radians, row[channel]))
            else:
                obj[prop] = float(row[channel])
            if not obj.keyframe_insert(data_path=path, frame=frame):
                raise ValueError(f"Could not key {channel}")


def check_inputs(frame, row, controls, fixed):
    peak = [0., 0.]
    for channel, obj, prop, path in controls:
        if prop is None:
            gap = max(abs(math.degrees(x)-y) for x, y in zip(obj.rotation_euler, row[channel]))
            peak[0] = max(peak[0], gap)
        else:
            gap = abs(obj[prop]-row[channel])
            peak[1] = max(peak[1], gap)
        if not math.isfinite(gap) or gap > (1e-4 if prop is None else 1e-5):
            raise ValueError(f"Frame {frame}, input mismatch for {obj.name} {path}")
    for name, obj, prop, old, value in fixed:
        if not abs(obj[prop]-value) <= 1e-5:
            raise ValueError(f"Frame {frame}, hold mismatch for {name}")
    return peak


def relative(scene, name):
    rig, key = name.split(":", 1)
    bone = scene.objects[rig].pose.bones[key]
    return bone.parent.matrix.inverted() @ bone.matrix if bone.parent else bone.matrix.copy()


def run(options):
    import bpy
    from types import SimpleNamespace
    from render_views import camera_setup, load_model, render

    plan, binding = read(options.plan), read(options.binding)
    track = list(schedule(plan))
    cfg = camera_setup(SimpleNamespace(match=options.plan))
    if len(cfg["yaw"]) != 1:
        raise ValueError("Use one camera angle per take")
    selected = set() if options.check_only else set(
        options.frames if options.frames is not None else range(1, len(track)+1))
    if any(f < 1 or f > len(track) for f in selected) or options.samples < 1:
        raise ValueError("Check the requested frames and sample count")
    if options.model.suffix.lower() != ".blend":
        raise ValueError("Provide a neutral Blender file")
    if any(ch in str(options.out.resolve()) for ch in "#{}%"):
        raise ValueError("Avoid render path expansion characters")
    if options.out.exists():
        raise FileExistsError(options.out)
    scene = load_model(options.model)
    controls, fixed = bind(scene, binding, track[0][1])
    key_controls(controls, track)
    scene.frame_start, scene.frame_end = 1, len(track)
    scene.render.fps, scene.render.fps_base = plan["fps"], 1.
    scene.render.use_motion_blur = False
    scene.cycles.use_animated_seed = False
    scene.cycles.transparent_max_bounces = 20
    if scene.render.frame_map_old != scene.render.frame_map_new or any(
            marker.camera for marker in scene.timeline_markers):
        raise ValueError("Remove time remapping and camera cuts in the review copy")
    options.out.mkdir(parents=True, exist_ok=False)
    opts = SimpleNamespace(mode="studio", samples=options.samples, out=options.out)
    report = dict(model=options.model.name, blender=bpy.app.version_string, camera=cfg,
                  samples=options.samples, fps=plan["fps"], binding=binding, rows=[],
                  initial={name: old for name, _, _, old, _ in fixed})
    camera, reference = None, {}
    peaks = {key: 0. for key in binding.get("watch", [])}
    for f, expected in track:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        record = dict(frame=f, values=expected, movement={})
        if f in selected:
            view, = render(scene, opts, cfg, reuse=camera)
            camera = scene.camera
            target = options.out / f"frame{f:06d}.png"
            (options.out / view["file"]).rename(target)
            record["file"] = target.name
        record["max_error_deg"], record["max_error_value"] = check_inputs(f, expected, controls, fixed)
        for name in peaks:
            M = relative(scene, name)
            rest = reference.setdefault(name, M.copy())
            v = max(abs(x-y) for a, b in zip(rest, M) for x, y in zip(a, b))
            record["movement"][name] = v
            peaks[name] = max(v, peaks[name])
        report["rows"].append(record)
    report["no_motion"] = [name for name, value in peaks.items() if value <= 1e-5]
    dest = options.out / "take.json"
    dest.write_text(json.dumps(report, indent=2, allow_nan=False, ensure_ascii=False), encoding="utf-8")
    if report["no_motion"]:
        raise ValueError("Stationary local joints: " + ", ".join(report["no_motion"]))
    print(f"Checked {len(track)} frames, rendered {len(selected)} in {options.out}")
    return report


if __name__ == "__main__":
    import bpy

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ("model", "plan", "binding"):
        parser.add_argument(label, type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=4)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--frames", type=int, nargs="+")
    group.add_argument("--check-only", action="store_true")
    if not bpy.app.background or bpy.data.filepath:
        parser.error("Use an empty disposable Blender background process")
    run(parser.parse_args(sys.argv[sys.argv.index("--")+1:]))
