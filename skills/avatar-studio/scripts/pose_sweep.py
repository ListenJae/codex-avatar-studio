# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Sample an evaluated pose path, locate contacts and verify return to the loaded pose.

Run only in a disposable Blender process. A case is an absolute target. Omitted
channels return to their loaded values. Intervals interpolate controller inputs
from the previous target, then let Blender evaluate the actual constraints.
"""
from argparse import ArgumentParser
from fnmatch import fnmatchcase
from pathlib import Path
import json
import math
import sys

import bpy
from mathutils import Euler

sys.path.insert(0, str(Path(__file__).resolve().parent))
import strand_audit
from mesh_audit import Surface, physical, Attachment
from render_views import load_model

CHANNELS = {"prop", "rotate", "shape"}


def columns(row, allowed):
    if not isinstance(row, dict) or row.keys() - allowed:
        raise ValueError(f"Expected a mapping with keys from {sorted(allowed)}: {row!r}")


def finite(v):
    if not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError(f"Expected a finite number, got {v!r}")
    return float(v)


def names(values):
    if not isinstance(values, list) or not all(isinstance(s, str) and s for s in values):
        raise ValueError("Use an array of nonempty name patterns")
    return values


def select_pairs(scene, pairs):
    """Mesh names or @Collection* globs, with $self on the right for individual self checks."""
    if not isinstance(pairs, list):
        raise ValueError("pairs must be a list of two-pattern arrays")
    meshes = {ob.name for ob in scene.objects if ob.type == "MESH" and not ob.get("avatar_studio_sensor")}

    def match(pattern):
        if pattern.startswith("@"):
            found = {ob.name for c in scene.collection.children_recursive if fnmatchcase(c.name, pattern[1:])
                     for ob in c.all_objects if ob.name in meshes}
        else:
            found = {n for n in meshes if fnmatchcase(n, pattern)}
        if not found:
            raise ValueError(f"No meshes matched {pattern!r}")
        return sorted(found)

    result = {}
    for pair in pairs:
        if len(names(pair)) != 2:
            raise ValueError("Use two patterns per pair")
        a, b = pair
        left = match(a)
        right = None if b == "$self" else match(b)
        before = 0
        for name in left:
            for other in right or [name]:
                if name == other and right and (len(left) > 1 or len(right) > 1):
                    continue
                before += 1
                result.setdefault(tuple(sorted((name, other))), (name, other))
        if not before:
            raise ValueError(f"Empty contact set for {pair!r}")
    return list(result.values())


class Channel:
    """One input, with its exact loaded state retained for cleanup."""
    def __init__(self, scene, kind, path):
        self.kind, self.path = kind, path
        if kind == "prop":
            ob, self.key = path.rsplit(":", 1)
            self.obj = scene.objects[ob]
            self.raw = self.obj[self.key]
            self.base = finite(self.raw)
        elif kind == "shape":
            keys = {o.data.shape_keys for o in scene.objects if o.type == "MESH" and o.data.shape_keys}
            self.blocks = [k.key_blocks[path] for k in keys if path in k.key_blocks
                           and k.key_blocks[path] != k.reference_key]
            if not self.blocks:
                raise ValueError(f"Missing editable shape key {path}")
            self.raw = [b.value for b in self.blocks]
            if len(set(self.raw)) != 1:
                raise ValueError(f"Different initial values for {path}. Drive the owning controller instead.")
            self.base = self.raw[0]
        else:
            if path in scene.objects:
                self.obj = scene.objects[path]
            else:
                ob, bone = path.split(":", 1)
                self.obj = scene.objects[ob].pose.bones[bone]
            mode = self.obj.rotation_mode
            self.attr = {"QUATERNION": "rotation_quaternion", "AXIS_ANGLE": "rotation_axis_angle"}.get(mode, "rotation_euler")
            self.raw = tuple(getattr(self.obj, self.attr))
            self.base = list(map(math.degrees, self.obj.matrix_basis.to_euler("XYZ")))

    def validate(self, value):
        if self.kind == "rotate":
            if not isinstance(value, list) or len(value) != 3:
                raise ValueError(f"{self.path} needs [X,Y,Z] in degrees")
            return list(map(finite, value))
        v = finite(value)
        if self.kind == "shape" and not all(b.slider_min <= v <= b.slider_max for b in self.blocks):
            raise ValueError(f"Outside shape slider range: {self.path}")
        if self.kind == "prop":
            if isinstance(self.raw, int) and (not v.is_integer() or isinstance(self.raw, bool) and v not in (0, 1)):
                raise ValueError(f"Use a discrete value for {self.path}")
            bounds = self.obj.id_properties_ui(self.key).as_dict()
            if not bounds.get("min", -math.inf) <= v <= bounds.get("max", math.inf):
                raise ValueError(f"Outside property range: {self.path}")
        return v

    def apply(self, start, end, t):
        if self.kind == "rotate":
            e = Euler([math.radians(a + (b-a)*t) for a, b in zip(start, end)], "XYZ")
            q = e.to_quaternion()
            if self.attr == "rotation_quaternion":
                rotation = q
            elif self.attr == "rotation_axis_angle":
                axis, angle = q.to_axis_angle()
                rotation = (angle, *axis)
            else:
                rotation = e if self.obj.rotation_mode == "XYZ" else q.to_euler(self.obj.rotation_mode)
            setattr(self.obj, self.attr, rotation)
            return list(map(math.degrees, e))
        v = start + (end-start)*t
        if self.kind == "prop":
            if isinstance(self.raw, int):
                v = type(self.raw)(end if t == 1 else start)
            self.obj[self.key] = v
            self.obj.update_tag()
        else:
            for b in self.blocks:
                b.value = v
        return v

    def restore(self):
        if self.kind == "rotate":
            setattr(self.obj, self.attr, self.raw)
        elif self.kind == "prop":
            self.obj[self.key] = self.raw
            self.obj.update_tag()
        else:
            for block, v in zip(self.blocks, self.raw):
                block.value = v


def records(scene, cases):
    """Pre-validate names and numeric domains before moving any input."""
    if not isinstance(cases, list) or not cases:
        raise ValueError("Specify at least one pose")
    channels, labels, targets = {}, set(), []
    for row in cases:
        columns(row, CHANNELS | {"name", "intervals", "moves"})
        label, n = row["name"], row.get("intervals", 1)
        if not isinstance(label, str) or not label or label in labels:
            raise ValueError(f"Use a unique nonempty case name: {label!r}")
        if type(n) is not int or n < 1:
            raise ValueError("intervals must be a positive integer")
        labels.add(label)
        data = {}
        for kind in sorted(CHANNELS):
            values = row.get(kind, {})
            if not isinstance(values, dict):
                raise ValueError(f"{kind} must map paths to values")
            for path, val in values.items():
                key = kind, path
                if key not in channels:
                    channels[key] = Channel(scene, *key)
                data[key] = channels[key].validate(val)
        targets.append((label, n, data))
    if not channels:
        raise ValueError("No controller inputs found")
    return channels, targets


def traverse(channels, path, visit):
    """Walk prevalidated controller targets, restoring their loaded values even on error."""
    try:
        prev = {}
        for label, n, data in path:
            for i in range(1, n+1):
                inputs = {}
                for key, control in channels.items():
                    a, b = prev.get(key, control.base), data.get(key, control.base)
                    inputs.setdefault(key[0], {})[key[1]] = control.apply(a, b, i/n)
                bpy.context.view_layer.update()
                visit(label, i, n, inputs)
            prev = data
    finally:
        for control in channels.values():
            control.restore()
        bpy.context.view_layer.update()


def frames(rig):
    result = {}
    if rig:
        ev = rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
        for b in ev.pose.bones:
            m = ev.matrix_world @ b.matrix
            result[b.name] = [finite(x) for row in m for x in row]
    return result


def local_frames(rig, watched):
    """Track relative transforms so a child cannot pass by riding a moving parent."""
    if not watched:
        return {}
    ev = rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
    result = {}
    for key in watched:
        b = ev.pose.bones[key]
        rel = b.parent.matrix.inverted() @ b.matrix if b.parent else b.matrix
        result[key] = [finite(x) for row in rel for x in row]
    return result


def resources(scene):
    blocks = [*scene.objects, *bpy.data.shape_keys, *(m.node_tree for m in bpy.data.materials if m.node_tree)]
    drivers = [(o, c) for o in blocks if o.animation_data for c in o.animation_data.drivers]
    externals = [i.name for i in bpy.data.images if i.users and i.source in {"FILE", "TILED", "MOVIE", "SEQUENCE"}
                 and not i.packed_file]
    return drivers, externals


def probes(scene, rows):
    if not isinstance(rows, list):
        raise ValueError("gaps must be an array")
    result = {}
    for row in rows:
        columns(row, {"name", "a", "b", "source", "target"})
        name, a = row["name"], row["a"]
        b = row.get("b", a)
        names([name, a, b])
        if name in result or any(scene.objects[k].type != "MESH" for k in (a, b)):
            raise ValueError("Use a distinct gap name and two mesh names")
        result[name] = (a, b, names(row.get("source", [])), names(row.get("target", [])))
    return result


def attachment_rows(pairs, rows):
    if not isinstance(rows, list):
        raise ValueError("attachments must be an array")
    out = {}
    for item in rows:
        columns(item, {"a", "b", "center", "radius"})
        a, b = item["a"], item["b"]
        names([a,b])
        pair = (a,b) if (a,b) in pairs else (b,a)
        if a == b or pair not in pairs:
            raise ValueError("Declare the two different attachment meshes in pairs")
        center = item["center"]
        if not isinstance(center, list) or len(center) != 3 or any(type(v) is bool for v in center):
            raise ValueError("Use three rest coordinates")
        if type(item["radius"]) is bool or finite(item["radius"]) <= 0:
            raise ValueError("Use a positive attachment radius")
        out.setdefault(pair, []).append((list(map(finite, center)), item["radius"]))
    return out


def outside(row):
    return bool(row["fibre_hits"]) or any(
        r.get("outside_attachment", r["pairs"]) for r in row["contacts"])


def run(scene, plan):
    columns(plan, {"pairs", "attachments", "gaps", "fibres", "fibre_gap", "rig", "cases", "omit_shell", "include_ink", "record_matrices"})
    channels, path = records(scene, plan["cases"])
    pairs = select_pairs(scene, plan.get("pairs", []))
    declared = attachment_rows(pairs, plan.get("attachments", []))
    zones = {}
    fibres = strand_audit.select(scene, plan.get("fibres", []))
    gap = plan.get("fibre_gap", {})
    columns(gap, {"clearance", "tolerance", "catmull"})
    if "fibre_gap" in plan:
        if not fibres or "clearance" not in gap or any(type(v) is bool for k,v in gap.items() if k != "catmull"):
            raise ValueError("For fibre_gap, specify fibres and a numeric clearance")
        if type(gap.get("catmull", False)) is not bool:
            raise ValueError("catmull must be a boolean")
        if finite(gap["clearance"]) < 0 or finite(gap.get("tolerance", .00002)) <= 0:
            raise ValueError("Check fibre_gap distances")
    distances = probes(scene, plan.get("gaps", []))
    rig = scene.objects[plan["rig"]] if "rig" in plan else None
    if rig and rig.type != "ARMATURE":
        raise ValueError("rig must name an armature object")
    moves = {row["name"]: names(row.get("moves", [])) for row in plan["cases"]}
    watched = sorted({name for keys in moves.values() for name in keys})
    if watched and (not rig or any(name not in rig.pose.bones for name in watched)):
        raise ValueError("For moves, specify a rig and exact bone names on it")
    if plan.get("record_matrices") and not rig:
        raise ValueError("Specify the rig when capturing matrices")
    for field in ["record_matrices", "include_ink"]:
        if field in plan and type(plan[field]) is not bool:
            raise ValueError(f"{field} must be boolean")
    drivers, externals = resources(scene)
    result = dict(basis="Blender world, row-major", pairs=pairs, samples=[], driver_count=len(drivers),
                  external_images=externals, rig=plan.get("rig"), no_motion=[])
    shapes = [b for k in bpy.data.shape_keys for b in k.key_blocks if b != k.reference_key]
    subjects = {key for pair in pairs for key in pair} | {k for pair in distances.values() for k in pair[:2]}
    subjects.update(n for _, n in fibres)
    result["attachments"] = plan.get("attachments", [])
    result["fibres"] = fibres
    result["fibre_gap"] = gap
    objs = [scene.objects[key] for key in sorted(subjects)]
    result["gaps"] = plan.get("gaps", [])
    graph = bpy.context.evaluated_depsgraph_get()

    def capture(label, i, n, inputs):
        bpy.context.view_layer.update()
        mats = frames(rig)
        # One snapshot per mesh *per evaluated sample*, including parents' world transforms.
        snapshots = {o.name: Surface(o, graph) for o in objs}
        if label is None and i == 0:
            for (a, b), specs in declared.items():
                zones[a, b] = [Attachment(snapshots[a], snapshots[b], *spec) for spec in specs]
        hits = []
        for a, b in pairs:
            contact = snapshots[a].contacts(snapshots[b], attachments=zones.get((a,b), ()))
            if contact["pairs"]:
                hits.append(contact)
        invalid = [[o.name, c.data_path, c.array_index] for o, c in drivers if not c.is_valid or not c.driver.is_valid]
        row = dict(case=label, step=i, intervals=n, inputs=inputs, contacts=hits, invalid_drivers=invalid)
        row["fibre_hits"] = strand_audit.inspect(scene, fibres, snapshots, graph, **gap)
        if distances:
            row["gaps"] = {key: snapshots[a].closest(src, dst, snapshots[b])
                           for key, (a, b, src, dst) in distances.items()}
        if plan.get("record_matrices"):
            row["matrices"] = mats
        result["samples"].append(row)
        return mats, [finite(b.value) for b in shapes]

    with physical(objs, omit=names(plan.get("omit_shell", [])), include_ink=plan.get("include_ink", False)) as skipped:
        result["omitted"] = skipped
        initial, shape0 = capture(None, 0, 0, {})
        baseline = local_frames(rig, watched)
        def visit(label, i, n, inputs):
            capture(label, i, n, inputs)
            if i == n and moves[label]:
                actual = local_frames(rig, moves[label])
                changes = {key: max(abs(a-b) for a, b in zip(baseline[key], local))
                           for key, local in actual.items()}
                result["samples"][-1]["local_change"] = changes
                result["no_motion"].extend([label, key] for key, x in changes.items() if x <= 1e-5)

        traverse(channels, path, visit)
        end, shape1 = capture(None, 1, 0, {})
    result["max_matrix_drift"] = max((abs(a-b) for k, row in initial.items()
                                     for a, b in zip(row, end[k])), default=None)
    result["max_shape_drift"] = max((abs(a-b) for a, b in zip(shape0, shape1)), default=None)
    return result


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("model", type=Path)
    p.add_argument("plan", type=Path)
    p.add_argument("--out", type=Path, required=True)
    stop = p.add_mutually_exclusive_group()
    stop.add_argument("--fail-on-contact", action="store_true")
    stop.add_argument("--fail-outside-attachments", action="store_true")
    a = p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not bpy.app.background or bpy.data.filepath:
        p.error("Use a disposable empty background process with auto-execution disabled")
    if a.out.exists():
        p.error("Choose a new report file")
    data = run(load_model(a.model), json.loads(a.plan.read_text(encoding="utf-8-sig")))
    data.update(model=a.model.name, blender=bpy.app.version_string)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("x", encoding="utf-8") as f:
        json.dump(data, f, allow_nan=False, ensure_ascii=False, indent=2)
    issues = [row for row in data["samples"] if row["invalid_drivers"]]
    touched = [row for row in data["samples"] if row["contacts"] or row["fibre_hits"]]
    unexpected = [row for row in touched if outside(row)]
    print("Sweep:", len(data["samples"]), "samples,", len(data["pairs"])+len(data["fibres"]), "pairs,",
          len(touched), "with contacts,", len(unexpected), "outside joins,", len(issues), "with invalid drivers,",
          len(data["no_motion"]), "unmoved bone expectations")
    if (issues or data["no_motion"] or (touched and a.fail_on_contact)
            or (unexpected and a.fail_outside_attachments)):
        raise ValueError("Inspect the saved sweep report")


if __name__ == "__main__":
    main()
