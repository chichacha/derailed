"""Small reusable palette and shader helpers."""
import bpy
import json
from pathlib import Path

def read_palette(name):
    palettes = json.loads(Path(__file__).with_name("palettes.json").read_text())
    return next(p for p in palettes if p["name"] == name)

def linear_rgba(hexcode):
    def linear(c):
        return c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4
    return (*[linear(int(hexcode[i:i+2],16)/255) for i in (1,3,5)], 1.0)

def base(name, hexcode, roughness):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = linear_rgba(hexcode)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = mat.diffuse_color
    bsdf.inputs["Roughness"].default_value = roughness
    return mat, bsdf

def dough():
    mat, bsdf = base("Donut | golden baked dough", "#c88942", .65)
    n, l = mat.node_tree.nodes, mat.node_tree.links
    coords = n.new("ShaderNodeTexCoord")
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 7
    noise.inputs["Detail"].default_value = 3
    l.new(coords.outputs["Object"], noise.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = .18
    ramp.color_ramp.elements[0].color = linear_rgba("#a45d25")
    ramp.color_ramp.elements[1].position = .82
    ramp.color_ramp.elements[1].color = linear_rgba("#efcb8b")
    l.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    pores = n.new("ShaderNodeTexNoise")
    pores.inputs["Scale"].default_value = 63
    pores.inputs["Detail"].default_value = 2.8
    l.new(coords.outputs["Object"], pores.inputs["Vector"])
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .32
    bump.inputs["Distance"].default_value = .035
    l.new(pores.outputs["Fac"], bump.inputs["Height"])
    l.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def icing(palette):
    mat, bsdf = base("Donut | icing", palette["icing"], .27)
    bsdf.inputs["Coat Weight"].default_value = .22
    bsdf.inputs["Coat Roughness"].default_value = .28
    return mat

def sprinkles(palette):
    return [base(f"Donut | candy {i+1:02d}", colour, .36)[0]
            for i,colour in enumerate(palette["sprinkles"])]
