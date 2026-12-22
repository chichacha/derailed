"""Palette-backed ink materials. Mesh and Grease Pencil use different shaders."""
import bpy
from urban_data import linear_rgba

def painted_plaster(mat, shader, options):
    """Uneven matte paint: broad tonal variation plus fine surface relief."""
    n, l = mat.node_tree.nodes, mat.node_tree.links
    opts = options or {}
    variation = opts.get("variation", .18)
    grain = opts.get("grain_scale", 135.)
    strength = opts.get("bump_strength", .32)
    distance = opts.get("bump_distance", .002)
    if not 0 <= variation <= 1 or grain <= 0 or not 0 <= strength <= 1 or distance < 0:
        raise ValueError("Paint variation and bump strength must be 0–1; grain must be positive and bump distance nonnegative.")
    shader.inputs["Metallic"].default_value = 0
    shader.inputs["Specular IOR Level"].default_value = .22
    coords = n.new("ShaderNodeTexCoord")
    coords.location = (-1100, 0)
    base = n.new("ShaderNodeRGB")
    base.label = "Paint colour — edit me"
    base.outputs[0].default_value = mat.diffuse_color
    base.location = (-840, 380)
    broad = n.new("ShaderNodeTexNoise")
    broad.label = "Uneven paint patches"
    broad.location = (-840, 80)
    broad.inputs["Scale"].default_value = 14
    broad.inputs["Detail"].default_value = 3
    l.new(coords.outputs["Object"], broad.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.label = "Paint tonal variation"
    ramp.location = (-590, 160)
    dark = 1-variation
    ramp.color_ramp.elements[0].color = (dark,dark,dark,1)
    ramp.color_ramp.elements[1].color = (1,1,1,1)
    l.new(broad.outputs["Fac"], ramp.inputs["Fac"])
    mix = n.new("ShaderNodeMixRGB")
    mix.label = "Pigment × imperfect paint"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1
    mix.location = (-360, 300)
    l.new(base.outputs[0], mix.inputs[1])
    l.new(ramp.outputs["Color"], mix.inputs[2])
    l.new(mix.outputs[0], shader.inputs["Base Color"])
    rough = n.new("ShaderNodeMapRange")
    rough.label = "Matte roughness variation"
    rough.location = (-590, -120)
    rough.inputs["To Min"].default_value = .68
    rough.inputs["To Max"].default_value = .91
    l.new(broad.outputs["Fac"], rough.inputs["Value"])
    l.new(rough.outputs["Result"], shader.inputs["Roughness"])
    fine = n.new("ShaderNodeTexNoise")
    fine.label = "Fine plaster / roller grain"
    fine.location = (-840, -360)
    fine.inputs["Scale"].default_value = grain
    fine.inputs["Detail"].default_value = 2.5
    l.new(coords.outputs["Object"], fine.inputs["Vector"])
    coarse_bump = n.new("ShaderNodeBump")
    coarse_bump.label = "Uneven painted wall"
    coarse_bump.location = (-590, -420)
    coarse_bump.inputs["Strength"].default_value = strength*.65
    coarse_bump.inputs["Distance"].default_value = distance
    l.new(broad.outputs["Fac"], coarse_bump.inputs["Height"])
    bump = n.new("ShaderNodeBump")
    bump.label = "Fine surface imperfections"
    bump.location = (-350, -420)
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = distance*.45
    l.new(coarse_bump.outputs["Normal"], bump.inputs["Normal"])
    l.new(fine.outputs["Fac"], bump.inputs["Height"])
    l.new(bump.outputs["Normal"], shader.inputs["Normal"])


def mesh_ink(name, hexcode, mode="flat", roughness=.5, preset=None, paint_options=None):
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
        if preset == "painted_plaster":
            painted_plaster(mat, ink, paint_options)
        elif preset == "paper":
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
            raise ValueError("MATERIAL_PRESET must be painted_plaster, paper, ceramic or metal.")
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

def palette_materials(palette, grease=False, mode="flat", roughness=.5, preset=None, paint_options=None):
    def make(name, colour):
        return grease_ink(name, colour) if grease else mesh_ink(name, colour, mode, roughness, preset, paint_options)
    return [make(f"Urban Ink | {palette['name']} | {preset or 'ink'} | {i+1:02d}", colour)
            for i, colour in enumerate(palette["c"])]
