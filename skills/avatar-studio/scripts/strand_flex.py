# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Bend individual open Blender Hair Curves from a bounded angular response.

The modifier rotates each control-polygon segment, then accumulates changes
per spline. Roots stay fixed. No depsgraph handler or file-time script.
"""
from math import isfinite, radians

import bpy
import numpy as np

ATTRIBUTE = "strand_flex"


def flex_group(name="Strand bend"):
    tree = bpy.data.node_groups.new(name, "GeometryNodeTree")
    tree.is_modifier = True
    for direction in ("INPUT", "OUTPUT"):
        tree.interface.new_socket(name="Geometry", in_out=direction, socket_type="NodeSocketGeometry")
    tree.interface.new_socket(name="Signal", in_out="INPUT", socket_type="NodeSocketObject")
    for key, value, high in (("Gain", .2, 10.), ("Limit", radians(2.), 1.57), ("Amount", 1., 1.)):
        s = tree.interface.new_socket(name=key, in_out="INPUT", socket_type="NodeSocketFloat")
        s.min_value = 0.
        s.max_value = high
        s.default_value = value
        if key == "Limit":
            s.subtype = "ANGLE"

    def node(kind, x, y, label=""):
        n = tree.nodes.new(kind)
        n.location = (x*218, y*252)
        n.label = label
        return n

    link = tree.links.new
    incoming = node("NodeGroupInput", -1, 1).outputs
    info = node("GeometryNodeObjectInfo", 0, .7, "Angular lag in rest axes")
    info.transform_space = "ORIGINAL"
    link(incoming["Signal"], info.inputs["Object"])
    axis = info.outputs["Location"]
    attr = node("GeometryNodeInputNamedAttribute", 2, -1, "Per-strand response")
    attr.data_type = "FLOAT"
    attr.inputs["Name"].default_value = ATTRIBUTE
    t = node("GeometryNodeSplineParameter", 0, -1.1).outputs["Factor"]

    def scalar(op, a, b, i, j):
        n = node("ShaderNodeMath", i, j)
        n.operation = op
        link(a, n.inputs[0])
        link(b, n.inputs[1])
        return n.outputs[0]

    mag = node("ShaderNodeVectorMath", 1, .7)
    mag.operation = "LENGTH"
    link(axis, mag.inputs[0])
    angle = scalar("MULTIPLY", mag.outputs["Value"], incoming["Gain"], 2, .7)
    angle = scalar("MINIMUM", angle, incoming["Limit"], 3, .7)
    angle = scalar("MULTIPLY", angle, incoming["Amount"], 4, .7)
    ramp = scalar("MULTIPLY", t, t, 1, -1.)
    falloff = scalar("MULTIPLY", ramp, attr.outputs["Attribute"], 3, -.6)
    amount = scalar("MULTIPLY", angle, falloff, 5, .7)
    index = node("GeometryNodeInputIndex", 0, 2).outputs["Index"]
    where = node("GeometryNodeCurveOfPoint", 3, 3)
    link(index, where.inputs["Point Index"])
    before = node("GeometryNodeOffsetPointInCurve", 1, 2, "Previous point")
    before.inputs["Offset"].default_value = -1
    link(index, before.inputs["Point Index"])
    prev = node("GeometryNodeFieldAtIndex", 3, 2)
    prev.domain = "POINT"
    prev.data_type = "FLOAT_VECTOR"
    p = node("GeometryNodeInputPosition", 2, 1.4).outputs["Position"]
    link(p, prev.inputs["Value"])
    link(before.outputs["Point Index"], prev.inputs["Index"])

    def diff(a, b, i, j):
        n = node("ShaderNodeVectorMath", i, j)
        n.operation = "SUBTRACT"
        link(a, n.inputs[0])
        link(b, n.inputs[1])
        return n.outputs[0]

    direction = diff(p, prev.outputs["Value"], 4, 2)
    rotate = node("ShaderNodeVectorRotate", 6, 1.8, "Bend segment in place")
    rotate.rotation_type = "AXIS_ANGLE"
    link(direction, rotate.inputs["Vector"])
    link(axis, rotate.inputs["Axis"])
    link(amount, rotate.inputs["Angle"])
    delta = diff(rotate.outputs["Vector"], direction, 7, 2)
    free = node("GeometryNodeSwitch", 8, 2, "Anchor the first point")
    free.input_type = "VECTOR"
    link(before.outputs["Is Valid Offset"], free.inputs["Switch"])
    link(delta, free.inputs["True"])
    total = node("GeometryNodeAccumulateField", 9, 2)
    total.domain = "POINT"
    total.data_type = "FLOAT_VECTOR"
    link(free.outputs["Output"], total.inputs["Value"])
    link(where.outputs["Curve Index"], total.inputs["Group ID"])
    move = node("GeometryNodeSetPosition", 10, 2, "Apply displacement")
    link(incoming["Geometry"], move.inputs["Geometry"])
    link(total.outputs["Leading"], move.inputs["Offset"])
    link(move.outputs["Geometry"], node("NodeGroupOutput", 11, 2).inputs["Geometry"])
    return tree


def attach(hair, tree, signal, factors, *, gain=.2, limit=2., control=None):
    """Factors are one response in [0,1] per strand. Limit is in degrees.

    Signal is a helper whose world location represents a continuous angular
    lag in radians along the geometry's rest axes. Optional control is an
    (object, custom property name) pair for a zero-to-one overall multiplier.
    """
    if hair.type != "CURVES" or hair.data.users > 1 or ATTRIBUTE in hair.data.attributes:
        raise ValueError("Use unique Hair Curves without an existing flex attribute")
    count = len(hair.data.curves)
    values = np.asarray(factors, dtype=np.float32)
    if (not count or values.shape != (count,) or not np.isfinite(values).all()
            or np.min(values) < 0 or np.max(values) > 1 or not 0 <= gain <= 10
            or not 0 < limit < 90 or not isfinite(gain+limit)):
        raise ValueError("Supply finite strand factors, gain and limit")
    if signal is None or hair == signal or tree.bl_idname != "GeometryNodeTree":
        raise ValueError("Use a separate response signal and a bend group")
    if control:
        panel, key = control
        if panel == hair or key not in panel or not 0 <= panel[key] <= 1:
            raise ValueError("Expected a separate control property in [0,1]")
    sockets = {s.name: s.identifier for s in tree.interface.items_tree if s.in_out == "INPUT"}
    if not {"Signal", "Gain", "Limit", "Amount"} <= sockets.keys():
        raise ValueError("Use a group made by flex_group()")
    attr = hair.data.attributes.new(ATTRIBUTE, "FLOAT", "CURVE")
    attr.data.foreach_set("value", np.ascontiguousarray(values))
    mod = hair.modifiers.new("Elastic tips", "NODES")
    mod.node_group = tree
    mod[sockets["Signal"]] = signal
    mod[sockets["Gain"]] = float(gain)
    mod[sockets["Limit"]] = radians(limit)
    if control:
        d = mod.driver_add('["'+sockets["Amount"]+'"]').driver
        d.type = "SCRIPTED"
        var = d.variables.new()
        var.name = "level"
        var.type = "SINGLE_PROP"
        var.targets[0].id = panel
        var.targets[0].data_path = '["'+bpy.utils.escape_identifier(key)+'"]'
        d.expression = "min(1,max(0,level))"
    hair.data.update_tag()
    return mod
