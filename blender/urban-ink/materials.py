"""Palette-backed ink materials. Mesh and Grease Pencil use different shaders."""
import bpy
from urban_data import linear_rgba

def mesh_ink(name, hexcode):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = linear_rgba(hexcode)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    ink = nodes.new("ShaderNodeEmission")
    ink.inputs["Color"].default_value = mat.diffuse_color
    out = nodes.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(ink.outputs["Emission"], out.inputs["Surface"])
    return mat

def grease_ink(name, hexcode):
    mat = bpy.data.materials.new(name)
    bpy.data.materials.create_gpencil_data(mat)
    mat.diffuse_color = linear_rgba(hexcode)
    style = mat.grease_pencil
    style.color = mat.diffuse_color
    style.show_stroke = True
    style.show_fill = False
    return mat

def palette_materials(palette, grease=False):
    make = grease_ink if grease else mesh_ink
    return [make(f"Urban Ink | {palette['name']} | {i+1:02d}", colour)
            for i, colour in enumerate(palette["c"])]
