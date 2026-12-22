"""Palette-backed ink materials. Mesh and Grease Pencil use different shaders."""
import bpy
from urban_data import linear_rgba

def mesh_ink(name, hexcode, mode="flat", roughness=.5):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = linear_rgba(hexcode)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    if mode == "lit":
        ink = nodes.new("ShaderNodeBsdfPrincipled")
        ink.inputs["Base Color"].default_value = mat.diffuse_color
        ink.inputs["Roughness"].default_value = roughness
        mat.node_tree.links.new(ink.outputs["BSDF"], out.inputs["Surface"])
    elif mode == "flat":
        ink = nodes.new("ShaderNodeEmission")
        ink.inputs["Color"].default_value = mat.diffuse_color
        mat.node_tree.links.new(ink.outputs["Emission"], out.inputs["Surface"])
    else:
        raise ValueError("MATERIAL_MODE must be lit or flat.")
    ink.location = (-250, 0)
    out.location = (20, 0)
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

def palette_materials(palette, grease=False, mode="flat", roughness=.5):
    def make(name, colour):
        return grease_ink(name, colour) if grease else mesh_ink(name, colour, mode, roughness)
    return [make(f"Urban Ink | {palette['name']} | {i+1:02d}", colour)
            for i, colour in enumerate(palette["c"])]
