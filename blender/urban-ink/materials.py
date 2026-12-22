"""Palette-backed ink materials. Mesh and Grease Pencil use different shaders."""
import bpy
from urban_data import linear_rgba

def mesh_ink(name, hexcode, mode="flat", roughness=.5, preset=None):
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
        if preset == "paper":
            ink.inputs["Roughness"].default_value = .8
            ink.inputs["Specular IOR Level"].default_value = .22
            coords = nodes.new("ShaderNodeTexCoord")
            coords.location = (-850, -200)
            noise = nodes.new("ShaderNodeTexNoise")
            noise.location = (-650, -200)
            noise.inputs["Scale"].default_value = 135
            noise.inputs["Detail"].default_value = 2.5
            bump = nodes.new("ShaderNodeBump")
            bump.location = (-430, -200)
            bump.inputs["Strength"].default_value = .26
            bump.inputs["Distance"].default_value = .0015
            links = mat.node_tree.links
            links.new(coords.outputs["Object"], noise.inputs["Vector"])
            links.new(noise.outputs["Fac"], bump.inputs["Height"])
            links.new(bump.outputs["Normal"], ink.inputs["Normal"])
        elif preset == "ceramic":
            ink.inputs["Roughness"].default_value = .26
            ink.inputs["Coat Weight"].default_value = .35
            ink.inputs["Coat Roughness"].default_value = .2
        elif preset == "metal":
            ink.inputs["Metallic"].default_value = .88
            ink.inputs["Roughness"].default_value = .32
        elif preset is not None:
            raise ValueError("MATERIAL_PRESET must be paper, ceramic or metal.")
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

def palette_materials(palette, grease=False, mode="flat", roughness=.5, preset=None):
    def make(name, colour):
        return grease_ink(name, colour) if grease else mesh_ink(name, colour, mode, roughness, preset)
    return [make(f"Urban Ink | {palette['name']} | {i+1:02d}", colour)
            for i, colour in enumerate(palette["c"])]
