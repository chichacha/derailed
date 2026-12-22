"""Brushed brass: fine parallel machining marks and coloured metallic reflections.

Open in Blender's Scripting workspace and Run Script, or import create_material.
No external textures or Python packages required. Blender 4.x/5.x shader API.
"""
import bpy

# Edit these settings before running the script.
COLOR = "#D4A64F"       # any #RRGGBB colour, in sRGB
SCALE = 1.0            # higher = smaller / finer surface details
ROUGHNESS = 0.32
BUMP_STRENGTH = 0.35
COLOR_VARIATION = 0.1
APPLY_TO_ACTIVE_OBJECT = True

TITLE = "Brushed Brass"


def _linear_rgba(color):
    """Convert a #RRGGBB sRGB colour to Blender's scene-linear RGBA."""
    value = color.lstrip("#")
    if len(value) != 6:
        raise ValueError("color must be a #RRGGBB hex string")
    srgb = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    rgb = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
           for c in srgb]
    return (*rgb, 1.0)


def _node(tree, kind, label, xy):
    node = tree.nodes.new(kind)
    node.label = label
    node.location = xy
    return node


def _noise(tree, vector, scale, detail, label, xy):
    node = _node(tree, "ShaderNodeTexNoise", label, xy)
    node.inputs["Scale"].default_value = scale
    node.inputs["Detail"].default_value = detail
    tree.links.new(vector, node.inputs["Vector"])
    return node.outputs["Fac"]


def _tint(tree, source, color, variation, xy):
    """One editable base colour, with light/dark variations driven by noise."""
    levels = _node(tree, "ShaderNodeMapRange", "Pigment variation", xy)
    levels.inputs["From Min"].default_value = 0.25
    levels.inputs["From Max"].default_value = 0.75
    levels.inputs["To Min"].default_value = 1 - variation
    levels.inputs["To Max"].default_value = 1 + variation
    tree.links.new(source, levels.inputs["Value"])
    tint = _node(tree, "ShaderNodeHueSaturation", "Base colour (edit me)",
                 (xy[0] + 200, xy[1]))
    tint.inputs["Color"].default_value = color
    tree.links.new(levels.outputs["Result"], tint.inputs["Value"])
    return tint.outputs["Color"]


def _bump(tree, source, strength, distance, label, xy, normal=None):
    node = _node(tree, "ShaderNodeBump", label, xy)
    node.inputs["Strength"].default_value = strength
    node.inputs["Distance"].default_value = distance
    tree.links.new(source, node.inputs["Height"])
    if normal is not None:
        tree.links.new(normal, node.inputs["Normal"])
    return node.outputs["Normal"]

def _stretch(tree, vector, factors, xy):
    node = _node(tree, "ShaderNodeVectorMath", "Directional grain", xy)
    node.operation = "MULTIPLY"
    node.inputs[1].default_value = factors
    tree.links.new(vector, node.inputs[0])
    return node.outputs["Vector"]

def create_material(color=COLOR, *, scale=SCALE, roughness=ROUGHNESS,
                    bump_strength=BUMP_STRENGTH,
                    color_variation=COLOR_VARIATION, name=None):
    """Return a new editable Blender material; do not change any objects."""

    if scale <= 0:
        raise ValueError("scale must be greater than zero")
    if not all(0 <= v <= 1 for v in (roughness, bump_strength, color_variation)):
        raise ValueError("roughness, bump_strength and color_variation must be 0–1")
    rgba = _linear_rgba(color)
    # A fresh datablock preserves previous materials and their UI edits.
    material = bpy.data.materials.new(name or f"DERAILED | {TITLE} | {color}")
    material.use_nodes = True
    material.use_fake_user = True
    material.diffuse_color = rgba
    material.roughness = roughness
    tree = material.node_tree
    tree.nodes.clear()
    coord = _node(tree, "ShaderNodeTexCoord", "Object-space texture", (-1000, 80))
    vector = coord.outputs["Object"]
    shader = _node(tree, "ShaderNodeBsdfPrincipled", TITLE, (650, 180))
    shader.inputs["Base Color"].default_value = rgba
    shader.inputs["Roughness"].default_value = roughness
    output = _node(tree, "ShaderNodeOutputMaterial", "Material output", (1000, 180))
    tree.links.new(shader.outputs["BSDF"], output.inputs["Surface"])

    stretched = _stretch(tree, vector, (1.5, 90, 90), (-760, 220))
    brush = _noise(tree, stretched, scale, 5, "Fine brushing", (-520, 260))
    tint = _tint(tree, brush, rgba, color_variation, (-240, 420))
    normal = _bump(tree, brush, bump_strength, 0.006 / scale,
                   "Brushing relief", (-240, 40))
    shader.inputs["Metallic"].default_value = 1.0
    material.metallic = 1.0
    # Anisotropic reflection follows the shader tangent (UV-dependent by default).
    anisotropy = shader.inputs.get("Anisotropic IOR Level")
    if anisotropy is not None:
        anisotropy.default_value = 0.45
    tree.links.new(tint, shader.inputs["Base Color"])
    tree.links.new(normal, shader.inputs["Normal"])

    return material


if __name__ == "__main__":
    material = create_material()
    obj = bpy.context.view_layer.objects.active
    if APPLY_TO_ACTIVE_OBJECT and obj is not None and obj.type == "MESH":
        # Only change the active slot of the active mesh, not other objects.
        obj.active_material = material
    print(f"Created {material.name}")
