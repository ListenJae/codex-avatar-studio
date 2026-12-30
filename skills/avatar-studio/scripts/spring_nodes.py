# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Bounded secondary rotation from an animated XYZ turn control in Blender 4.5.

Geometry Nodes integrates a small set of independent damped oscillators.
One helper vertex per response drives one or more local FK rotations. No
Python handler, global driver namespace, or script auto-execution at playback.
"""
from dataclasses import dataclass, field
from math import cos, exp, isfinite, pi, radians, sin, sqrt

import bpy
from mathutils import Matrix, Vector


def _coefficients(hz, damping):
    if not (isfinite(hz) and 0 < hz <= 60. and 0 < damping < 1.):
        raise ValueError("Use a frequency in (0,60] Hz and a damping ratio between zero and one")
    omega = 2*pi*hz
    return omega, omega*damping, omega*sqrt(1-damping*damping)


@dataclass
class Oscillator:
    """Reference solver for verification. Angles are continuous radians. dt is seconds."""
    hz: float
    damping: float
    previous: Vector | None = None
    velocity: Vector = field(default_factory=Vector)
    lag: Vector = field(default_factory=Vector)

    def step(self, angles, dt):
        omega, gamma, wd = _coefficients(self.hz, self.damping)
        x = Vector(angles)
        if not 0 <= dt < float("inf") or len(x) != 3 or not all(map(isfinite, x)):
            raise ValueError("Use a 3D angle and finite nonnegative elapsed time")
        if self.previous is None or dt == 0:
            self.lag, self.velocity = Vector(), Vector()
        else:
            half = (self.previous-x)*.5
            s, c, e = sin(wd*dt)/wd, cos(wd*dt), exp(-gamma*dt)
            shifted = self.lag + half
            self.lag = (shifted*(c+gamma*s)+self.velocity*s)*e + half
            self.velocity = (self.velocity*(c-gamma*s)-shifted*(s*omega**2))*e
        self.previous = x.copy()
        return self.lag.copy()


def _plug(tree, src, socket):
    if isinstance(src, (int, float)):
        socket.default_value = float(src)
    else:
        tree.links.new(src, socket)


def response_group(name, hz, damping):
    """A stateful native modifier. Its first point carries the 3D angular lag."""
    omega, gamma, wd = _coefficients(hz, damping)
    tree = bpy.data.node_groups.new(name, "GeometryNodeTree")
    tree.is_modifier = True
    for direction in ("INPUT", "OUTPUT"):
        tree.interface.new_socket(name="Geometry", in_out=direction, socket_type="NodeSocketGeometry")
    source = tree.interface.new_socket(name="Angles", in_out="INPUT", socket_type="NodeSocketVector")
    source.default_value = (0., 0., 0.)

    def node(kind, x, y, label=""):
        n = tree.nodes.new(kind)
        n.location = (x*212, y*242)
        n.label = label
        return n

    incoming = node("NodeGroupInput", -1, 1)
    outgoing = node("NodeGroupOutput", 13, 1)
    start = node("GeometryNodeSimulationInput", 0, 1)
    end = node("GeometryNodeSimulationOutput", 11, 1)
    start.pair_with_output(end)
    for key in ("Previous", "Velocity", "Lag"):
        end.state_items.new("VECTOR", key)
    put = node("GeometryNodeSetPosition", 12, 1, "Angular lag in radians")
    x = incoming.outputs["Angles"]
    h = start.outputs["Delta Time"]
    link = tree.links.new
    link(incoming.outputs["Geometry"], start.inputs["Geometry"])
    link(x, start.inputs["Previous"])
    link(start.outputs["Geometry"], end.inputs["Geometry"])
    link(x, end.inputs["Previous"])

    def scalar(op, a, b, i, j, label=""):
        n = node("ShaderNodeMath", i, j, label)
        n.operation = op
        _plug(tree, a, n.inputs[0])
        if b is not None:
            _plug(tree, b, n.inputs[1])
        return n.outputs[0]

    def vec(op, a, b, i, j, label=""):
        n = node("ShaderNodeVectorMath", i, j, label)
        n.operation = op
        _plug(tree, a, n.inputs[0])
        _plug(tree, b, n.inputs[3 if op == "SCALE" else 1])
        return n.outputs[0]

    # Exact homogeneous step about the midpoint of the input interval.
    phase = scalar("MULTIPLY", h, wd, 1, 2, "Frequency")
    decay = scalar("MULTIPLY", h, -gamma, 1, 3, "Damping")
    e = scalar("EXPONENT", decay, None, 2, 3)
    c = scalar("COSINE", phase, None, 2, 2)
    s = scalar("SINE", phase, None, 2, 1)
    s = scalar("MULTIPLY", s, 1./wd, 3, 1)
    ds = scalar("MULTIPLY", s, gamma, 4, 1)
    plus = scalar("ADD", c, ds, 5, 2)
    minus = scalar("SUBTRACT", c, ds, 5, 1)
    speed = scalar("MULTIPLY", s, -(omega**2), 5, 0)
    shift = vec("SUBTRACT", start.outputs["Previous"], x, 1, 0)
    half = vec("SCALE", shift, .5, 2, 0, "Half-step input")
    pos = vec("ADD", start.outputs["Lag"], half, 3, -1)
    v = start.outputs["Velocity"]
    u = vec("SCALE", pos, plus, 6, 2)
    u1 = vec("SCALE", v, s, 6, 1)
    sum_pos = vec("ADD", u, u1, 7, 2)
    lag = vec("SCALE", sum_pos, e, 8, 2)
    lag = vec("ADD", lag, half, 9, 2, "Lag")
    w = vec("SCALE", v, minus, 6, 0)
    w1 = vec("SCALE", pos, speed, 6, -1)
    sum_vel = vec("ADD", w, w1, 7, 0)
    vel = vec("SCALE", sum_vel, e, 8, 0, "Angular velocity")
    link(lag, end.inputs["Lag"])
    link(vel, end.inputs["Velocity"])
    link(end.outputs["Geometry"], put.inputs["Geometry"])
    link(end.outputs["Lag"], put.inputs["Position"])
    link(put.outputs["Geometry"], outgoing.inputs["Geometry"])
    return tree, source.identifier


def _prop_variable(driver, name, obj, path):
    var = driver.variables.new()
    var.name = name
    var.type = "SINGLE_PROP"
    var.targets[0].id = obj
    var.targets[0].data_path = path


def sensor(control, name, hz, damping, collection=None):
    """Track a control's local, continuous XYZ Euler input. Keep the helper in the view layer."""
    if control.rotation_mode != "XYZ" or bpy.context.mode != "OBJECT":
        raise ValueError("In object mode, use a control animated in local XYZ Euler angles")
    tree, identifier = response_group(name, hz, damping)
    objects = (collection or bpy.context.collection).objects
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(0., 0., 0.)], [], [])
    obj = bpy.data.objects.new(name, mesh)
    objects.link(obj)
    obj["avatar_studio_sensor"] = True
    obj.hide_select = True
    obj.display_type = "WIRE"
    mod = obj.modifiers.new("Response", "NODES")
    mod.node_group = tree
    for axis in range(3):
        d = mod.driver_add('["'+identifier+'"]', axis).driver
        d.type = "AVERAGE"
        _prop_variable(d, "angle", control, f"rotation_euler[{axis}]")
    readout = bpy.data.objects.new(name+" signal", None)
    objects.link(readout)
    readout.empty_display_size = .002
    readout.hide_select = readout.hide_render = True
    readout.parent = obj
    readout.parent_type = "VERTEX"
    readout.parent_vertices[0] = 0
    bpy.context.view_layer.update()
    return readout

def response_matrix(rig, bone, xyz):
    """Convert a small-angle response from rest-armature axes into a bone's local axes.

    A three-vector means diagonal gain. A 3x3 matrix mixes axes, e.g. yaw to roll.
    """
    if len(xyz) != 3:
        raise ValueError("Use three gains or a 3x3 response matrix")
    matrix = Matrix.Diagonal(xyz) if all(isinstance(v, (float, int)) for v in xyz) else Matrix(xyz)
    if len(matrix) != 3 or len(matrix[0]) != 3 or not all(isfinite(x) for row in matrix for x in row):
        raise ValueError("Use finite 3x3 rotation gains")
    rest = rig.data.bones[bone].matrix_local.to_3x3().normalized()
    return [list(row) for row in rest.transposed() @ matrix]


def angles_for(target, lag, strength=1.):
    """Reference output: local XYZ radians, component limits specified in degrees."""
    raw = Matrix(target["matrix"]) @ Vector(lag)
    return Vector([strength*max(-radians(m), min(radians(m), v))
                   for v, m in zip(raw, target["limits"])])


def validate(spec):
    if not isinstance(spec, dict) or set(spec) != {"responses", "targets"}:
        raise ValueError("Expected responses and targets")
    for section in spec.values():
        if not isinstance(section, dict) or not section or any(not isinstance(k, str) or not k for k in section):
            raise ValueError("Use nonempty named responses and bone targets")
    for key, row in spec["responses"].items():
        if set(row) != {"hz", "damping"}:
            raise ValueError(f"{key}: specify hz and damping")
        _coefficients(**row)
    for key, t in spec["targets"].items():
        if set(t) != {"response", "strength", "limits", "matrix"}:
            raise ValueError(f"{key}: specify response, strength property name, limits and matrix")
        if (t["response"] not in spec["responses"] or not isinstance(t["strength"], str)
                or not 1 <= len(t["strength"].encode()) <= 60 or len(t["limits"]) != 3
                or not all(0 <= v <= 90 for v in t["limits"]) or len(t["matrix"]) != 3
                or not all(len(row) == 3 and all(isfinite(v) and abs(v) <= 10. for v in row)
                           for row in t["matrix"])):
            raise ValueError(f"{key}: invalid response, property name, limits or gains")


def clearance_offset(rig, bone_name, delta, responses):
    """Make a JSON-safe pose correction for a loose accessory bone.

    delta: maximum travel in armature coordinates at rest. Each response
    is a signed XYZ weight vector per radian of the turn controller.
    The strongest positive projection wins and saturates at one.
    """
    bone = rig.data.bones[bone_name]
    if bone.use_connect or not bone.use_local_location:
        raise ValueError(f"{bone_name}: use a disconnected bone with local location")
    direction = Vector(delta)
    if len(direction) != 3 or not 0 < direction.length < float("inf"):
        raise ValueError("Use a nonzero finite travel vector")
    local = bone.matrix_local.to_3x3().inverted() @ direction
    rows = [list(map(float, row)) for row in responses]
    if (not 1 <= len(rows) <= 3 or any(len(row) != 3 or not all(map(isfinite, row))
                                       or not any(row) for row in rows)):
        raise ValueError("Use one to three nonzero finite turn projections")
    return {"delta": list(local), "responses": rows}


def install_clearance(rig, control, bone_name, correction):
    """Drive unused local position tracks. Install before keying any action."""
    bone = rig.pose.bones[bone_name]
    data = rig.animation_data
    if (control is rig or control.rotation_mode != "XYZ" or not bone.bone.use_local_location
            or bone.bone.use_connect or bone.location.length > 1.e-8
            or (data and (data.action or data.nla_tracks
                          or any(f.data_path == bone.path_from_id("location") for f in data.drivers)))):
        raise ValueError(f"{bone_name}: install on an unused local position channel at rest")
    rows, delta = correction["responses"], correction["delta"]
    if (len(delta) != 3 or not all(map(isfinite, delta)) or not any(delta)
            or not 1 <= len(rows) <= 3 or any(len(row) != 3 or not any(row)
                    or not all(map(isfinite, row)) for row in rows)):
        raise ValueError("Check local travel and turn responses")
    terms = ["+".join(f"({v:.8g})*{k}" for k,v in zip("xyz", row) if v) for row in rows]
    weight = "min(1,max(0,"+",".join(terms)+"))"
    expressions = [f"({v:.10g})*"+weight for v in delta]
    if max(map(len, expressions)) > 250:
        raise ValueError("Use simpler correction weights")
    for k, expr in enumerate(expressions):
        d = bone.driver_add("location", k).driver
        d.type = "SCRIPTED"
        for i, axis in enumerate("xyz"):
            _prop_variable(d, axis, control, f"rotation_euler[{i}]")
        d.expression = expr
    bpy.context.view_layer.update()


def install(rig, control, panel, spec, *, collection=None):
    """Add additive local copy-rotation constraints while preserving each bone's FK.

    Install at neutral before playing the timeline. Keep the sensors evaluated.
    New strength controls on panel range from zero to one. Set to zero for
    deterministic posing or baking only the main performance.
    """
    validate(spec)
    if (rig.type != "ARMATURE" or len({rig, control, panel}) != 3 or bpy.context.mode != "OBJECT"
            or control.rotation_mode != "XYZ"):
        raise ValueError("Use separate armature, XYZ Euler control and settings panel, in object mode")
    for key, target in spec["targets"].items():
        bone = rig.pose.bones[key]
        if target["strength"] in panel:
            raise ValueError(f"Existing property: {target['strength']}")
        if bone.constraints or not bone.matrix_basis.is_identity:
            raise ValueError(f"Use an unconstrained neutral bone: {key}")

    group = collection or bpy.context.collection
    signals = {k: sensor(control, "Lag | "+k, **v, collection=group)
               for k, v in spec["responses"].items()}
    for key, target in spec["targets"].items():
        name = target["strength"]
        if name not in panel:
            panel[name] = 1.
            panel.id_properties_ui(name).update(min=0., max=1., default=1.,
                                                description="Secondary motion strength. Zero leaves FK only.")
        signal = signals[target["response"]]
        out = bpy.data.objects.new("Follow | "+key, None)
        group.objects.link(out)
        out.empty_display_size = .002
        out.rotation_mode = "XYZ"
        out.hide_render = out.hide_select = True
        for i, row in enumerate(target["matrix"]):
            limit = radians(target["limits"][i])
            if not limit or not any(row):
                continue
            d = out.driver_add("rotation_euler", i).driver
            d.type = "SCRIPTED"
            terms = []
            for gain, channel in zip(row, "xyz"):
                if not gain:
                    continue
                var = d.variables.new()
                var.name = channel
                var.type = "TRANSFORMS"
                entry = var.targets[0]
                entry.id = signal
                entry.transform_type = "LOC_"+channel.upper()
                entry.transform_space = "WORLD_SPACE"
                terms.append(f"({gain:.10g})*{channel}")
            _prop_variable(d, "fac", panel, '["'+bpy.utils.escape_identifier(name)+'"]')
            d.expression = f"max(0,min(1,fac))*max({-limit:.11g},min({limit:.11g},"+"+".join(terms)+"))"
        c = rig.pose.bones[key].constraints.new("COPY_ROTATION")
        c.name = "Follow | "+target["response"]
        c.target = out
        c.owner_space = "LOCAL"
        c.target_space = "WORLD"
        c.mix_mode = "AFTER"
    panel.update_tag()
    bpy.context.view_layer.update()
    return signals


def swing_rule(rig, bone, axis, degrees, interval, rows):
    """Build a portable rule for moving an accessory away from a bending limb.

    axis is in armature space at rest. interval and degrees are in degrees.
    Each row sums local XYZ joint angles times a signed gain. The largest
    row triggers the response, with a cosine ease at each end. Serialized
    values use local axes and radians.
    """
    if (rig.type != "ARMATURE" or bone not in rig.pose.bones or len(axis) != 3
            or not all(map(isfinite, axis)) or Vector(axis).length < 1.e-7
            or not isfinite(degrees) or not 0. < abs(degrees) <= 180.
            or len(interval) != 2 or not all(map(isfinite, interval))
            or not 0 <= interval[0] < interval[1] or not 1 <= len(rows) <= 3):
        raise ValueError("Check joint, axis and swing range")
    local = rig.data.bones[bone].matrix_local.to_quaternion().inverted() @ Vector(axis).normalized()
    terms = []
    for row in rows:
        if not 1 <= len(row) <= 3:
            raise ValueError("A swing uses one to three inputs per side")
        group = []
        for key, channel, weight in row:
            if (key not in rig.pose.bones or key == bone or channel not in ("X", "Y", "Z")
                    or not isfinite(weight) or not weight):
                raise ValueError(f"Check source angle for {key}")
            if bone in (p.name for p in rig.pose.bones[key].parent_recursive):
                raise ValueError("Do not drive a parent from its own descendant")
            group.append([key, channel, float(weight)])
        terms.append(group)
    return dict(bone=bone, axis=list(local), angle=radians(degrees),
                interval=list(map(radians, interval)), rows=terms)


def install_swing(rig, rule, *, collection=None):
    """Install a local additive rotation using only built-in Blender drivers.

    Use a rule from swing_rule. The object is a helper, not a deform bone.
    Apply before the existing local FK and any spring rotation.
    """
    target = rig.pose.bones[rule["bone"]]
    label = "Swing | " + target.name
    if target.constraints.get(label) or not target.matrix_basis.is_identity:
        raise ValueError("Install once, on a neutral accessory bone")
    inputs, expressions = {}, []
    for row in rule["rows"]:
        terms = []
        for key, axis, weight in row:
            short = inputs.setdefault((key,axis), "a"+str(len(inputs)))
            terms.append(f"({weight:.7g})*{short}")
        expressions.append("+".join(terms))
    expr = expressions[0] if len(expressions) == 1 else "max("+",".join(expressions)+")"
    low, high = rule["interval"]
    x = f"min(pi,max(0,({expr}-{low:.10g})*{pi/(high-low):.10g}))"
    expr = f"{.5*rule['angle']:.10g}*(1-cos({x}))"
    if len(expr) > 250:
        raise ValueError("Simplify the angular rule")
    ob = bpy.data.objects.new(label,None)
    (collection or bpy.context.collection).objects.link(ob)
    ob.empty_display_size = .002
    ob.hide_render = ob.hide_select = True
    ob.rotation_mode = "AXIS_ANGLE"
    ob.rotation_axis_angle = (0., *rule["axis"])
    driver = ob.driver_add("rotation_axis_angle", 0).driver
    driver.type = "SCRIPTED"
    for (key,axis), name in inputs.items():
        v = driver.variables.new()
        v.type = "TRANSFORMS"
        v.name = name
        t = v.targets[0]
        t.id = rig
        t.bone_target = key
        t.transform_space = "LOCAL_SPACE"
        t.transform_type = "ROT_"+axis
        t.rotation_mode = "XYZ"
    driver.expression = expr
    c = target.constraints.new("COPY_ROTATION")
    c.name, c.target = label, ob
    c.owner_space, c.target_space = "LOCAL", "WORLD"
    c.mix_mode = "BEFORE"
    bpy.context.view_layer.update()
    return ob
