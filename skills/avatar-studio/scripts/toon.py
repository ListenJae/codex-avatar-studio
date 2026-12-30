# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Optional character-specific, normal-driven colour ramps and inverted ink hulls.

For Blender edits. Use separate viewer-compatible materials on the GLB copy.
"""
import math

import bpy
from mathutils import Vector


def _rgb(color):
    if len(color) != 3 or not all(math.isfinite(c) and c >= 0 for c in color):
        raise ValueError("Use nonnegative, scene-linear RGB triples")
    return (*color, 1.)


def ramp(name, stops, *, light, occlusion=0., distance=.01):
    """Map a world-space normal dot light in [-1, 1] to a measured palette."""
    light = Vector(light)
    if len(light) != 3 or not 0. < light.length < math.inf:
        raise ValueError("Use a finite direction pointing towards the key light")
    if not 0 <= occlusion <= 1 or not 0 < distance < math.inf:
        raise ValueError("Invalid occlusion amount or radius")
    stops = [(k, _rgb(c)) for k, c in stops]
    if (not 2 <= len(stops) <= 32 or not all(-1 <= k <= 1 for k, _ in stops)
            or not all(a[0] < b[0] for a, b in zip(stops, stops[1:]))):
        raise ValueError("Use 2..32 stops in increasing dot-product order")
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = stops[len(stops)//2][1]
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    def add(kind, x, y=0):
        n = nodes.new("ShaderNode"+kind)
        n.location = (x, y)
        return n
    geom = add("NewGeometry", -900)
    dot = add("VectorMath", -690)
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = light.normalized()
    links.new(geom.outputs["Normal"], dot.inputs[0])
    norm = add("Math", -490)
    norm.operation = "MULTIPLY_ADD"
    norm.inputs[1].default_value = norm.inputs[2].default_value = .5
    links.new(dot.outputs["Value"], norm.inputs[0])
    palette = add("ValToRGB", -280)
    palette.color_ramp.interpolation = "EASE"
    links.new(norm.outputs[0], palette.inputs[0])
    elements = palette.color_ramp.elements
    elements.remove(elements[1])
    for i, (value, rgba) in enumerate(stops):
        pos = (value+1)*.5
        stop = elements.new(pos) if i else elements[0]
        stop.position, stop.color = pos, rgba
    color = palette.outputs[0]
    if occlusion:
        ao = add("AmbientOcclusion", -200, -325)
        ao.samples = 6
        ao.inputs["Distance"].default_value = distance
        mix = add("MixRGB", 40)
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = occlusion
        links.new(color, mix.inputs[1])
        links.new(ao.outputs["AO"], mix.inputs[2])
        color = mix.outputs[0]
    emit = add("Emission", 265)
    links.new(color, emit.inputs["Color"])
    links.new(emit.outputs[0], add("OutputMaterial", 485).inputs["Surface"])
    return mat


def outline(obj, width, color):
    """Add an editable, outward-facing silhouette stroke after deformation."""
    if obj.type != "MESH" or obj.data.users > 1 or not obj.data.materials or not 0 < width < math.inf:
        raise ValueError("Use a single-user shaded mesh and positive width")
    rgba = _rgb(color)
    mat = bpy.data.materials.new(obj.name+" ink")
    mat.use_nodes = mat.use_backface_culling = True
    mat["avatar_studio_ink"] = True
    mat.diffuse_color = rgba
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-430, 230)
    emit = nodes.new("ShaderNodeEmission")
    emit.location = (-430, -205)
    emit.inputs[0].default_value = rgba
    clear = nodes.new("ShaderNodeBsdfTransparent")
    clear.location = (-430, -372)
    mix = nodes.new("ShaderNodeMixShader")
    links.new(geom.outputs["Backfacing"], mix.inputs[0])
    links.new(emit.outputs[0], mix.inputs[1])
    links.new(clear.outputs[0], mix.inputs[2])
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (210, 0)
    links.new(mix.outputs[0], out.inputs["Surface"])
    slot = len(obj.data.materials)
    obj.data.materials.append(mat)
    shell = obj.modifiers.new("Ink hull", "SOLIDIFY")
    shell.thickness = width
    shell.offset = 1
    shell.use_flip_normals = True
    shell.use_rim = False
    shell.material_offset = slot
    return shell

def tint_blend(material, base, alternate, *, label="Pose colour"):
    """Blend a single linked vertex colour with a second, returning its factor socket.

    Use a separate material for each independent pose control. The mesh needs
    both colour attributes. Only the specified colour link is changed, leaving
    all lighting, AO and other multiply nodes intact.
    """
    if not base or not alternate or base == alternate or not material.use_nodes:
        raise ValueError("Use a node material and two distinct named colour layers")
    tree = material.node_tree
    sources = [n for n in tree.nodes if n.type == "VERTEX_COLOR" and n.layer_name == base]
    if len(sources) != 1 or len(sources[0].outputs["Color"].links) != 1:
        raise ValueError(f"Need one colour link for {base!r}")
    src = sources[0]
    socket = src.outputs["Color"]
    dest = socket.links[0].to_socket
    if dest.node.label == label and dest.node.type == "MIX_RGB":
        raise ValueError("This colour already has a pose blend")
    second = tree.nodes.new("ShaderNodeVertexColor")
    second.layer_name = alternate
    blend = tree.nodes.new("ShaderNodeMixRGB")
    blend.label = label
    blend.blend_type = "MIX"
    blend.location = src.location
    src.location.x -= 240.
    second.location = (src.location.x, src.location.y-175.)
    blend.inputs[0].default_value = 0.
    tree.links.new(socket, blend.inputs[1])
    tree.links.new(second.outputs["Color"], blend.inputs[2])
    tree.links.new(blend.outputs[0], dest)
    return blend.inputs[0]
