"""
Cute Monster Generator for Blender (written for 4.2 LTS and newer)

How to use
  1. Scripting workspace > Text Editor > Open this file > Run Script.
  2. In the 3D Viewport press N and open the "Monsters" tab.
  3. Generate until you like one, then press "Save Asset".

Each monster gets its own scene. Generating again with the same name
rebuilds that scene, so save (or rename) monsters you want to keep.
"""
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

# ---------------- Colour themes (edit or add your own) ----------------
THEMES = {
    "COTTON": {"label": "Cotton Candy", "body": ["#F7A8C4", "#A8D8F0", "#CDB4F0"],
               "accent": ["#FFE27A", "#FF7FA8", "#8FE3D0"], "bg": "#FBE9F0"},
    "FOREST": {"label": "Forest", "body": ["#8DB580", "#C9B37E", "#5F9C8A"],
               "accent": ["#E8734A", "#F2D16B", "#8C5E45"], "bg": "#E9EEDC"},
    "SUNSET": {"label": "Sunset", "body": ["#FF9B71", "#FFC15E", "#E86A7A"],
               "accent": ["#7D5BA6", "#FFF0C2", "#D1495B"], "bg": "#FFE8D6"},
    "OCEAN":  {"label": "Ocean", "body": ["#4FB0C6", "#7FD1C1", "#6C8CD5"],
               "accent": ["#FF8A80", "#FFF3B0", "#2E5E8C"], "bg": "#DDF1F5"},
    "OAT":    {"label": "Oat Milk", "body": ["#E8DCC8", "#CBB29A", "#D9C3B0"],
               "accent": ["#A9704C", "#7C8C6E", "#C8694F"], "bg": "#F4EFE6"},
    "POP":    {"label": "Tokyo Pop", "body": ["#264653","#2a9d8f","#e9c46a","#f4a261","#e76f51"],
               "accent": ["#001219","#005f73","#0a9396","#94d2bd","#e9d8a6","#ee9b00","#ca6702","#bb3e03","#ae2012","#9b2226"], "bg": "#001219"},
}


def rgb(hex_code):
    """Hex colour to the linear RGBA that Blender expects."""
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    h = hex_code.lstrip("#")
    return tuple(lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)


# ---------------- Materials ----------------
def material(name, color, style="SMOOTH", rough=0.5):
    mat = bpy.data.materials.new(name)
    if not mat.node_tree:
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    col = rgb(color)
    bsdf.inputs["Base Color"].default_value = col
    bsdf.inputs["Roughness"].default_value = rough
    if style == "SMOOTH":
        return mat

    coords = nt.nodes.new("ShaderNodeTexCoord")
    bump = nt.nodes.new("ShaderNodeBump")
    if style == "YARN":
        tex = nt.nodes.new("ShaderNodeTexWave")
        tex.bands_direction = "DIAGONAL"
        tex.inputs["Scale"].default_value = 5.0
        tex.inputs["Distortion"].default_value = 2.5
        tex.inputs["Detail"].default_value = 3.0
        fac, strength, distance, dark = tex.outputs[1], 0.9, 0.08, 0.6
        if "Sheen Weight" in bsdf.inputs:
            bsdf.inputs["Sheen Weight"].default_value = 0.4
    else:  # PLASTER
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 7.0
        tex.inputs["Detail"].default_value = 8.0
        fac, strength, distance, dark = tex.outputs[0], 0.6, 0.12, 0.85

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = tuple(c * dark for c in col[:3]) + (1,)
    ramp.color_ramp.elements[1].color = col
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = distance
    bsdf.inputs["Roughness"].default_value = 0.9
    nt.links.new(coords.outputs["Object"], tex.inputs["Vector"])
    nt.links.new(fac, ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bsdf.inputs["Base Color"])
    nt.links.new(fac, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


# ---------------- Mesh helpers ----------------
def add(col, name, data, mat=None, loc=(0, 0, 0), rot=None):
    ob = bpy.data.objects.new(name, data)
    if mat:
        data.materials.append(mat)
    ob.location = loc
    if rot:
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = rot
    col.objects.link(ob)
    return ob


def bm_mesh(name, bm, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = smooth
    return me


def ball(col, name, loc, size, mat, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    return add(col, name, bm_mesh(name, bm), mat, loc, rot)


def cone(col, name, loc, r1, r2, depth, mat, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=32,
                          radius1=r1, radius2=r2, depth=depth)
    return add(col, name, bm_mesh(name, bm, smooth=False), mat, loc, rot)


def tube(col, name, points, radius, mat):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.use_fill_caps = True
    spline = cu.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, co in zip(spline.points, points):
        point.co = (*co, 1)
    return add(col, name, cu, mat)


def tilt(angle, axis="Y"):
    return Matrix.Rotation(angle, 3, axis).to_quaternion()


# ---------------- Body ----------------
def lathe(bm, profile, segments=16):
    """Spin a list of (radius, height) points into a low-poly cage."""
    rings = [[bm.verts.new((r * math.cos(t), r * math.sin(t), z))
              for t in (i * math.tau / segments for i in range(segments))]
             for r, z in profile]
    for low, high in zip(rings, rings[1:]):
        for i in range(segments):
            j = (i + 1) % segments
            bm.faces.new((low[i], low[j], high[j], high[i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0001)


def torus(bm, major, minor, cz, segments=20, sides=12):
    """Upright ring facing the camera."""
    rings = []
    for i in range(segments):
        a = i * math.tau / segments
        ring = []
        for j in range(sides):
            b = j * math.tau / sides
            d = major + minor * math.cos(b)
            ring.append(bm.verts.new(
                (d * math.cos(a), minor * math.sin(b), cz + d * math.sin(a))))
        rings.append(ring)
    for i in range(segments):
        for j in range(sides):
            u, v = (i + 1) % segments, (j + 1) % sides
            bm.faces.new((rings[i][j], rings[u][j], rings[u][v], rings[i][v]))


# name: (profile, eye height, mouth height, cheek height)
PROFILES = {
    "CYLINDER": ([(0, 0), (.85, 0), (.95, .12), (.95, .7), (.95, 1.3),
                  (.95, 1.85), (.75, 2.02), (0, 2.08)], 1.25, .8, .9),
    "CONE": ([(0, 0), (1.05, 0), (1.15, .15), (1.0, .7), (.84, 1.25),
              (.68, 1.75), (.5, 2.12), (0, 2.3)], 1.2, .75, .85),
    "MUSHROOM": ([(0, 0), (.8, 0), (.92, .12), (.87, .65), (.84, 1.15),
                  (.86, 1.4), (1.4, 1.38), (1.48, 1.55), (1.1, 2.05),
                  (0, 2.3)], .88, .57, .64),
}


def make_body(col, rng, mat, cap_mat, s):
    shape = s.shape
    if shape == "RANDOM":
        shape = rng.choice(["CUBE", "CYLINDER", "CONE", "TORUS", "MUSHROOM"])
    bm = bmesh.new()
    if shape == "CUBE":
        bmesh.ops.create_cube(bm, size=2)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2,
                                  use_grid_fill=True)
        bmesh.ops.scale(bm, vec=(1.0, 0.85, 0.95), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(0, 0, 0.95), verts=bm.verts)
        face = (1.2, 0.8, 0.88)
    elif shape == "TORUS":
        torus(bm, 0.77, 0.5, 1.27)
        face = (2.19, 1.89, 1.93)
    else:
        profile, *face = PROFILES[shape]
        lathe(bm, profile)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bm_mesh("Body", bm, smooth=not s.faceted)
    body = add(col, shape.title() + "Body", me, mat)
    if shape == "MUSHROOM":
        me.materials.append(cap_mat)
        for poly in me.polygons:
            poly.material_index = int(poly.center.z > 1.36)

    # ----- Live modifier stack: every step stays editable -----
    amount = s.randomness

    def mod(name, kind, **values):
        m = body.modifiers.new(name, kind)
        for key, value in values.items():
            setattr(m, key, value)
        return m

    mod("Smooth", "SUBSURF", levels=3, render_levels=3)
    if shape in {"CUBE", "CYLINDER", "CONE"}:
        mod("Puff", "CAST", factor=rng.uniform(0, 0.4) * amount)
    soft = 0.35 if shape == "TORUS" else 1.0  # rings distort easily
    for name, method, key, value in (
            ("Taper", "TAPER", "factor", rng.uniform(-0.3, 0.1) * amount * soft),
            ("Twist", "TWIST", "angle",
             s.twist + rng.uniform(-0.5, 0.5) * amount * soft),
            ("Stretch", "STRETCH", "factor",
             s.stretch + rng.uniform(-0.12, 0.15) * amount * soft)):
        mod(name, "SIMPLE_DEFORM", deform_method=method, deform_axis="Z",
            **{key: value})

    # The empty slides the noise pattern, so every seed has different lumps
    mover = add(col, "LumpControl", None,
                loc=[rng.uniform(-5, 5) for _ in range(3)])
    mover.empty_display_size = 0.2
    tex = bpy.data.textures.new("Lumps", "CLOUDS")
    tex.noise_scale = rng.uniform(0.5, 0.9)
    mod("Lumpy", "DISPLACE", texture=tex, mid_level=0.5,
        strength=s.lumpy * 0.35 + rng.uniform(0.02, 0.12) * amount,
        texture_coords="OBJECT", texture_coords_object=mover)
    if s.faceted:
        mod("Faceted", "DECIMATE", ratio=0.04)

    # Measure the modified shape so the face sits on the real surface
    result = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    low = min(v.co.z for v in result.vertices)
    top_z = max(v.co.z for v in result.vertices)
    body.location.z = -low
    verts = [v.co + Vector((0, 0, -low)) for v in result.vertices]
    tree = BVHTree.FromPolygons(verts, [list(f.vertices) for f in result.polygons])
    # Scale face heights to follow any stretching
    rest = [v.co.z for v in me.vertices]
    k = (top_z - low) / (max(rest) - min(rest))
    width = max(v.x for v in verts)
    return tree, width, top_z - low, [z * k for z in face]


def front(tree, x, z, lift=0.0):
    """Point and normal on the front (-Y side) of the body."""
    hit, normal, _, _ = tree.ray_cast(Vector((x, -10, z)), Vector((0, 1, 0)))
    if hit is None:
        hit, normal, _, _ = tree.find_nearest(Vector((x, -1, z)))
    return hit + normal * lift, normal


def top(tree, x):
    hit = tree.ray_cast(Vector((x, 0, 10)), Vector((0, 0, -1)))[0]
    return hit if hit else Vector((x, 0, 1.8))


# ---------------- Face ----------------
def eyelid(col, centre, rot, r, side, cut, slant, mat, line):
    """A cap over the top of the eye, with a dark edge along it."""
    size = Vector((r * 1.12, r * 0.86, r * 1.12))
    k = slant * side
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=1)
    bmesh.ops.bisect_plane(
        bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
        plane_co=(0, 0, cut), plane_no=(-k, 0, 1), clear_inner=True)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    add(col, "Eyelid", bm_mesh("Eyelid", bm), mat, centre, rot)
    pts = []
    for i in range(41):
        x = i / 20 - 1
        z = cut + k * x
        if x * x + z * z <= 1:
            y = -math.sqrt(1 - x * x - z * z)
            pts.append((x * size.x, y * size.y, z * size.z))
    edge = tube(col, "LidLine", pts, r * 0.07, line)
    edge.location = centre
    edge.rotation_mode = "QUATERNION"
    edge.rotation_quaternion = rot


def make_eyes(col, rng, tree, z, count, mood, sizing, pupil, lid_mat):
    white = material("EyeWhite", "#FFFFFF", rough=0.2)
    black = material("Pupil", "#15121A", rough=0.08)
    if count == 2:
        base = rng.uniform(0.2, 0.25)
        spots = [(-0.37, z, -1), (0.37, z, 1)]
    else:
        base = 0.18
        spots = [(-0.47, z - 0.03, -1), (0, z + 0.16, 0), (0.47, z - 0.03, 1)]
    radii = [base] * count
    if sizing == "UNEVEN":
        big, small = rng.sample(range(count), 2)
        radii[big], radii[small] = base * 1.35, base * 0.78
    pf = {"TINY": 0.36, "NORMAL": 0.62, "HUGE": 0.82}[pupil]
    wink = rng.choice([0, count - 1]) if mood == "WINK" else None
    look = rng.uniform(-0.15, 0.15)

    for i, ((x, ez, side), r) in enumerate(zip(spots, radii)):
        ez += max(0, r - base)  # lift big eyes clear of the mouth
        if i == wink:  # happy closed eye
            pts = [front(tree, x + u * r, ez + r * 0.4 * (1 - u * u), 0.035)[0]
                   for u in (j / 8 - 1 for j in range(17))]
            tube(col, "Wink", pts, 0.035, black)
            continue
        pos, n = front(tree, x, ez)
        rot = n.to_track_quat("-Y", "Z")
        centre = pos + n * r * 0.15
        ball(col, "Eye", centre, (r, r * 0.55, r), white, rot)
        offset = Vector((look * r * (1 - pf / 2), -r * 0.45, 0))
        ball(col, "Pupil", centre + rot @ offset,
             (r * pf, r * 0.22, r * pf * 1.05), black, rot)
        k = pf / 0.62
        for dx, dz, s in ((-0.22, 0.26, 0.17), (0.2, -0.16, 0.08)):
            spark = offset + Vector((dx * r * k, -r * 0.21, dz * r * k))
            ball(col, "Sparkle", centre + rot @ spark,
                 (r * s * k, r * s * k * 0.5, r * s * k), white, rot)
        if mood == "SLEEPY":
            eyelid(col, centre, rot, r, side, 0.05, -0.1, lid_mat, black)
        elif mood == "ANGRY":
            eyelid(col, centre, rot, r, side, 0.38 if side else 0.3,
                   0.45, lid_mat, black)


def patch(col, name, tree, zm, w, h, lift, mat, cx=0.0):
    """Half-round shape (mouth, tongue, round tooth) wrapped on the body."""
    cols, rows = 20, 8
    verts, faces = [], []
    for i in range(cols + 1):
        u = -1 + 2 * i / cols
        drop = h * math.sqrt(max(0.0, 1 - u * u))
        for j in range(rows + 1):
            point = front(tree, cx + u * w, zm - drop * j / rows, lift)[0]
            verts.append(point)
    for i in range(cols):
        for j in range(rows):
            a = i * (rows + 1) + j
            b = a + rows + 1
            faces.append((a, a + 1, b + 1, b))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    add(col, name, me, mat)


def make_mouth(col, rng, tree, zm, kind):
    dark = material("Mouth", "#3A1520", rough=0.6)
    w = rng.uniform(0.18, 0.3)
    if kind == "SMILE":
        pts = [front(tree, u * w, zm - 0.1 * (1 - u * u), 0.02)[0]
               for u in (i / 8 - 1 for i in range(17))]
        tube(col, "Smile", pts, 0.025, dark)
    elif kind != "NONE":
        if kind != "OPEN":
            w = max(w, 0.26)  # room for teeth
        h = w * 0.95
        patch(col, "Mouth", tree, zm, w, h, 0.015, dark)
        patch(col, "Tongue", tree, zm - h * 0.62, w * 0.5, h * 0.32, 0.028,
              material("Tongue", "#F27C8D"))
    if kind in {"POINTY", "ROUND"}:
        ivory = material("Tooth", "#FFFDF2", rough=0.3)
        n = rng.choice([2, 3, 4] if kind == "ROUND" else [2, 4, 5])
        half = w * 0.7 / n  # half the width of one tooth
        for i in range(n):
            x = (i - (n - 1) / 2) * half * 2
            if kind == "ROUND":
                patch(col, "RoundTooth", tree, zm - 0.005, half * 0.92,
                      half * 1.25, 0.045, ivory, cx=x)
            else:
                size = half * (0.6 if n == 2 else 0.95)
                if n == 2:  # two wide-set fangs
                    x = (i * 2 - 1) * w * 0.55
                pos = front(tree, x, zm - size, 0.035)[0]
                cone(col, "PointyTooth", pos, size, 0.004, size * 2.2, ivory,
                     tilt(math.pi, "X"))


def make_extras(col, rng, tree, width, cheek_z, body_mat, accent_mat):
    blush = material("Blush", "#FF7F9B", rough=0.8)
    for side in (-1, 1):
        pos, n = front(tree, side * 0.55, cheek_z, 0.005)
        ball(col, "Cheek", pos, (0.12, 0.02, 0.07), blush,
             n.to_track_quat("-Y", "Z"))
        ball(col, "Foot", (side * width * 0.45, -0.65, 0.11),
             (0.24, 0.34, 0.13), body_mat)
    kind = rng.choice(["NONE", "EARS", "HORNS"])
    for side in (-1, 1):
        base = top(tree, side * 0.62)
        if kind == "EARS":
            ball(col, "Ear", base + Vector((side * 0.04, 0, 0.1)),
                 (0.2, 0.13, 0.3), body_mat, tilt(side * 0.45))
        elif kind == "HORNS":
            cone(col, "Horn", base + Vector((side * 0.03, 0, 0.12)),
                 0.14, 0.02, 0.36, accent_mat, tilt(side * 0.4))


# ---------------- Accessories ----------------
def make_accessory(col, rng, tree, width, kind, m1, m2):
    crown = top(tree, 0)
    if kind == "PARTY":
        rot = tilt(0.2)
        base = crown + Vector((0, 0, -0.06))
        cone(col, "PartyHat", base + rot @ Vector((0, 0, 0.35)),
             0.36, 0.01, 0.7, m1, rot)
        ball(col, "Pompom", base + rot @ Vector((0, 0, 0.72)), (0.11,) * 3, m2)
    elif kind == "TOPHAT":
        rot = tilt(-0.18)
        base = crown + Vector((0, 0, -0.03))
        for name, z, r, d, m in (("Brim", 0.02, 0.48, 0.07, m1),
                                 ("Crown", 0.29, 0.3, 0.5, m1),
                                 ("Band", 0.13, 0.31, 0.12, m2)):
            cone(col, name, base + rot @ Vector((0, 0, z)), r, r, d, m, rot)
    elif kind == "RIBBON":
        p = top(tree, 0.42) + Vector((0, -0.12, 0.12))
        for side in (-1, 1):
            cone(col, "Bow", p + Vector((side * 0.2, 0, side * 0.04)),
                 0.03, 0.18, 0.36, m1, tilt(side * math.pi / 2))
        ball(col, "Knot", p, (0.1,) * 3, m2)
    elif kind == "CANDY":
        x = width + 0.25
        cone(col, "Stick", (x, -0.3, 0.55), 0.035, 0.035, 1.1,
             material("Stick", "#FFF8EC"))
        ball(col, "Lolly", (x, -0.3, 1.3), (0.32, 0.12, 0.32), m1)
        swirl = [(x + math.cos(t) * t * 0.022, -0.43,
                  1.3 + math.sin(t) * t * 0.022)
                 for t in (i * 0.25 for i in range(48))]
        tube(col, "Swirl", swirl, 0.025, m2)
        for i in range(3):
            c = Vector((-width - rng.uniform(0.05, 0.45), -0.9 + i * 0.45, 0.11))
            m = m1 if i % 2 else m2
            ball(col, "Sweet", c, (0.16, 0.11, 0.11), m)
            for side in (-1, 1):
                cone(col, "Wrapper", c + Vector((side * 0.21, 0, 0)),
                     0.01, 0.1, 0.13, m, tilt(side * math.pi / 2))


# ---------------- Stage: backdrop, lights, camera, name ----------------
def make_stage(scene, col, name, theme, height):
    profile = [(-14, 0), (2.5, 0)]
    profile += [(2.5 + 2 * math.sin(a), 2 - 2 * math.cos(a))
                for a in (i * math.pi / 24 for i in range(1, 13))]
    profile.append((4.5, 12))
    verts = [(x, y, z - 0.01) for y, z in profile for x in (-12, 12)]
    faces = [(i, i + 1, i + 3, i + 2) for i in range(0, len(verts) - 2, 2)]
    me = bpy.data.meshes.new("Backdrop")
    me.from_pydata(verts, [], faces)
    for poly in me.polygons:
        poly.use_smooth = True
    add(col, "Backdrop", me, material("Backdrop", theme["bg"], rough=0.9))

    text = bpy.data.curves.new("NameText", "FONT")
    text.body, text.size, text.align_x = name, 0.34, "CENTER"
    text.extrude, text.bevel_depth = 0.035, 0.006
    add(col, "NameLabel", text, material("Label", "#4A3B52"),
        (0, -1.9, 0.02), tilt(math.pi / 2, "X"))

    target = Vector((0, 0, 1.15))
    for lname, pos, power, size in (("Key", (-4, -4, 5), 260, 3),
                                    ("Fill", (4, -3, 2), 70, 4),
                                    ("Rim", (2, 1.5, 4), 100, 2)):
        light = bpy.data.lights.new(lname, "AREA")
        light.energy, light.size = power, size
        add(col, lname, light, loc=pos,
            rot=(target - Vector(pos)).to_track_quat("-Z", "Y"))

    cam = bpy.data.cameras.new("Camera")
    cam.lens = 70
    zoom = max(1.0, (height + 1.2) / 3.8)  # pull back for tall monsters
    pos = target + Vector((0, -9, 1.85)) * zoom
    scene.camera = add(col, "Camera", cam, loc=pos,
                       rot=(target - pos).to_track_quat("-Z", "Y"))

    world = bpy.data.worlds.new(name + "_World")
    if not world.node_tree:
        world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = rgb(theme["bg"])
    bg.inputs["Strength"].default_value = 0.45
    scene.world = world

    scene.render.engine = "CYCLES"
    scene.cycles.samples = 64
    scene.render.resolution_x = scene.render.resolution_y = 1080
    scene.view_settings.view_transform = "Standard"


# ---------------- Build one monster ----------------
def random_name(rng):
    parts = ["mo", "bi", "pu", "lu", "no", "ki", "ta", "po", "mimi", "boo"]
    return (rng.choice(parts) + rng.choice(parts)).capitalize()


def build(context):
    s = context.window_manager.monster
    if s.random_seed:
        s.seed = random.randrange(100000)
    rng = random.Random(s.seed)
    name = s.name.strip() or random_name(rng)
    theme = THEMES[s.theme]

    old = bpy.data.scenes.get(name)
    scene = bpy.data.scenes.new(name + "_new")
    context.window.scene = scene
    if old and old.get("monster_gen"):
        for ob in list(old.collection.all_objects):
            bpy.data.objects.remove(ob)
        for c in list(old.collection.children_recursive):
            bpy.data.collections.remove(c)
        bpy.data.scenes.remove(old)
    scene.name = name
    scene["monster_gen"] = True

    monster = bpy.data.collections.new(name)
    stage = bpy.data.collections.new(name + "_Stage")
    scene.collection.children.link(monster)
    scene.collection.children.link(stage)

    def pick(value, options):
        return rng.choice(options) if value == "RANDOM" else value

    style = pick(s.style, ["PLASTER", "YARN"])
    body_col = rng.choice(theme["body"])
    acc1, acc2 = rng.sample(theme["accent"], 2)
    body_mat = material(name + "_Body", body_col, style)
    m1 = material(name + "_Accent1", acc1, style)
    m2 = material(name + "_Accent2", acc2, style)

    tree, width, height, (eye_z, mouth_z, cheek_z) = make_body(
        monster, rng, body_mat, m2, s)
    make_eyes(monster, rng, tree, eye_z,
              int(pick(s.eyes, ["2", "2", "3"])),
              pick(s.mood, ["NORMAL", "NORMAL", "SLEEPY", "ANGRY", "WINK"]),
              pick(s.sizing, ["EVEN", "UNEVEN"]),
              pick(s.pupil, ["TINY", "NORMAL", "HUGE"]), body_mat)
    make_mouth(monster, rng, tree, mouth_z,
               pick(s.mouth, ["NONE", "SMILE", "OPEN", "POINTY", "ROUND"]))
    make_extras(monster, rng, tree, width, cheek_z, body_mat, m1)
    make_accessory(monster, rng, tree, width,
                   pick(s.accessory,
                        ["NONE", "PARTY", "TOPHAT", "RIBBON", "CANDY"]), m1, m2)

    root = add(monster, name + "_Root", None)
    for ob in monster.objects:
        if ob != root:
            ob.parent = root

    make_stage(scene, stage, name, theme, height)
    scene["monster_collection"] = monster.name

    if context.screen:
        for area in context.screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.shading.type = "MATERIAL"
                space.region_3d.view_perspective = "CAMERA"
    return name


# ---------------- UI ----------------
def items(*names):
    return [(n, n.title(), "") for n in names]


class MonsterSettings(bpy.types.PropertyGroup):
    name: bpy.props.StringProperty(name="Name", description="Blank = random")
    theme: bpy.props.EnumProperty(
        name="Theme", items=[(k, v["label"], "") for k, v in THEMES.items()])
    style: bpy.props.EnumProperty(
        name="Material", items=items("RANDOM", "PLASTER", "YARN"))
    eyes: bpy.props.EnumProperty(name="Eyes", items=items("RANDOM", "2", "3"))
    mouth: bpy.props.EnumProperty(
        name="Mouth", items=items("RANDOM", "NONE", "SMILE", "OPEN", "POINTY", "ROUND"))
    mood: bpy.props.EnumProperty(
        name="Eye mood",
        items=items("RANDOM", "NORMAL", "SLEEPY", "ANGRY", "WINK"))
    sizing: bpy.props.EnumProperty(
        name="Eye size", items=items("RANDOM", "EVEN", "UNEVEN"))
    pupil: bpy.props.EnumProperty(
        name="Pupils", items=items("RANDOM", "TINY", "NORMAL", "HUGE"))
    shape: bpy.props.EnumProperty(
        name="Base shape",
        items=items("RANDOM", "CUBE", "CYLINDER", "CONE", "TORUS", "MUSHROOM"))
    randomness: bpy.props.FloatProperty(
        name="Randomness", default=0.6, min=0, max=1)
    lumpy: bpy.props.FloatProperty(name="Lumpy", default=0, min=0, max=1)
    twist: bpy.props.FloatProperty(
        name="Twist", subtype="ANGLE", default=0, min=-1.5, max=1.5)
    stretch: bpy.props.FloatProperty(name="Stretch", default=0, min=-0.3, max=0.5)
    faceted: bpy.props.BoolProperty(name="Faceted (paper toy)", default=False)
    accessory: bpy.props.EnumProperty(
        name="Accessory",
        items=items("RANDOM", "NONE", "PARTY", "TOPHAT", "RIBBON", "CANDY"))
    random_seed: bpy.props.BoolProperty(name="New shape each time", default=True)
    seed: bpy.props.IntProperty(name="Seed", default=1, min=0)
    folder: bpy.props.StringProperty(
        name="Save to", subtype="DIR_PATH",
        default=os.path.join(os.path.expanduser("~"), "MonsterAssets"))


class MONSTER_OT_generate(bpy.types.Operator):
    bl_idname = "monster.generate"
    bl_label = "Generate Monster"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        self.report({"INFO"}, "Made " + build(context))
        return {"FINISHED"}


class MONSTER_OT_save(bpy.types.Operator):
    bl_idname = "monster.save"
    bl_label = "Save Asset (.blend + .png)"

    def execute(self, context):
        scene = context.scene
        col = bpy.data.collections.get(scene.get("monster_collection", ""))
        if not col:
            self.report({"ERROR"}, "Switch to a monster scene first")
            return {"CANCELLED"}
        folder = bpy.path.abspath(context.window_manager.monster.folder)
        os.makedirs(folder, exist_ok=True)
        safe = bpy.path.clean_name(scene.name)
        png = os.path.join(folder, safe + ".png")
        scene.render.filepath = png
        bpy.ops.render.render(write_still=True, scene=scene.name)

        col.asset_mark()
        col.asset_data.description = "Cute monster: " + scene.name
        try:  # use the render as the Asset Browser thumbnail
            with context.temp_override(id=col):
                bpy.ops.ed.lib_id_load_custom_preview(filepath=png)
        except Exception as err:
            print("Thumbnail not set:", err)

        path = os.path.join(folder, safe + ".blend")
        bpy.data.libraries.write(path, {scene}, fake_user=True)
        self.report({"INFO"}, "Saved " + path)
        return {"FINISHED"}


class MONSTER_PT_panel(bpy.types.Panel):
    bl_label = "Cute Monster Generator"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Monsters"

    def draw(self, context):
        s = context.window_manager.monster
        layout = self.layout
        for prop in ("name", "shape", "randomness", "theme", "style", "eyes", "mood", "sizing", "pupil",
                     "mouth", "accessory", "lumpy", "twist", "stretch", "faceted",
                     "random_seed", "seed"):
            layout.prop(s, prop)
        layout.operator("monster.generate", icon="MONKEY")
        layout.separator()
        layout.prop(s, "folder")
        layout.operator("monster.save", icon="ASSET_MANAGER")


CLASSES = (MonsterSettings, MONSTER_OT_generate, MONSTER_OT_save,
           MONSTER_PT_panel)


def register():
    for cls in CLASSES:
        old = bpy.types.PropertyGroup.bl_rna_get_subclass_py(cls.__name__) \
            if issubclass(cls, bpy.types.PropertyGroup) \
            else getattr(bpy.types, cls.__name__, None)
        if old:  # allows running the script again after editing it
            bpy.utils.unregister_class(old)
        bpy.utils.register_class(cls)
    bpy.types.WindowManager.monster = bpy.props.PointerProperty(
        type=MonsterSettings)


if __name__ == "__main__":
    register()
    build(bpy.context)  # make a first monster straight away