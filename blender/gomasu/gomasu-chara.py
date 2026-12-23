"""
Pentomino Character Generator for Blender (written for 4.2 LTS to 5.2 LTS)

Scripting tab > Open > Run Script, then press N in the 3D Viewport > "Characters" tab.
Use a new .blend file. Switch to Material Preview or Rendered to see colours.
Each character is 5 separate cubes; Spin_<letter> turns them with face and accessory.
Press Space in the viewport to play the animation.
Rebuild only replaces objects in the "PentominoCharacters" collection.
"""
import bpy
import bmesh
import csv
import json
import math
import os
import random
import re
from contextlib import contextmanager
from mathutils import Matrix, Vector, noise

COLLECTION = "PentominoCharacters"

# ------------------------------------------------------------------ EDIT ME
# Colours and names come from Gomasu's data/characters.json.
# Faces and accessories are suggestions based on each story: change freely.
# face: "AUTO", or a cube number counted top-to-bottom, left-to-right.
CHARACTERS = {
    #     name                colour     eyes          mouth    accessory     face
    "F": ("くねくねちゃん",     "#FFADA6", "WINK",       "TONGUE",   "PROPELLER",        "AUTO"),
    "I": ("まっすぐおじさん",   "#FDCFAB", "ROUND",      "FLAT",  "NECKTIE",    "AUTO"),
    "L": ("のびのびちゃん",     "#FEE1A7", "SPARKLE",    "O",     "SPROUT",     "AUTO"),
    "N": ("ずらしくん",         "#D2E3AD", "WINK",       "SMIRK", "CAP",        "AUTO"),
    "P": ("ぎゅっとくん",       "#6BB091", "HAPPY",      "GRIN",  "BOWTIE",     "AUTO"),
    "T": ("しきりやおばさん",   "#76E1D7", "DETERMINED", "OPEN",  "WHISTLE",    "AUTO"),
    "U": ("ぎゅーおばさん",     "#85D7EF", "HAPPY",      "LAUGH", "HEART",      "4"),
    "V": ("かどっこおばさん",   "#A9C7E9", "SLEEPY",     "SMILE", "FLOWER",     "3"),
    "W": ("こつこつおばさん",   "#CBBBE8", "DETERMINED", "SMILE", "HEADBAND",   "AUTO"),
    "X": ("まんなかおじさん",   "#F0B6DF", "ROUND",      "SMILE", "MUSTACHE",   "3"),
    "Y": ("はみだしくん",       "#FFAFD0", "SPARKLE",    "CAT",   "HEADPHONES", "AUTO"),
    "Z": ("つなぎおばさん",     "#ECD2C1", "ROUND",      "CAT",   "SCARF",      "AUTO"),
}

SHAPES = {  # (column, row), row 0 is the top
    "F": [(1, 0), (2, 0), (0, 1), (1, 1), (1, 2)],
    "I": [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4)],
    "L": [(0, 0), (0, 1), (0, 2), (0, 3), (1, 3)],
    "N": [(1, 0), (1, 1), (0, 2), (1, 2), (0, 3)],
    "P": [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2)],
    "T": [(0, 0), (1, 0), (2, 0), (1, 1), (1, 2)],
    "U": [(0, 0), (2, 0), (0, 1), (1, 1), (2, 1)],
    "V": [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2)],
    "W": [(0, 0), (0, 1), (1, 1), (1, 2), (2, 2)],
    "X": [(1, 0), (0, 1), (1, 1), (2, 1), (1, 2)],
    "Y": [(1, 0), (0, 1), (1, 1), (1, 2), (1, 3)],
    "Z": [(0, 0), (1, 0), (1, 1), (1, 2), (2, 2)],
}

EYES = ["ROUND", "SPARKLE", "HAPPY", "SLEEPY", "WINK", "DETERMINED"]
MOUTHS = ["SMILE", "GRIN", "LAUGH", "OPEN", "TONGUE", "CAT", "SMIRK", "O", "POUT", "WAVY", "FLAT"]
PROPS = ["NONE", "MUG", "SIGN", "FLAG", "MINIBLOCK", "CUSHION", "STEPS", "YARN",
         "SIGNPOST", "STAR", "STACK", "GIFT", "BALLOON"]
# one prop per story
DEFAULT_PROPS = dict(X="MUG", I="SIGN", T="FLAG", U="MINIBLOCK", V="CUSHION", W="STEPS",
                     Z="YARN", F="SIGNPOST", L="STAR", N="STACK", P="GIFT", Y="BALLOON")
ACCESSORIES = ["NONE", "GLASSES", "TOPHAT", "CAP", "BERET", "CROWN", "BOW", "BOWTIE",
               "FLOWER", "SPROUT", "HEADPHONES", "MUSTACHE", "SCARF",
               "NECKTIE", "WHISTLE", "HEADBAND", "HEART", "CLIPBOARD", "PENCIL", "PROPELLER"]
DEFAULT_EXTRAS = dict(X="GLASSES", T="CLIPBOARD", I="PENCIL", F="BOW", L="BOWTIE", N="PENCIL",
                      P="PENCIL", U="BOW", V="GLASSES", W="GLASSES", Z="FLOWER", Y="SCARF")
# hidden on the back, revealed when they spin
BACKS = ["NONE", "SECRETFACE", "BACKPACK", "WINGS", "TAIL", "CAPE", "LADDER",
         "PATCH", "STAR", "ZIPPER", "NOTE",
         "PILLOW", "MAP", "MANYP", "FREESEAT", "HUGSIGN", "BOUQUET", "WHY", "ZZZ"]
DEFAULT_BACKS = dict(X="SECRETFACE", I="PILLOW", T="FREESEAT", F="WINGS", L="LADDER", N="MAP",
                     P="MANYP", U="HUGSIGN", V="CAPE", W="BOUQUET", Z="ZZZ", Y="WHY")
FACES = ["AUTO", "1", "2", "3", "4", "5"]
DARK, WHITE, RED, PINK = "#22222B", "#FFFFFF", "#D94452", "#FF6F91"
GOLD, GREEN = "#F5C542", "#4F9D4A"


# ------------------------------------------------------------------ HELPERS
def rgba(hex_colour):
    h = hex_colour.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*[v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c], 1.0)


def material(hex_colour, rough):
    """Plaster: chalky, mottled, trowel marks and fine grain. rough < 0.25 stays smooth."""
    settings = bpy.context.scene.pento_chars
    plaster = settings.plaster if rough >= 0.25 else 0.0
    name = f"PC_{hex_colour}_{int(rough * 100)}_{int(plaster * 100)}"
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    colour = rgba(hex_colour)
    mat.diffuse_color = colour
    bsdf.inputs["Base Color"].default_value = colour
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.5 - 0.35 * min(plaster, 1)
    if plaster == 0:
        return mat

    # a random offset per object stops every cube having identical marks
    coords = nodes.new("ShaderNodeTexCoord")
    info = nodes.new("ShaderNodeObjectInfo")
    offset = nodes.new("ShaderNodeVectorMath")
    links.new(coords.outputs["Object"], offset.inputs[0])
    links.new(info.outputs["Random"], offset.inputs[1])

    def grain(scale):
        tex = nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = scale
        tex.inputs["Detail"].default_value = 5.0
        links.new(offset.outputs["Vector"], tex.inputs["Vector"])
        return tex.outputs["Fac"]

    mottle = nodes.new("ShaderNodeValToRGB")
    low, high = mottle.color_ramp.elements
    low.position, high.position = 0.35, 0.7
    low.color = (*[c * (1 - 0.14 * plaster) for c in colour[:3]], 1)
    high.color = (*[c + (1 - c) * 0.1 * plaster for c in colour[:3]], 1)
    links.new(grain(2.5), mottle.inputs["Fac"])
    links.new(mottle.outputs["Color"], bsdf.inputs["Base Color"])

    normal = None
    for scale, distance in ((5.0, 0.07), (45.0, 0.012)):
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = min(0.6 * plaster, 1)
        bump.inputs["Distance"].default_value = distance
        links.new(grain(scale), bump.inputs["Height"])
        if normal:
            links.new(normal, bump.inputs["Normal"])
        normal = bump.outputs["Normal"]
    links.new(normal, bsdf.inputs["Normal"])
    return mat


def link(name, data, parent, loc=(0, 0, 0)):
    obj = bpy.data.objects.new(name, data)
    bpy.data.collections[COLLECTION].objects.link(obj)
    obj.parent = parent
    obj.location = loc
    return obj


def mesh_object(name, bm, parent, loc, colour, rough):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material(colour, rough))
    return link(name, mesh, parent, loc)


def solid(kind, parent, loc, scale, colour, rot=(0, 0, 0), rough=0.9, top=1.0):
    """BALL, BOX or CYL, one unit across before scaling. CYL top < 1 makes a cone."""
    bm = bmesh.new()
    if kind == "BALL":
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=0.5)
    elif kind == "BOX":
        bmesh.ops.create_cube(bm, size=1.0)
    else:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=32,
                              radius1=0.5, radius2=0.5 * top, depth=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((*scale, 1.0)), verts=bm.verts)
    if kind == "BALL":
        for face in bm.faces:
            face.smooth = True
    obj = mesh_object(kind, bm, parent, loc, colour, rough)
    obj.rotation_euler = rot
    if kind != "BALL":
        bevel = obj.modifiers.new("Soft edge", "BEVEL")
        bevel.width, bevel.segments = min(0.035, min(scale) * 0.3), 4
    return obj


def soft_cube(parent, loc, size, radius, lumps, colour, rough):
    """A rounded, very slightly uneven cube, like hand-finished plaster."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=size)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=30, use_grid_fill=True)
    half = size / 2
    radius = min(max(radius, 0.001), half * 0.8)
    inner = half - radius
    seed = Vector((loc[0] * 3.1, loc[2] * 1.7, random.Random(str(loc)).random() * 10))
    for v in bm.verts:
        core = Vector([max(-inner, min(inner, c)) for c in v.co])
        out = (v.co - core).normalized()
        v.co = core + out * (radius + lumps * noise.noise(v.co * 2.6 + seed))
    for face in bm.faces:
        face.smooth = True
    return mesh_object("cube", bm, parent, loc, colour, rough)


def blob(parent, points, y, colour, depth=0.03, rough=0.6):
    """A filled flat shape on the face. points are (x, y, z) from arc()."""
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new((p[0], y, p[2])) for p in points])
    result = bmesh.ops.extrude_face_region(bm, geom=[face], use_keep_orig=True)
    front = [v for v in result["geom"] if isinstance(v, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=front, vec=Vector((0, -depth, 0)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object("shape", bm, parent, (0, 0, 0), colour, rough)


def tube(parent, points, radius, colour, closed=False):
    curve = bpy.data.curves.new("line", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.use_fill_caps = True
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for p, co in zip(spline.points, points):
        p.co = (*co, 1)
    spline.use_cyclic_u = closed
    curve.materials.append(material(colour, 0.6))
    if not closed:  # round off the line ends
        for end in (points[0], points[-1]):
            solid("BALL", parent, end, (radius * 2,) * 3, colour, rough=0.6)
    return link("line", curve, parent)


def arc(cx, y, cz, rx, rz, start, end, n=16):
    """Points on an ellipse in the face plane. Angles in degrees, 270 is the bottom."""
    angles = [math.radians(start + (end - start) * i / n) for i in range(n + 1)]
    return [(cx + rx * math.cos(a), y, cz + rz * math.sin(a)) for a in angles]


# ------------------------------------------------------------------ FACE
def eyes(root, style, x, z, depth=0.0, scale=1.0):
    if scale != 1.0 or depth:  # small eyes for props
        for side in (-1, 1):
            tube(root, arc(x + side * 0.12, -0.5 + depth - 0.02, z, 0.06, 0.06, 20, 160), 0.018, DARK)
        return
    y = -0.515
    for side in (-1, 1):
        ex, ez = x + side * 0.2, z + 0.1
        if style == "HAPPY":
            tube(root, arc(ex, y, ez - 0.04, 0.1, 0.1, 20, 160), 0.025, DARK)
        elif style == "WINK" and side == 1:
            tube(root, [(ex - 0.09, y, ez), (ex + 0.09, y, ez)], 0.025, DARK)
        else:
            big = 1.2 if style == "SPARKLE" else 1.0
            solid("BALL", root, (ex, -0.5, ez), (0.25 * big, 0.1, 0.28 * big), WHITE, rough=0.2)
            solid("BALL", root, (ex, -0.55, ez - 0.02), (0.13 * big, 0.06, 0.16 * big), DARK, rough=0.1)
            solid("BALL", root, (ex + 0.03, -0.585, ez + 0.03), (0.045 * big,) * 3, WHITE)
            if style == "SPARKLE":
                solid("BALL", root, (ex - 0.035, -0.585, ez - 0.055), (0.025,) * 3, WHITE)
            if style == "SLEEPY":
                tube(root, [(ex - 0.13, -0.6, ez + 0.02), (ex + 0.13, -0.6, ez + 0.02)], 0.025, DARK)
            if style == "DETERMINED":
                tube(root, [(ex - side * 0.11, y, ez + 0.17), (ex + side * 0.11, y, ez + 0.23)], 0.028, DARK)
        solid("BALL", root, (x + side * 0.34, -0.5, z - 0.1), (0.13, 0.03, 0.08), PINK, rough=0.8)


def mouth(root, style, x, z, size=1.0):
    y, mz = -0.53, z - 0.18
    k = size

    def line(points, thick=0.024):
        tube(root, points, thick * k, DARK)

    def curve(dx, dz, rx, rz, start, end, at=y):
        return arc(x + dx * k, at, mz + dz * k, rx * k, rz * k, start, end)

    def point(dx, dz):
        return (x + dx * k, y, mz + dz * k)

    if style == "SMILE":
        line(curve(0, 0.07, 0.15, 0.12, 200, 340))
    elif style == "GRIN":  # wide, with teeth
        blob(root, curve(0, 0.06, 0.19, 0.17, 180, 360), -0.5, DARK)
        solid("BOX", root, (x, -0.535, mz + 0.03 * k), (0.3 * k, 0.03, 0.055 * k), WHITE)
    elif style in ("LAUGH", "TONGUE"):
        wide = 0.17 if style == "LAUGH" else 0.14
        blob(root, curve(0, 0.05, wide, wide * 1.15, 180, 360), -0.5, DARK)
        if style == "LAUGH":
            blob(root, curve(0, -0.13, 0.1, 0.07, 0, 180)[:-1], -0.53, RED, 0.015)
        else:
            solid("BALL", root, (x + 0.04 * k, -0.55, mz - 0.11 * k), (0.13 * k, 0.07, 0.15 * k), PINK)
    elif style == "OPEN":
        blob(root, curve(0, -0.01, 0.1, 0.1, 0, 360)[:-1], -0.5, DARK)
        solid("BALL", root, (x, -0.53, mz - 0.06 * k), (0.11 * k, 0.04, 0.06 * k), RED)
    elif style == "CAT":
        for side in (-1, 1):
            line(curve(side * 0.075, 0.03, 0.075, 0.07, 180, 360), 0.022)
    elif style == "SMIRK":
        line([point(-0.13, -0.01), point(-0.02, -0.03), point(0.08, 0.0), point(0.14, 0.07)])
    elif style == "O":
        tube(root, curve(0, -0.01, 0.06, 0.075, 0, 360), 0.028 * k, DARK, True)
    elif style == "POUT":
        line(curve(0, -0.07, 0.09, 0.08, 40, 140), 0.028)
    elif style == "WAVY":
        line([point(-0.15 + i * 0.015, 0.03 * math.sin(i * math.pi / 5)) for i in range(21)], 0.02)
    else:
        line([point(-0.1, 0), point(0.1, 0)])


# ------------------------------------------------------------------ PROPS
def prop(root, kind, x):
    """Stands on the floor beside the character. x is its centre."""
    y = -0.5
    def pole(h):
        tube(root, [(x, y, 0), (x, y, h)], 0.04, "#9A6B45")

    if kind == "MUG":
        solid("CYL", root, (x, y, 0.3), (0.55, 0.55, 0.6), WHITE)
        solid("CYL", root, (x, y, 0.605), (0.44, 0.44, 0.03), "#8A5A3B")
        tube(root, arc(x + 0.27, y, 0.3, 0.17, 0.17, -90, 90), 0.045, WHITE)
        tube(root, [(x + 0.05 * math.sin(i), y, 0.75 + i * 0.07) for i in range(7)], 0.018, WHITE)
    elif kind == "SIGN":
        pole(1.0)
        solid("BOX", root, (x, y, 1.15), (0.6, 0.14, 0.45), GOLD)
        tube(root, [(x, -0.6, 1.02), (x, -0.6, 1.28)], 0.03, DARK)
        tube(root, [(x - 0.09, -0.6, 1.2), (x, -0.6, 1.3), (x + 0.09, -0.6, 1.2)], 0.03, DARK)
    elif kind == "FLAG":
        pole(1.6)
        blob(root, [(x, 0, 1.6), (x + 0.65, 0, 1.37), (x, 0, 1.14)], y, RED, 0.06, 0.9)
    elif kind == "MINIBLOCK":
        soft_cube(root, (x, y, 0.3), 0.6, 0.1, 0.008, GOLD, 0.9)
        eyes(root, "HAPPY", x, 0.27, depth=-0.3, scale=0.6)
    elif kind == "CUSHION":
        solid("BALL", root, (x, y, 0.18), (1.0, 0.8, 0.38), RED)
        solid("BALL", root, (x, y - 0.02, 0.36), (0.12, 0.12, 0.06), GOLD)
    elif kind == "STEPS":
        for i in range(3):
            h = 0.25 * (i + 1)
            solid("BOX", root, (x - 0.32 + i * 0.32, y, h / 2), (0.32, 0.5, h), "#C9A27E")
    elif kind == "YARN":
        solid("BALL", root, (x, y, 0.33), (0.66,) * 3, RED)
        for tilt in (0.3, 1.2, 2.2):
            tube(root, [(x + 0.34 * math.cos(a) * math.cos(tilt), y + 0.34 * math.cos(a) * math.sin(tilt),
                         0.33 + 0.34 * math.sin(a)) for a in (math.tau * i / 32 for i in range(32))],
                 0.018, PINK, True)
        tube(root, [(x - i * 0.09, y - 0.3, 0.04 + 0.03 * math.sin(i)) for i in range(12)], 0.018, RED)
    elif kind == "SIGNPOST":
        pole(1.4)
        for h, side in ((1.3, 1), (0.95, -1)):
            solid("BOX", root, (x + side * 0.2, y - 0.04, h), (0.55, 0.1, 0.24), GOLD)
    elif kind == "STAR":
        pts = [(x + r * math.cos(a), 0, 2.6 + r * math.sin(a)) for r, a in
               (((0.38 if i % 2 == 0 else 0.17), math.pi / 2 + math.tau * i / 10) for i in range(10))]
        blob(root, pts, y, GOLD, 0.14, 0.9)
    elif kind == "STACK":
        for i, (dx, colour) in enumerate(((0, "#76E1D7"), (0.14, "#FFADA6"), (-0.04, GOLD))):
            solid("BOX", root, (x + dx, y, 0.2 + i * 0.4), (0.4, 0.4, 0.4), colour)
    elif kind == "GIFT":
        solid("BOX", root, (x, y, 0.3), (0.6, 0.6, 0.6), "#FDCFAB")
        solid("BOX", root, (x, y, 0.3), (0.12, 0.62, 0.62), RED)
        for side in (-1, 1):
            solid("BALL", root, (x + side * 0.11, y, 0.67), (0.23, 0.14, 0.14), RED)
    elif kind == "BALLOON":
        solid("BALL", root, (x + 0.15, y, 2.4), (0.75, 0.75, 0.92), "#85D7EF", rough=0.5)
        tube(root, [(x, y, 0), (x - 0.07, y, 0.7), (x + 0.1, y, 1.4), (x + 0.15, y, 1.95)], 0.012, DARK)


# ------------------------------------------------------------------ ACCESSORIES
def accessory(root, kind, x, z):
    """x, z is the centre of the face cube; its top is z + 0.5."""
    top = z + 0.5
    if kind == "GLASSES":
        for side in (-1, 1):
            tube(root, arc(x + side * 0.2, -0.64, z + 0.1, 0.17, 0.17, 0, 360, 32), 0.022, DARK, True)
        tube(root, [(x - 0.04, -0.64, z + 0.12), (x + 0.04, -0.64, z + 0.12)], 0.018, DARK)
    elif kind == "TOPHAT":
        solid("CYL", root, (x, 0, top + 0.03), (0.85, 0.85, 0.06), DARK)
        solid("CYL", root, (x, 0, top + 0.31), (0.55, 0.55, 0.5), DARK)
        solid("CYL", root, (x, 0, top + 0.13), (0.57, 0.57, 0.1), RED)
    elif kind == "CAP":
        solid("BALL", root, (x, 0, top), (0.85, 0.85, 0.5), RED)
        solid("CYL", root, (x, -0.47, top + 0.04), (0.55, 0.5, 0.05), RED)
    elif kind == "BERET":
        solid("BALL", root, (x + 0.08, 0, top + 0.07), (0.95, 0.9, 0.25), RED, (0, 0.18, 0), 0.9)
        solid("BALL", root, (x + 0.1, 0, top + 0.22), (0.1, 0.1, 0.12), RED, rough=0.9)
    elif kind == "CROWN":
        solid("CYL", root, (x, 0, top + 0.1), (0.6, 0.6, 0.18), GOLD, rough=0.2)
        for i in range(6):
            a = math.tau * i / 6
            solid("CYL", root, (x + 0.24 * math.cos(a), 0.24 * math.sin(a), top + 0.27),
                  (0.14, 0.14, 0.18), GOLD, rough=0.2, top=0)
    elif kind in ("BOW", "BOWTIE"):
        bx, by, bz = (x + 0.28, -0.3, top + 0.1) if kind == "BOW" else (x, -0.57, z - 0.4)
        colour = PINK if kind == "BOW" else RED
        for side in (-1, 1):
            solid("CYL", root, (bx + side * 0.13, by, bz), (0.26, 0.2, 0.24), colour,
                  (0, -side * math.pi / 2, 0), top=1.0 if kind == "BOW" else 0.95)
        solid("BALL", root, (bx, by, bz), (0.13, 0.22, 0.15), colour)
    elif kind == "FLOWER":
        fx, fz = x + 0.3, top - 0.05
        for i in range(5):
            a = math.tau * i / 5
            solid("BALL", root, (fx + 0.11 * math.cos(a), -0.54, fz + 0.11 * math.sin(a)),
                  (0.16, 0.08, 0.16), WHITE)
        solid("BALL", root, (fx, -0.59, fz), (0.11, 0.08, 0.11), GOLD)
    elif kind == "SPROUT":
        tube(root, [(x, 0, top), (x + 0.02, 0, top + 0.18), (x, 0, top + 0.3)], 0.025, GREEN)
        for side in (-1, 1):
            solid("BALL", root, (x + side * 0.14, 0, top + 0.34), (0.28, 0.14, 0.11), GREEN,
                  (0, -side * 0.45, 0))
    elif kind == "HEADPHONES":
        band = [(x + 0.58 * math.cos(math.pi * i / 24), 0, z + 0.58 * math.sin(math.pi * i / 24) ** 0.5
                 if 0 < i < 24 else z) for i in range(25)]
        tube(root, band, 0.04, DARK)
        for side in (-1, 1):
            solid("CYL", root, (x + side * 0.57, 0, z), (0.4, 0.4, 0.16), RED, (0, math.pi / 2, 0))
    elif kind == "MUSTACHE":
        for side in (-1, 1):
            solid("BALL", root, (x + side * 0.11, -0.56, z - 0.07), (0.26, 0.1, 0.1), DARK,
                  (0, side * 0.35, 0), 0.8)
    elif kind == "NECKTIE":
        solid("BOX", root, (x, -0.56, z - 0.37), (0.13, 0.08, 0.1), RED)
        solid("CYL", root, (x, -0.57, z - 0.66), (0.24, 0.08, 0.48), RED, top=0.4)
    elif kind == "WHISTLE":
        tube(root, [(x - 0.3, -0.53, z - 0.27), (x, -0.57, z - 0.45), (x + 0.3, -0.53, z - 0.27)], 0.015, DARK)
        solid("BALL", root, (x, -0.59, z - 0.46), (0.17, 0.14, 0.17), GOLD, rough=0.2)
        solid("BOX", root, (x + 0.11, -0.59, z - 0.42), (0.16, 0.1, 0.08), GOLD, rough=0.2)
    elif kind == "HEADBAND":
        solid("BOX", root, (x, 0, z + 0.36), (1.05, 1.05, 0.13), WHITE, rough=0.9)
        solid("BALL", root, (x, -0.54, z + 0.36), (0.1, 0.04, 0.1), RED)
    elif kind == "HEART":
        for side in (-1, 1):
            solid("BALL", root, (x + side * 0.065, -0.56, z - 0.36), (0.17, 0.09, 0.17), RED)
        solid("CYL", root, (x, -0.56, z - 0.45), (0.27, 0.09, 0.14), RED, (math.pi, 0, 0), top=0)
    elif kind == "CLIPBOARD":
        cx, cz = x + 0.3, z - 0.78
        solid("BOX", root, (cx, -0.57, cz), (0.48, 0.07, 0.62), "#9A6B45")
        solid("BOX", root, (cx, -0.615, cz - 0.03), (0.39, 0.02, 0.5), WHITE)
        solid("BOX", root, (cx, -0.63, cz + 0.27), (0.18, 0.05, 0.09), DARK)
        for i in range(3):
            row = cz + 0.11 - i * 0.14
            tube(root, [(cx - 0.14, -0.63, row), (cx - 0.11, -0.63, row - 0.035),
                        (cx - 0.06, -0.63, row + 0.04)], 0.012, GREEN)
            tube(root, [(cx - 0.01, -0.63, row), (cx + 0.14, -0.63, row)], 0.012, DARK)
    elif kind == "PROPELLER":  # F wants to Fly
        solid("BALL", root, (x, 0, top), (0.7, 0.7, 0.34), "#85D7EF")
        tube(root, [(x, 0, top + 0.12), (x, 0, top + 0.34)], 0.025, DARK)
        rotor = link("Spin_rotor", None, root, (x, 0, top + 0.36))
        for side, colour in ((-1, RED), (1, GOLD)):
            solid("BALL", rotor, (side * 0.21, 0, 0), (0.4, 0.15, 0.05), colour)
        s = bpy.context.scene.pento_chars
        if s.spin != "OFF":  # four extra turns per loop
            frames = round(s.seconds * 24)
            for f in range(frames):
                rotor.rotation_euler = (0, 0, math.tau * 4 * f / frames)
                rotor.keyframe_insert("rotation_euler", index=2, frame=f + 1)
    elif kind == "PENCIL":
        tube(root, [(x + 0.24, -0.56, z + 0.2), (x + 0.5, -0.56, z + 0.48)], 0.045, GOLD)
        tube(root, [(x + 0.17, -0.56, z + 0.125), (x + 0.24, -0.56, z + 0.2)], 0.022, DARK)
        solid("BALL", root, (x + 0.52, -0.56, z + 0.5), (0.11,) * 3, PINK)
    elif kind == "SCARF":
        solid("BOX", root, (x, 0, z - 0.43), (1.07, 1.07, 0.18), RED, rough=0.9)
        solid("BOX", root, (x + 0.28, -0.58, z - 0.64), (0.2, 0.07, 0.45), RED, (0, -0.15, 0), 0.9)


# ------------------------------------------------------------------ BACKS AND LETTERS
def back_side(parent, x):
    """A handle turned 180 degrees: draw on it as if drawing on the front."""
    handle = link("Back", None, parent, (x, 0, 0))
    handle.rotation_euler = (0, 0, math.pi)
    return handle


def surprise(root, kind, z):
    if kind == "SECRETFACE":
        eyes(root, "WINK", 0, z)
        mouth(root, "TONGUE", 0, z)
    elif kind == "BACKPACK":
        solid("BOX", root, (0, -0.66, z - 0.08), (0.66, 0.34, 0.68), RED)
        solid("BOX", root, (0, -0.86, z - 0.22), (0.46, 0.1, 0.28), GOLD)
        for side in (-1, 1):
            tube(root, [(side * 0.22, -0.66, z + 0.25), (side * 0.28, -0.5, z + 0.42)], 0.04, DARK)
    elif kind == "WINGS":
        for side in (-1, 1):
            solid("BALL", root, (side * 0.46, -0.55, z + 0.14), (0.66, 0.09, 0.46), "#85D7EF",
                  (0, -side * 0.45, 0))
            solid("BALL", root, (side * 0.36, -0.55, z - 0.23), (0.44, 0.09, 0.32), "#FFAFD0",
                  (0, side * 0.4, 0))
    elif kind == "TAIL":
        solid("BALL", root, (0, -0.66, z - 0.22), (0.44, 0.38, 0.44), WHITE)
    elif kind == "CAPE":
        blob(root, [(-0.36, 0, z + 0.3), (0.36, 0, z + 0.3), (0.62, 0, z - 0.75),
                    (0, 0, z - 0.62), (-0.62, 0, z - 0.75)], -0.53, RED, 0.06, 0.9)
    elif kind == "LADDER":
        for side in (-1, 1):
            tube(root, [(side * 0.17, -0.55, z - 0.45), (side * 0.17, -0.55, z + 0.45)], 0.035, "#9A6B45")
        for i in range(5):
            h = z - 0.36 + i * 0.18
            tube(root, [(-0.17, -0.55, h), (0.17, -0.55, h)], 0.028, "#9A6B45")
    elif kind == "PATCH":
        solid("BOX", root, (0.1, -0.5, z - 0.06), (0.5, 0.05, 0.5), GOLD, (0, 0.2, 0))
        for side in (-1, 1):
            tube(root, [(0.1 + side * 0.2, -0.54, z - 0.24), (0.1 + side * 0.2, -0.54, z + 0.12)], 0.014, DARK)
    elif kind == "STAR":
        points = [(r * math.cos(a), 0, z + r * math.sin(a)) for r, a in
                  ((0.34 if i % 2 == 0 else 0.15, math.pi / 2 + math.tau * i / 10) for i in range(10))]
        blob(root, points, -0.5, GOLD, 0.08, 0.9)
    elif kind == "ZIPPER":
        tube(root, [(0, -0.51, z - 0.42), (0, -0.51, z + 0.42)], 0.025, DARK)
        for i in range(9):
            h = z - 0.36 + i * 0.09
            tube(root, [(-0.06, -0.51, h), (0.06, -0.51, h)], 0.012, DARK)
        solid("BOX", root, (0, -0.55, z + 0.3), (0.09, 0.06, 0.18), GOLD)
    elif kind == "PILLOW":  # I: lying down is preparing to move forward
        solid("BALL", root, (0, -0.6, z), (0.82, 0.3, 0.54), WHITE)
        letter(root, "ひとやすみ", (0, -0.77, z), 0.11)
    elif kind == "MAP":  # N: the map that looked wrong shows a new path
        for i in range(3):
            solid("BOX", root, ((i - 1) * 0.23, -0.52, z + (0.07 if i == 1 else 0)),
                  (0.23, 0.04, 0.56), "#F6E7C1")
        tube(root, [(-0.28, -0.56, z - 0.18), (-0.1, -0.56, z + 0.02), (0.08, -0.56, z - 0.05),
                    (0.24, -0.56, z + 0.19)], 0.018, RED)
    elif kind == "MANYP":  # P: the village has too many Ps
        for i, (px, pz) in enumerate(((-0.24, 0.22), (0.05, 0.27), (0.27, 0.1), (-0.1, 0.02),
                                      (-0.27, -0.21), (0.07, -0.24), (0.26, -0.18))):
            letter(root, "P", (px, -0.52, z + pz), 0.2 + 0.03 * (i % 3), WHITE)
    elif kind in ("FREESEAT", "HUGSIGN"):  # T's secret plan, U's free hug shop
        solid("BOX", root, (0, -0.52, z), (0.76, 0.05, 0.46), WHITE)
        lines = ("今日は", "自由席") if kind == "FREESEAT" else ("ハグ", "無料")
        for i, text in enumerate(lines):
            letter(root, text, (0, -0.565, z + 0.09 - i * 0.2), 0.17, RED)
    elif kind == "BOUQUET":  # W remembers every flower on the way
        for fx, fz, colour in ((-0.2, 0.16, PINK), (0.02, 0.28, WHITE), (0.22, 0.14, GOLD)):
            tube(root, [(0, -0.55, z - 0.35), (fx, -0.55, z + fz)], 0.022, GREEN)
            solid("BALL", root, (fx, -0.57, z + fz), (0.2, 0.12, 0.2), colour)
        solid("BALL", root, (0, -0.57, z - 0.22), (0.18, 0.12, 0.1), RED)
    elif kind == "WHY":  # Y starts with a question
        letter(root, "?", (0, -0.53, z), 0.85, WHITE)
    elif kind == "ZZZ":  # Z: even bridges need a rest
        for i, size in enumerate((0.22, 0.32, 0.44)):
            letter(root, "z", (-0.24 + i * 0.22, -0.53, z - 0.24 + i * 0.22), size)
    elif kind == "NOTE":
        solid("BOX", root, (0, -0.51, z), (0.56, 0.04, 0.56), "#FFE66D", (0, -0.1, 0))
        for i in range(3):
            tube(root, [(-0.18, -0.545, z + 0.13 - i * 0.14), (0.18, -0.545, z + 0.13 - i * 0.14)], 0.016, DARK)


def letter(parent, text, loc, size, colour=DARK):
    curve = bpy.data.curves.new(f"Letter_{text}", "FONT")
    curve.body, curve.size = text, size
    curve.align_x, curve.align_y = "CENTER", "CENTER"
    curve.extrude, curve.bevel_depth = 0.025, 0.012
    curve.materials.append(material(colour, 0.8))
    obj = link(f"Letter_{text}", curve, parent, loc)
    obj.rotation_euler = (math.pi / 2, 0, 0)


# ------------------------------------------------------------------ BUILD
def default_look(name):
    _, _, e, m, a, f = CHARACTERS[name]
    return {"eyes": e, "mouth": m, "accessory": a, "face": f, "prop": DEFAULT_PROPS[name],
            "extra": DEFAULT_EXTRAS[name], "back": DEFAULT_BACKS[name], "turn": 0, "flip": False}


def looks():
    saved = json.loads(bpy.context.scene.get("pc_looks", "{}"))
    return {n: {**default_look(n), **saved.get(n, {})} for n in SHAPES}


def arranged(name, turn, flip):
    """Returns [(cube_index, column, row)] after flipping and turning."""
    cells = sorted(SHAPES[name], key=lambda c: (c[1], c[0]))
    pts = [(-x if flip else x, y) for x, y in cells]
    for _ in range(turn % 4):
        pts = [(-y, x) for x, y in pts]
    mx, my = min(p[0] for p in pts), min(p[1] for p in pts)
    return [(i, x - mx, y - my) for i, (x, y) in enumerate(pts)]


def colours_for(name, path):
    """Optional override: your characters.json, or {"F": "#hex", "X": ["#hex", x5]}."""
    colour = CHARACTERS[name][1]
    if path:
        try:
            with open(bpy.path.abspath(path), encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, list):
                data = {d["shape"]: d["color"] for d in data}
            new = data.get(name, colour)
            for c in ([new] * 5 if isinstance(new, str) else new[:5]):
                rgba(c)
            colour = new
        except Exception as err:
            print(f"Colour file not used for {name}:", err)
    return [colour] * 5 if isinstance(colour, str) else list(colour)


def clear():
    col = bpy.data.collections.get(COLLECTION)
    if not col:
        col = bpy.data.collections.new(COLLECTION)
        bpy.context.scene.collection.children.link(col)
    datas = [o.data for o in col.objects if o.data]
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.batch_remove([d for d in set(datas) if d.users == 0])
    col.hide_viewport = col.hide_render = False
    puzzle = bpy.data.collections.get("PentominoPuzzle")
    if puzzle:
        puzzle.hide_viewport = puzzle.hide_render = True
    for action in list(bpy.data.actions):
        if action.name.startswith("Spin_") and action.users == 0:
            bpy.data.actions.remove(action)
    for mat in list(bpy.data.materials):
        if mat.name.startswith("PC_") and mat.users == 0:
            bpy.data.materials.remove(mat)


def animate(obj, index, s):
    """One keyframe per frame: loops seamlessly and works across Blender versions."""
    if s.spin == "OFF":
        return
    frames = round(s.seconds * 24)
    for f in range(frames):
        t = f / frames - index * s.wave / 12
        if s.spin == "TURNTABLE":
            angle = math.tau * t
        else:  # PEEK: swings side to side, face stays visible
            angle = math.radians(50) * math.sin(math.tau * t)
        obj.rotation_euler = (0, 0, angle)
        obj.keyframe_insert("rotation_euler", index=2, frame=f + 1)


def build():
    s = bpy.context.scene.pento_chars
    clear()
    all_looks = looks()
    for index, name in enumerate(SHAPES):
        look = all_looks[name]
        cells = arranged(name, look["turn"], look["flip"])
        colours = colours_for(name, s.colour_file)
        width = max(c for _, c, _ in cells) + 1
        height = max(r for _, _, r in cells) + 1

        root = link(f"Char_{name}", None, None,
                    ((index % 4 - 1.5) * 7.0, 0, (2 - index // 4) * 7.0))
        spin = link(f"Spin_{name}", None, root)
        animate(spin, index, s)
        pos = {}
        for i, column, row in cells:
            x, z = column - width / 2 + 0.5, height - row - 0.5
            pos[(column, row)] = (x, z)
            cube = soft_cube(spin, (x, 0, z), 1 - s.gap, s.rounding, s.lumps, colours[i], s.roughness)
            cube.name = f"{name}_cube{i + 1}"

        # face goes on a cube with nothing above it, as high and central as possible
        free = [c for c in pos if (c[0], c[1] - 1) not in pos]
        head = min(free, key=lambda c: (c[1], abs(pos[c][0]), c[0]))
        if look["face"] != "AUTO":
            head = next((c, r) for i, c, r in cells if i == int(look["face"]) - 1)
        x, z = pos[head]
        eyes(spin, look["eyes"], x, z)
        mouth(spin, look["mouth"], x, z, s.mouth_size)
        accessory(spin, look["accessory"], x, z)
        if look["extra"] != look["accessory"]:
            accessory(spin, look["extra"], x, z)
        surprise(back_side(spin, x), look["back"], z)

        # the letter goes on the cube farthest from the face
        lx, lz = max(pos.values(), key=lambda q: (q[0] - x) ** 2 + (q[1] - z) ** 2)
        if s.letters in ("FRONT", "BOTH"):
            letter(spin, name, (lx - 0.2, -0.52, lz - 0.2), 0.4)
        if s.letters in ("BACK", "BOTH"):
            letter(back_side(spin, lx), name, (0, -0.52, lz), 0.75)
        prop(root, look["prop"], width / 2 + 0.75)

        label = bpy.data.curves.new(f"Name_{name}", "FONT")
        label.body, label.size, label.align_x = f"{name}  {CHARACTERS[name][0]}", 0.55, "CENTER"
        label.materials.append(material(DARK, 0.8))
        link(f"Name_{name}", label, root, (0, -0.5, -1.0)).rotation_euler = (math.pi / 2, 0, 0)
    stage()


def stage():
    solid("BOX", None, (0, 4.0, 7.5), (200, 0.1, 200), "#F3ECE0", rough=0.95)

    cam = bpy.data.cameras.new("PC_Camera")
    cam.type, cam.ortho_scale = "ORTHO", 30
    camera = link("PC_Camera", cam, None, (0, -40, 9))
    camera.rotation_euler = (math.radians(88), 0, 0)
    scene = bpy.context.scene
    scene.camera = camera
    s = scene.pento_chars
    if s.solo:  # close-up of the character chosen in the panel
        index = list(SHAPES).index(s.who)
        cam.ortho_scale = 9
        camera.location = ((index % 4 - 1.5) * 7.0, -40, (2 - index // 4) * 7.0 + 3.9)

    for name, energy, rot in (("Sun", 2.0, (50, 0, -35)), ("Fill", 0.6, (70, 0, 45))):
        sun = bpy.data.lights.new(f"PC_{name}", "SUN")
        sun.energy = energy
        sun.angle = math.radians(35)  # wide sun gives soft shadows
        sun.color = (1.0, 0.95, 0.9)
        link(f"PC_{name}", sun, None).rotation_euler = [math.radians(a) for a in rot]

    scene.render.engine = "CYCLES"
    moving = s.spin != "OFF"
    scene.cycles.samples = 32 if moving else 96
    side = 1080 if moving else 2000
    scene.render.resolution_x, scene.render.resolution_y = side, side
    scene.render.fps = 24
    scene.frame_start, scene.frame_end = 1, round(s.seconds * 24) if moving else 1
    scene.frame_set(1)
    scene.view_settings.view_transform = "Standard"
    if scene.world is None:
        scene.world = bpy.data.worlds.new("PC_World")
    if scene.world.node_tree is None:
        scene.world.use_nodes = True
    bg = next((n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (0.8, 0.8, 0.82, 1)
        bg.inputs["Strength"].default_value = 0.4


# ------------------------------------------------------------------ SOLUTIONS (pure Python)
def orientations(cells):
    """Every turn and flip, as sorted (column, row) offsets from the bounding box corner."""
    found = set()
    for flip in (1, -1):
        pts = [(x * flip, y) for x, y in cells]
        for _ in range(4):
            pts = [(-y, x) for x, y in pts]
            mx, my = min(x for x, y in pts), min(y for x, y in pts)
            found.add(tuple(sorted((x - mx, y - my) for x, y in pts)))
    return sorted(found)


def parse_csv(path):
    """Rows of (id, level, [(letter, orientation, x, y) x12]). Each entry is like F050010:
    letter, orientation number, column, 0, row, 0. The board is 6 wide and 10 tall, and
    the position is the piece's first square, reading row by row."""
    with open(path, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    out = []
    for row in rows:
        entries = re.findall(r"([FILNPTUVWXYZ])(\d\d)(\d)0(\d)0", row["Answer"])
        if len(entries) != 12:
            raise ValueError(f"Cannot read row {row['Group number']}")
        out.append((row["Group number"], int(row["Level"]),
                    [(k, int(o), int(x), int(y)) for k, o, x, y in entries]))
    return out


def anchored(cells):
    """Orientations measured from the first square in reading order."""
    shapes = []
    for shape in orientations(cells):
        ax, ay = min(shape, key=lambda c: (c[1], c[0]))
        shapes.append(tuple((x - ax, y - ay) for x, y in shape))
    return shapes


def fits(entries, domains, width=6, height=10):
    """All ways to fill the board with these anchors. Returns the shapes each key can take."""
    options = []
    for k, o, x, y in entries:
        masks = []
        for shape in domains[(k, o)]:
            if all(0 <= x + a < width and 0 <= y + b < height for a, b in shape):
                masks.append((sum(1 << ((y + b) * width + x + a) for a, b in shape), shape))
        options.append(((k, o), masks))
    options.sort(key=lambda item: len(item[1]))
    support = {key: set() for key, _ in options}
    chosen = []

    def step(i, used):
        if i == len(options):
            for (key, _), shape in zip(options, chosen):
                support[key].add(shape)
            return
        for mask, shape in options[i][1]:
            if not used & mask:
                chosen.append(shape)
                step(i + 1, used | mask)
                chosen.pop()

    step(0, 0)
    return support


def learn_shapes(rows):
    """Deduce which shape each (letter, orientation number) means."""
    domains = {(k, o): set(anchored(SHAPES[k])) for _, _, e in rows for k, o, _, _ in e}
    changed = True
    while changed:
        changed = False
        for ident, _, entries in rows:
            if all(len(domains[(k, o)]) == 1 for k, o, _, _ in entries):
                continue
            for key, shapes in fits(entries, domains).items():
                if not shapes:
                    raise ValueError(f"Row {ident} does not fit the board")
                if shapes != domains[key]:
                    domains[key], changed = shapes, True
    return domains


def decode(path):
    """Solutions turned to a 10 x 6 landscape board. Per piece: cell numbers row*10+column,
    with the face cube first and the letter cube last."""
    rows = parse_csv(path)
    domains = learn_shapes(rows)
    solutions = []
    for ident, level, entries in rows:
        pieces, used = [], set()
        for k, o, x, y in entries:
            if len(domains[(k, o)]) != 1:
                raise ValueError(f"Not enough data to tell what {k}{o:02d} looks like")
            shape = next(iter(domains[(k, o)]))
            # quarter turn (not a mirror): portrait 6 x 10 becomes landscape 10 x 6
            cells = sorted(((y + b, 5 - (x + a)) for a, b in shape), key=lambda c: (c[1], c[0]))
            used.update(cells)
            middle = sum(c for c, r in cells) / 5
            free = [c for c in cells if (c[0], c[1] - 1) not in cells]
            face = min(free, key=lambda c: (c[1], abs(c[0] - middle), c[0]))
            far = max(cells, key=lambda c: (c[0] - face[0]) ** 2 + (c[1] - face[1]) ** 2)
            order = [face] + [c for c in cells if c not in (face, far)] + [far]
            pieces.append({"id": k, "cells": [r * 10 + c for c, r in order]})
        if len(used) != 60:
            raise ValueError(f"Row {ident} overlaps")
        pieces.sort(key=lambda p: p["id"])
        solutions.append({"id": ident, "level": level, "pieces": pieces})
    return solutions


# ------------------------------------------------------------------ PUZZLE FROM CSV
PUZZLE = "PentominoPuzzle"
CACHE = {}


def load_solutions(s):
    path = bpy.path.abspath(s.csv_path)
    stamp = (path, os.path.getmtime(path))
    if stamp not in CACHE:
        CACHE.clear()
        CACHE[stamp] = decode(path)
    return CACHE[stamp]


@contextmanager
def into(collection_name):
    """Make link() put new objects in another collection."""
    global COLLECTION
    old, COLLECTION = COLLECTION, collection_name
    try:
        yield
    finally:
        COLLECTION = old


def empty_collection(name):
    col = bpy.data.collections.get(name)
    if not col:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    datas = [o.data for o in col.objects if o.data]
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.batch_remove([d for d in set(datas) if d.users == 0])
    return col


def make_parts(name, s):
    """Three reusable parts at the origin: cube_X, face_X, letter_X."""
    look = looks()[name]
    colour = colours_for(name, s.colour_file)[0]
    cube, face, tag = (link(f"{kind}_{name}", None, None) for kind in ("cube", "face", "letter"))
    soft_cube(cube, (0, 0, 0), 1 - s.gap, s.rounding, s.lumps, colour, s.roughness)
    eyes(face, look["eyes"], 0, 0)
    mouth(face, look["mouth"], 0, 0, s.mouth_size)
    letter(tag, name, (0, -0.52, 0), 0.55)
    return cube, face, tag


def copy_tree(source, parent_name):
    """A linked copy (shared mesh data) of a part and its children."""
    top = link(parent_name, None, None)
    for child in source.children:
        obj = link(child.name, child.data, top)
        obj.matrix_basis = child.matrix_basis.copy()
        for mod in child.modifiers:
            new = obj.modifiers.new(mod.name, mod.type)
            new.width, new.segments = mod.width, mod.segments
    return top


def cell_position(cell):
    row, column = divmod(cell, 10)
    return Vector((column - 4.5, 0, 2.5 - row))


def build_puzzle():
    """One solution, or an animation in which the cubes fly from each solution to the next."""
    s = bpy.context.scene.pento_chars
    solutions = load_solutions(s)
    first = min(s.solution, len(solutions)) - 1
    steps = solutions[first:first + s.steps]
    col = empty_collection(PUZZLE)
    with into(PUZZLE):
        movers = []
        for index, name in enumerate(SHAPES):
            cube, face, tag = make_parts(name, s)
            cubes = [cube] + [copy_tree(cube, f"cube_{name}") for _ in range(4)]
            movers.append(cubes)
            for n, solution in enumerate(steps):
                cells = solution["pieces"][sorted(SHAPES).index(name)]["cells"]
                for i, obj in enumerate(cubes):
                    obj.location = cell_position(cells[i])
                    if len(steps) > 1:
                        # hold one second, then travel for one second
                        start = n * 48 + 1
                        obj.keyframe_insert("location", frame=start)
                        obj.keyframe_insert("location", frame=start + 24)
                        if n < len(steps) - 1:
                            after = steps[n + 1]["pieces"][sorted(SHAPES).index(name)]["cells"]
                            mid = (obj.location + cell_position(after[i])) / 2
                            obj.location = mid + Vector((0, -1.2 - index * 0.35, 0))
                            obj.keyframe_insert("location", frame=start + 36)
            face.parent, tag.parent = cubes[0], cubes[4]

        cam = bpy.data.cameras.new("PZ_Camera")
        cam.type, cam.ortho_scale = "ORTHO", 12
        camera = link("PZ_Camera", cam, None, (0, -30, 0))
        camera.rotation_euler = (math.pi / 2, 0, 0)
        for name, energy, rot in (("Sun", 2.0, (50, 0, -35)), ("Fill", 0.6, (70, 0, 45))):
            sun = bpy.data.lights.new(f"PZ_{name}", "SUN")
            sun.energy, sun.angle = energy, math.radians(35)
            link(f"PZ_{name}", sun, None).rotation_euler = [math.radians(a) for a in rot]

    scene = bpy.context.scene
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = 1600, 1000
    scene.render.fps = 24
    scene.frame_start, scene.frame_end = 1, max(1, (len(steps) - 1) * 48 + 25 if len(steps) > 1 else 1)
    scene.frame_set(1)
    # keep the character line-up out of the picture
    characters = bpy.data.collections.get("PentominoCharacters")
    if characters:
        characters.hide_viewport = characters.hide_render = True
    col.hide_viewport = col.hide_render = False


def export_kit(folder):
    """kit.glb (36 named parts at the origin) plus solutions.json."""
    s = bpy.context.scene.pento_chars
    solutions = load_solutions(s)
    collections = [c for c in (bpy.data.collections.get("PentominoCharacters"),
                               bpy.data.collections.get(PUZZLE)) if c]
    visible = [(c, c.hide_viewport, c.hide_render) for c in collections]
    renamed = []
    keep = s.plaster
    s.plaster = 0.0  # plain colours survive glTF
    temp = "PentominoKit"
    col = empty_collection(temp)
    try:
        with into(temp):
            roots = []
            for name in SHAPES:
                for kind, part in zip(("cube", "face", "letter"), make_parts(name, s)):
                    wanted = f"{kind}_{name}"
                    if part.name != wanted:
                        other = bpy.data.objects[wanted]
                        other.name = wanted + "_held"
                        renamed.append((other, wanted))
                        part.name = wanted
                    roots.append(part)
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        baked = []
        for obj in list(col.objects):
            if obj in roots:
                continue
            mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graph))
            copy = bpy.data.objects.new("mesh", mesh)
            col.objects.link(copy)
            copy.parent, copy.matrix_basis = obj.parent, obj.matrix_world.copy()
            baked.append(copy)
        for obj in bpy.context.selected_objects:
            obj.select_set(False)
        for obj in roots + baked:
            obj.select_set(True)
        bpy.ops.export_scene.gltf(filepath=f"{folder}/kit.glb", export_format="GLB",
                                  use_selection=True, export_animations=False)
    finally:
        empty_collection(temp)
        bpy.data.collections.remove(col)
        s.plaster = keep
        for obj, name in renamed:
            obj.name = name
        for c, in_viewport, in_render in visible:
            c.hide_viewport, c.hide_render = in_viewport, in_render
    with open(f"{folder}/solutions.json", "w", encoding="utf-8") as fh:
        json.dump({"width": 10, "height": 6, "solutions": solutions}, fh, separators=(",", ":"))


class PC_OT_puzzle(bpy.types.Operator):
    bl_idname = "pento_chars.puzzle"
    bl_label = "Build puzzle / animation"

    def execute(self, context):
        try:
            build_puzzle()
        except (OSError, ValueError, KeyError) as err:
            self.report({"ERROR"}, f"Solutions CSV: {err}")
            return {"CANCELLED"}
        return {"FINISHED"}


class PC_OT_kit(bpy.types.Operator):
    bl_idname = "pento_chars.kit"
    bl_label = "Export kit + solutions"

    def execute(self, context):
        s = context.scene.pento_chars
        if s.export_dir.startswith("//") and not bpy.data.filepath:
            self.report({"ERROR"}, "Save the .blend first, or choose an export folder")
            return {"CANCELLED"}
        folder = bpy.path.abspath(s.export_dir).rstrip("/\\")
        os.makedirs(folder, exist_ok=True)
        try:
            export_kit(folder)
        except (OSError, ValueError, KeyError) as err:
            self.report({"ERROR"}, f"Export failed: {err}")
            return {"CANCELLED"}
        self.report({"INFO"}, f"Saved kit.glb and solutions.json to {folder}")
        return {"FINISHED"}


# ------------------------------------------------------------------ UI
LOADING = False
LOOK_KEYS = ("eyes", "mouth", "accessory", "extra", "back", "prop", "face", "turn", "flip")


def enum(names):
    return [(n, n.title(), "") for n in names]


def on_pick(s, context):
    global LOADING
    LOADING = True
    for key, value in looks()[s.who].items():
        setattr(s, key, value)
    LOADING = False
    if s.solo:
        build()


def on_look(s, context):
    if LOADING:
        return
    saved = json.loads(context.scene.get("pc_looks", "{}"))
    saved[s.who] = {k: getattr(s, k) for k in LOOK_KEYS}
    context.scene["pc_looks"] = json.dumps(saved)
    build()


def on_style(s, context):
    build()


class PCSettings(bpy.types.PropertyGroup):
    who: bpy.props.EnumProperty(name="Character", update=on_pick,
                                items=[(n, f"{n}  {CHARACTERS[n][0]}", "") for n in SHAPES])
    eyes: bpy.props.EnumProperty(name="Eyes", items=enum(EYES), update=on_look)
    mouth: bpy.props.EnumProperty(name="Mouth", items=enum(MOUTHS), update=on_look)
    accessory: bpy.props.EnumProperty(name="Accessory", items=enum(ACCESSORIES), update=on_look)
    extra: bpy.props.EnumProperty(name="Second accessory", items=enum(ACCESSORIES), update=on_look)
    back: bpy.props.EnumProperty(name="Back surprise", items=enum(BACKS), update=on_look)
    prop: bpy.props.EnumProperty(name="Prop", items=enum(PROPS), update=on_look)
    face: bpy.props.EnumProperty(name="Face cube", items=enum(FACES), update=on_look)
    turn: bpy.props.IntProperty(name="Quarter turns", min=0, max=3, update=on_look)
    flip: bpy.props.BoolProperty(name="Flip", update=on_look)
    gap: bpy.props.FloatProperty(name="Cube gap", default=0.04, min=0, max=0.2, update=on_style)
    rounding: bpy.props.FloatProperty(name="Rounding", default=0.15, min=0.02, max=0.3, update=on_style)
    roughness: bpy.props.FloatProperty(name="Roughness", default=0.9, min=0.3, max=1, update=on_style)
    plaster: bpy.props.FloatProperty(name="Plaster texture", default=1.0, min=0, max=2, update=on_style)
    lumps: bpy.props.FloatProperty(name="Handmade unevenness", default=0.012, min=0, max=0.04, update=on_style)
    mouth_size: bpy.props.FloatProperty(name="Mouth size", default=1.1, min=0.6, max=1.6, update=on_style)
    spin: bpy.props.EnumProperty(name="Spin", items=enum(["TURNTABLE", "PEEK", "OFF"]), update=on_style)
    seconds: bpy.props.FloatProperty(name="Loop seconds", default=8, min=2, max=30, update=on_style)
    wave: bpy.props.FloatProperty(name="Wave delay", default=0.0, min=0, max=1, update=on_style)
    solo: bpy.props.BoolProperty(name="Close-up of selected", update=on_style)
    letters: bpy.props.EnumProperty(name="Letters", items=enum(["BOTH", "FRONT", "BACK", "OFF"]), update=on_style)
    export_dir: bpy.props.StringProperty(name="Export folder", subtype="DIR_PATH", default="//models/")
    csv_path: bpy.props.StringProperty(name="Solutions CSV", subtype="FILE_PATH", default="//solutions.csv")
    solution: bpy.props.IntProperty(name="Solution", default=1, min=1)
    steps: bpy.props.IntProperty(name="Solutions in animation", default=1, min=1, max=30)
    colour_file: bpy.props.StringProperty(name="Colour JSON", subtype="FILE_PATH", update=on_style)


class PC_OT_random(bpy.types.Operator):
    bl_idname = "pento_chars.randomise"
    bl_label = "Randomise"
    everyone: bpy.props.BoolProperty()

    def execute(self, context):
        s = context.scene.pento_chars
        saved = json.loads(context.scene.get("pc_looks", "{}"))
        for name in (SHAPES if self.everyone else [s.who]):
            saved[name] = {**looks()[name], "eyes": random.choice(EYES),
                           "mouth": random.choice(MOUTHS), "accessory": random.choice(ACCESSORIES),
                           "prop": random.choice(PROPS),
                           "extra": random.choice(ACCESSORIES), "back": random.choice(BACKS)}
        context.scene["pc_looks"] = json.dumps(saved)
        on_pick(s, context)
        build()
        return {"FINISHED"}


class PC_OT_reset(bpy.types.Operator):
    bl_idname = "pento_chars.reset"
    bl_label = "Restore personalities"

    def execute(self, context):
        context.scene["pc_looks"] = "{}"
        on_pick(context.scene.pento_chars, context)
        build()
        return {"FINISHED"}


def under(obj, ancestor):
    while obj:
        if obj == ancestor:
            return True
        obj = obj.parent
    return False


def export_character(name, folder):
    """Save one character at the origin as <name>.glb, with nodes body, rotor and prop."""
    col = bpy.data.collections[COLLECTION]
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    root = col.objects[f"Char_{name}"]
    spin = next(o for o in root.children if o.name.startswith("Spin_"))
    rotor = next((o for o in col.objects if o.name.startswith("Spin_rotor") and under(o, root)), None)
    to_root = root.matrix_world.inverted()

    sources = [o for o in col.objects
               if under(o, root) and o.type in {"MESH", "CURVE", "FONT"}
               and not o.name.startswith("Name_")]
    temps, groups = [], {}

    def group(key, matrix):
        if key not in groups:
            empty = bpy.data.objects.new(key, None)
            col.objects.link(empty)
            empty.matrix_world = matrix
            groups[key] = (empty, matrix)
            temps.append(empty)
        return groups[key]

    for obj in sources:
        rel = to_root @ obj.matrix_world
        if rotor and under(obj, rotor):
            parent, base = group("rotor", to_root @ rotor.matrix_world)
        else:
            parent, base = group("body" if under(obj, spin) else "prop", root.matrix_world @ to_root)
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graph))
        copy = bpy.data.objects.new(f"part_{name}", mesh)
        col.objects.link(copy)
        copy.parent = parent
        copy.matrix_basis = base.inverted() @ rel
        temps.append(copy)

    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    for obj in temps:
        obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=f"{folder}/{name}.glb", export_format="GLB",
                              use_selection=True, export_animations=False)
    meshes = [o.data for o in temps if o.data]
    for obj in temps:
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.batch_remove(meshes)


# a solved 6 x 10 board, top row first
BOARD = ["PPIIIIINNN", "PPPZZXNNWW", "TTTZXXXWWL", "VTZZFXUWUL", "VTFFFYUUUL", "VVVFYYYYLL"]


def export_puzzle(folder):
    """Save puzzle.glb: 12 pieces in board positions with only a face and a letter."""
    col = bpy.data.collections[COLLECTION]
    s = bpy.context.scene.pento_chars
    all_looks = looks()
    before = set(col.objects)
    pieces = {}
    for name in SHAPES:
        piece = link(f"piece_{name}", None, None)
        pieces[name] = piece
        cells = [(c, r) for r, row in enumerate(BOARD) for c, ch in enumerate(row) if ch == name]
        pos = {(c, r): (c - 4.5, 2.5 - r) for c, r in cells}
        colours = colours_for(name, s.colour_file)
        for i, (x, z) in enumerate(pos.values()):
            soft_cube(piece, (x, 0, z), 1 - s.gap, s.rounding, s.lumps, colours[i], s.roughness)
        # cubes are placed, never rotated, so every face stays upright
        free = [c for c in cells if (c[0], c[1] - 1) not in pos]
        middle = sum(c for c, r in cells) / 5
        head = min(free, key=lambda c: (c[1], abs(c[0] - middle)))
        x, z = pos[head]
        eyes(piece, all_looks[name]["eyes"], x, z)
        mouth(piece, all_looks[name]["mouth"], x, z, s.mouth_size)
        lx, lz = max(pos.values(), key=lambda q: (q[0] - x) ** 2 + (q[1] - z) ** 2)
        letter(piece, name, (lx, -0.52, lz), 0.55)

    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    created = [o for o in col.objects if o not in before]
    temps, keep = [], []
    for obj in created:
        if obj in pieces.values():
            keep.append(obj)
            continue
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graph))
        copy = bpy.data.objects.new("part", mesh)
        col.objects.link(copy)
        copy.parent = obj.parent
        copy.matrix_basis = obj.matrix_world.copy()
        temps.append(copy)

    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    for obj in keep + temps:
        obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=f"{folder}/puzzle.glb", export_format="GLB",
                              use_selection=True, export_animations=False)
    everything = created + temps
    datas = {o.data for o in everything if o.data}
    for obj in everything:
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.batch_remove([d for d in datas if d.users == 0])


class PC_OT_export(bpy.types.Operator):
    bl_idname = "pento_chars.export"
    bl_label = "Export GLB files"

    def execute(self, context):
        s = context.scene.pento_chars
        if s.export_dir.startswith("//") and not bpy.data.filepath:
            self.report({"ERROR"}, "Save the .blend first, or choose an export folder")
            return {"CANCELLED"}
        folder = bpy.path.abspath(s.export_dir).rstrip("/\\")
        os.makedirs(folder, exist_ok=True)
        keep = (s.spin, s.plaster)
        # rebuild still and with plain materials: procedural textures do not survive glTF
        s.spin, s.plaster = "OFF", 0.0
        try:
            for name in SHAPES:
                export_character(name, folder)
            export_puzzle(folder)
        finally:
            s.spin, s.plaster = keep
        self.report({"INFO"}, f"Saved 12 characters and puzzle.glb to {folder}")
        return {"FINISHED"}


class PC_PT_panel(bpy.types.Panel):
    bl_label = "Character Generator"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Characters"

    def draw(self, context):
        layout = self.layout
        s = context.scene.pento_chars
        for key in ("who", *LOOK_KEYS):
            layout.prop(s, key)
        layout.operator("pento_chars.randomise", text="Randomise this one").everyone = False
        layout.operator("pento_chars.randomise", text="Randomise everyone").everyone = True
        layout.operator("pento_chars.reset")
        layout.separator()
        layout.prop(s, "export_dir")
        layout.operator("pento_chars.export")
        layout.separator()
        for key in ("csv_path", "solution", "steps"):
            layout.prop(s, key)
        layout.operator("pento_chars.puzzle")
        layout.operator("pento_chars.kit")
        layout.separator()
        for key in ("gap", "rounding", "roughness", "plaster", "lumps", "mouth_size", "colour_file", "spin", "seconds", "wave", "solo", "letters"):
            layout.prop(s, key)


CLASSES = (PCSettings, PC_OT_random, PC_OT_reset, PC_OT_export, PC_OT_puzzle, PC_OT_kit, PC_PT_panel)


def register():
    if hasattr(bpy.types.Scene, "pento_chars"):
        del bpy.types.Scene.pento_chars
    for cls in CLASSES:
        old = getattr(bpy.types, cls.__name__, None)
        if old:
            try:
                bpy.utils.unregister_class(old)
            except RuntimeError:
                pass
        bpy.utils.register_class(cls)
    bpy.types.Scene.pento_chars = bpy.props.PointerProperty(type=PCSettings)


if __name__ == "__main__":
    register()
    on_pick(bpy.context.scene.pento_chars, bpy.context)
    build()