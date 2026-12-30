# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Render fixed orthographic views in a disposable Blender background process."""
import argparse
from fnmatch import fnmatchcase
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Matrix, Vector


def pose_arguments(parser):
    parser.add_argument("--rotate", action="append", default=[],
                        help="Object=x,y,z or Rig:Bone=x,y,z in local XYZ degrees")
    parser.add_argument("--omit-shell", action="append", default=[], metavar="SOLIDIFY_GLOB",
                        help="Exclude named legacy Solidify strokes from contacts and clay only.")
    parser.add_argument("--include-ink", action="store_true",
                        help="Keep tagged outline shells even for contacts and clay.")
    parser.add_argument("--check", action="append", nargs=2, default=[], metavar=("MESH_A", "MESH_B"),
                        help="Check evaluated intersections. Repeat a mesh name to check itself.")


def checks(scene, args):
    reports, omitted = [], []
    if args.check:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from mesh_audit import physical, report
        with physical(scene.objects, omit=getattr(args, "omit_shell", ()),
                      include_ink=getattr(args, "include_ink", False)) as omitted:
            reports = report(scene, args.check)
    messages = [f"{' / '.join(r['objects'])}: {r['pairs']} possible face intersections."
                for r in reports if r["pairs"]]
    return dict(rotations=args.rotate, contacts=reports, contact_shells_omitted=omitted, warnings=messages)


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("--out", required=True, type=Path, help="New directory")
    parser.add_argument("--poses", type=Path, help="Use the cases of a pose_sweep plan. Frame time stays fixed.")
    parser.add_argument("--match", type=Path, help="Reuse a previous views.json camera rig")
    parser.add_argument("--center", nargs=3, type=float, metavar=("X", "Y", "Z"))
    parser.add_argument("--height", type=float, help="Vertical field in Blender units")
    parser.add_argument("--size", type=int, nargs=2, metavar=("WIDTH", "HEIGHT"))
    parser.add_argument("--yaw", type=float, nargs="+", help="0 looks from -Y, 90 from +X")
    parser.add_argument("--pitch", type=float, help="Positive above the subject")
    parser.add_argument("--mode", choices=("scene", "studio", "clay"), default="studio")
    parser.add_argument("--samples", type=int, default=4)
    parser.add_argument("--frame", type=int)
    parser.add_argument("--hide", action="append", default=[], help="Object or collection glob")
    parser.add_argument("--only", action="append", default=[], help="Retain matching geometry only, by object or collection glob")
    parser.add_argument("--prop", action="append", default=[], help="Object:property=number")
    parser.add_argument("--shape", action="append", default=[], help="ShapeKey=number")
    pose_arguments(parser)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if not bpy.app.background or bpy.data.filepath:
        parser.error("Start an empty Blender with -b --factory-startup --disable-autoexec")
    if args.match and any(v is not None for v in
                          [args.center, args.height, args.size, args.yaw, args.pitch]):
        parser.error("Do not reframe a matched camera rig")
    if args.samples < 1:
        parser.error("Samples must be positive")
    if args.out.exists():
        parser.error("Choose a new output directory to preserve previous renders")
    return args


def load_model(path):
    path = path.resolve(strict=True)
    if path.suffix.lower() == ".blend":
        result = bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    elif path.suffix.lower() == ".glb":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from check_glb import read_glb, external_resources
        if external_resources(read_glb(path)):
            raise ValueError("For local review, embed all images and buffers in the GLB")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        # The importer can add an unskinned icosphere as a custom bone shape.
        # Keep it out of automatic bounds and geometry checks.
        props = bpy.ops.import_scene.gltf.get_rna_type().properties
        options = {"disable_bone_shape": True} if "disable_bone_shape" in props else {}
        result = bpy.ops.import_scene.gltf(filepath=str(path), **options)
    else:
        raise ValueError("Expected a local .blend or .glb")
    if "FINISHED" not in result:
        raise RuntimeError(f"Cannot open {path.name}")
    return bpy.context.scene


def configure_subject(scene, args):
    if args.frame is not None:
        scene.frame_set(args.frame)
    for expr in getattr(args, "rotate", []):
        key, values = expr.rsplit("=", 1)
        angles = [math.radians(float(n)) for n in values.split(",")]
        if len(angles) != 3 or not all(map(math.isfinite, angles)):
            raise ValueError(f"Use three finite angles for {key}")
        if key in scene.objects:
            target = scene.objects[key]
        else:
            name, bone = key.split(":", 1)
            target = scene.objects[name].pose.bones[bone]
        q = Euler(angles, "XYZ").to_quaternion()
        if target.rotation_mode == "QUATERNION":
            target.rotation_quaternion = q
        elif target.rotation_mode == "AXIS_ANGLE":
            axis, angle = q.to_axis_angle()
            target.rotation_axis_angle = (angle, *axis)
        else:
            target.rotation_euler = q.to_euler(target.rotation_mode)
    for expr in args.prop:
        key, value = expr.rsplit("=", 1)
        name, prop = key.rsplit(":", 1)
        ob = scene.objects[name]
        if not isinstance(ob[prop], (float, int)) or not math.isfinite(float(value)):
            raise ValueError(f"Use a numeric control for {key}")
        ob[prop] = type(ob[prop])(float(value))
        ob.update_tag()
    for expr in args.shape:
        name, value = expr.rsplit("=", 1)
        keys = {ob.data.shape_keys for ob in scene.objects
                if ob.type == "MESH" and ob.data.shape_keys}
        blocks = [k.key_blocks[name] for k in keys
                  if name in k.key_blocks and k.key_blocks[name] != k.reference_key]
        if not blocks:
            raise ValueError(f"No editable mesh shape key named {name}")
        for block in blocks:
            if not block.slider_min <= float(value) <= block.slider_max:
                raise ValueError(f"Value outside the slider range for {name}")
            block.value = float(value)
    hidden = []
    for pattern in args.hide:
        matches = [ob for ob in (*scene.objects, *scene.collection.children_recursive)
                   if fnmatchcase(ob.name, pattern)]
        if not matches:
            raise ValueError(f"No object or collection matched {pattern!r}")
        for ob in matches:
            ob.hide_render = True
            hidden.append(ob.name)
    if getattr(args, "only", None):
        allowed = set()
        for pattern in args.only:
            keep = {obj for obj in scene.objects if fnmatchcase(obj.name, pattern)}
            for col in scene.collection.children_recursive:
                if fnmatchcase(col.name, pattern):
                    keep.update(col.all_objects)
            keep = {obj for obj in keep if obj.type in GEOMETRY}
            if not keep:
                raise ValueError(f"No geometry matched {pattern!r}")
            allowed.update(keep)
        for obj in scene.objects:
            if obj.type in GEOMETRY and obj not in allowed:
                obj.hide_render = True
                hidden.append(obj.name)
        if not any(not obj.hide_render for obj in allowed):
            raise ValueError("No selected geometry is renderable")
    bpy.context.view_layer.update()
    return sorted(set(hidden))


GEOMETRY = {"MESH", "CURVES", "CURVE", "SURFACE", "META", "FONT", "VOLUME", "POINTCLOUD", "GREASEPENCIL"}


def automatic_frame(size):
    # Bound the same subject for the entire orbit. Ignore hidden review planes,
    # cameras, control empties, and lights. For a head study set a manual frame.
    points = []
    graph = bpy.context.evaluated_depsgraph_get()
    def visit(layer):
        if layer.exclude or layer.collection.hide_render:
            return
        for obj in layer.collection.objects:
            if obj.hide_render or obj.type not in GEOMETRY:
                continue
            ev = obj.evaluated_get(graph)
            bounds = ev.bound_box
            if bounds and not all(tuple(p) == (-1, -1, -1) for p in bounds):
                points.extend(ev.matrix_world @ Vector(p) for p in bounds)
        for child in layer.children:
            visit(child)
    visit(bpy.context.view_layer.layer_collection)
    if not points:
        raise ValueError("No visible geometry found. Specify --center and --height for instances.")
    low = Vector(map(min, zip(*points)))
    high = Vector(map(max, zip(*points)))
    center = (low + high) / 2
    radius = max(math.hypot(p.x - center.x, p.y - center.y) for p in points)
    return list(center), 1.1 * max(high.z - low.z, 2 * radius * size[1] / size[0])


def camera_setup(args):
    if args.match:
        cfg = json.loads(args.match.read_text(encoding="utf-8"))["camera"]
        if "local_frame" in cfg:
            raise ValueError("Match this local frame with its original detail tool")
    else:
        size = args.size or [720, 900]
        if min(size) < 32:
            raise ValueError("Invalid image size")
        center, height = args.center, args.height
        if center is None or height is None:
            auto_center, auto_height = automatic_frame(size)
            center = auto_center if center is None else center
            height = auto_height if height is None else height
        cfg = dict(size=size, center=center, height=height, pitch=args.pitch or 0,
                   yaw=args.yaw or [0, 45, -45, 90, -90, 180])
    if (len(cfg["size"]) != 2 or not all(type(v) is int and 32 <= v <= 8192 for v in cfg["size"])
            or len(cfg["center"]) != 3 or not 0 < cfg["height"] < 1e6 or not cfg["yaw"]
            or not all(math.isfinite(n) for n in (*cfg["yaw"], *cfg["center"], cfg["pitch"]))
            or abs(cfg["pitch"]) >= 90):
        raise ValueError("Invalid camera settings")
    return cfg


def neutral_light(scene, cfg, clay):
    for ob in scene.objects:
        if ob.type == "LIGHT":
            ob.hide_render = True
    world = bpy.data.worlds.new("Review world")
    world.use_nodes = True
    world.node_tree.nodes.get("Background").inputs["Color"].default_value = (0.45, 0.45, 0.45, 1)
    scene.world = world
    for i, (direction, strength) in enumerate(((-0.6, 1.65), (1.1, 0.65), (2.7, 0.85))):
        light = bpy.data.lights.new(f"Review sun {i}", "SUN")
        light.angle = 0.45
        light.energy = strength
        lamp = bpy.data.objects.new(light.name, light)
        scene.collection.objects.link(lamp)
        ray = Vector((-math.sin(direction), math.cos(direction), -0.65))
        lamp.rotation_euler = ray.to_track_quat("-Z", "Y").to_euler()
    if clay:
        mat = bpy.data.materials.new("Review matte")
        mat.use_nodes = True
        shader = mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (0.52, 0.52, 0.52, 1)
        shader.inputs["Roughness"].default_value = 0.91
        bpy.context.view_layer.material_override = mat


def render(scene, args, cfg, *, basis=None, reuse=None):
    if args.mode == "clay":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from mesh_audit import physical
        with physical(scene.objects, omit=getattr(args, "omit_shell", ()),
                      include_ink=getattr(args, "include_ink", False), render=True):
            return _render(scene, args, cfg, basis, reuse)
    return _render(scene, args, cfg, basis, reuse)


def _render(scene, args, cfg, basis, reuse):
    basis = Matrix.Identity(3) if basis is None else basis
    width, height = cfg["size"]
    target = Vector(cfg["center"])
    span = cfg["height"]
    if args.mode != "scene" and reuse is None:
        neutral_light(scene, cfg, args.mode == "clay")
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = 0
        scene.view_settings.gamma = 1
    r = scene.render
    r.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = False
    scene.cycles.seed = 0
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, height, 100
    r.pixel_aspect_x = r.pixel_aspect_y = 1
    r.film_transparent = True
    r.use_sequencer = r.use_compositing = r.use_border = r.use_multiview = False
    r.use_persistent_data = True
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    r.image_settings.color_depth = "8"
    if reuse is None:
        camera = bpy.data.cameras.new("Review camera")
        camera.type = "ORTHO"
        camera.ortho_scale = span * max(width / height, 1.0)
        camera.clip_start, camera.clip_end = max(0.00001, span * 0.0001), max(100, span * 100)
        ob = bpy.data.objects.new(camera.name, camera)
        scene.collection.objects.link(ob)
    else:
        ob = reuse
    scene.camera = ob
    frames = []
    pitch = math.radians(cfg["pitch"])
    for i, angle in enumerate(cfg["yaw"]):
        yaw = math.radians(angle)
        direction = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch),
                            math.sin(pitch)))
        ob.location = target + (basis @ direction) * max(span * 4, 5)
        ob.rotation_euler = (basis.to_quaternion() @ (-direction).to_track_quat("-Z", "Y")).to_euler()
        bpy.context.view_layer.update()
        dest = args.out / f"{i:02d}_yaw_{angle:+g}.png"
        r.filepath = str(dest.resolve())
        if "FINISHED" not in bpy.ops.render.render(write_still=True) or not dest.is_file():
            raise RuntimeError(f"Render did not produce {dest.name}")
        frames.append(dict(yaw=angle, file=dest.name))
    return frames


def series(scene, args, cfg, cases, hidden=()):
    """Render one numbered directory per interpolated pose in a disposable scene."""
    from copy import copy
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from pose_sweep import records, traverse

    channels, path = records(scene, cases)
    index = []
    options = copy(args)
    args.out.mkdir(parents=True, exist_ok=False)

    def visit(label, i, n, inputs):
        folder = f"{len(index):03d}"
        options.out = args.out / folder
        options.out.mkdir()
        extra = checks(scene, options)
        views = render(scene, options, cfg, reuse=scene.camera if index else None)
        row = dict(folder=folder, case=label, step=i, intervals=n, inputs=inputs)
        info = dict(model=args.model.name, blender=bpy.app.version_string, camera=cfg, views=views,
                    mode=args.mode, samples=args.samples, frame=scene.frame_current, hidden=hidden,
                    properties=args.prop, shapes=args.shape, only=args.only, pose=row, **extra)
        (options.out / "views.json").write_text(json.dumps(info, indent=2, allow_nan=False), encoding="utf-8")
        index.append(row)

    traverse(channels, path, visit)
    (args.out / "series.json").write_text(json.dumps(index, indent=2, allow_nan=False), encoding="utf-8")
    return index


def main():
    args = arguments()
    args.out = args.out.resolve()
    scene = load_model(args.model)
    hidden = configure_subject(scene, args)
    cfg = camera_setup(args)
    if args.poses:
        plan = json.loads(args.poses.read_text(encoding="utf-8-sig"))
        rows = series(scene, args, cfg, plan["cases"], hidden)
        print(f"Review: {len(rows)} poses x {len(cfg['yaw'])} views in {args.out}")
        return
    extra = checks(scene, args)
    args.out.mkdir(parents=True, exist_ok=False)
    frames = render(scene, args, cfg)
    info = dict(model=args.model.name, blender=bpy.app.version_string, camera=cfg, views=frames,
                mode=args.mode, samples=args.samples, frame=scene.frame_current, hidden=hidden,
                properties=args.prop, shapes=args.shape, only=args.only, **extra)
    (args.out / "views.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(f"Review: {len(frames)} views in {args.out}")


if __name__ == "__main__":
    main()
