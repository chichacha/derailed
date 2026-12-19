"""Native Grease Pencil 3.x strokes from the same building rings.

Separate from the mesh Geometry Nodes version: GP uses dedicated stroke
materials, and each closed ring remains independently editable.
"""
import bpy

def build_grease(scene, rings, cfg, materials):
    collection = getattr(bpy.data, "grease_pencils_v3", None)
    if collection is None:
        collection = bpy.data.grease_pencils
    gp = collection.new("Urban Ink | drawing")
    obj = bpy.data.objects.new("Urban Ink | Grease Pencil", gp)
    scene.collection.objects.link(obj)
    for mat in materials:
        gp.materials.append(mat)
    layer = gp.layers.new("Building outlines", set_active=True)
    layer.use_lights = False
    drawing = layer.frames.new(1).drawing
    drawing.add_strokes([len(ring) for ring, _, _ in rings])
    for stroke, (ring, _, values) in zip(drawing.strokes, rings):
        stroke.cyclic = True
        stroke.material_index = values[cfg.RULE]
        for point, (x, y) in zip(stroke.points, ring):
            point.position = (x*cfg.SCALE, y*cfg.SCALE, 0)
            point.radius = cfg.STROKE_RADIUS_M * cfg.SCALE
            point.opacity = 1.0
    drawing.tag_positions_changed()
    return obj
