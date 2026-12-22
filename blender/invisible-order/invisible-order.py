"""Invisible Order, a Blender take: divide one square three ways.

Run: Scripting workspace > Open > this file > Run Script (Blender 4.x or newer).
Change the settings below and run again; the old result is replaced.
"""
import math
import random

import bpy

# ---------------- SETTINGS ----------------
MODE = "DISSECTION"      # "DISSECTION", "VORONOI" or "TRIANGLES"
SEED = 7
COMPLEXITY = 18          # pieces (TRIANGLES gives a nearby even number)
PALETTE = "ocean sunset"    # see PALETTES
FINISH = "plaster"       # "plaster", "wood", "ceramic", "metal" or "mix"
BACKGROUND = "light"     # "light", "dark" or "none"
LIGHT_STRENGTH = 1.0     # overall brightness of the three lamps
SHADOW_SOFTNESS = 0.45   # 0.1 = crisp shadows, 1.0 = very soft
FILL_RATIO = 0.3         # fill compared with key: higher = paler shadows
RENDER_FOR = "still"     # "video" = EEVEE mp4, "still" = Cycles PNG
ANIMATION = "wave"       # "none", "wave", "breathe", "equalizer" or "popup"
ANIM_STRENGTH = 1.0      # how far the pieces move
LOOP_SECONDS = 4         # length of one seamless loop
FPS = 30
GRID = 12                # DISSECTION only: cuts snap to this grid
ARC_CHANCE = 0.3         # share of blocks cut with an arc
CIRCLE_CHANCE = 0.25     # share of blocks punched with a circle
TRIANGLE_CHANCE = 0.2    # share of blocks cut diagonally into two triangles
FILL_HOLES = True        # False leaves the punched circles empty

TEXTURE_BUMP = 0.5       # strength of the surface texture, 0 = smooth
TEXTURE_VARIATION = 0.12 # uneven colour (grain, glaze, tarnish), 0 = flat

ASPECT = (3, 4)          # width : height, e.g. (1, 1), (3, 4), (9, 16), (16, 9)
SIZE = 4.0               # width of the artwork, in Blender units
THICKNESS = 0.35         # these four can be changed later on the modifier
HEIGHT_VARIATION = 0.25
SPREAD = 0.04            # 0 = assembled (faces touch), higher = pulled apart
BEVEL = 0.015

PALETTES = {
    "modernist": ["#D94F30", "#F2B134", "#1F5C99", "#2F8F6B", "#F3EBDD", "#2B2B2B"],
    "ocean sunset": ["#001219","#005f73","#0a9396","#94d2bd","#e9d8a6","#ee9b00","#ca6702","#bb3e03","#ae2012","#9b2226"],
    "wood":      ["#E3C08D", "#C8955C", "#A06A3B", "#6F4427", "#4A2C1A"],
    "pacific":   ["#0F4C5C", "#2C7DA0", "#89C2D9", "#E9D8A6", "#5F7161"],
    "indigo":    ["#1B2A6B", "#3D5A98", "#8DA9C4", "#EEF4ED", "#D6C6A8"],
    "citrus":    ["#F77F00", "#FCBF49", "#A7C957", "#BC4B32", "#EAE2B7"],
    "fiesta fun": ["#fa7921","#fe9920","#b9a44c","#566e3d","#0c4767"],
}

BACKGROUNDS = {          # base colour, fleck colour
    "light": ("#E8E2D6", "#CFC5B3"),
    "dark":  ("#24221F", "#37332D"),
}

FINISHES = ["plaster", "wood", "ceramic", "metal"]

NAME = "InvisibleOrder"
MIN_EDGE = 0.008         # in unit-square space; avoids tiny edges that break bevels


TALL = ASPECT[1] / ASPECT[0]     # artwork height when its width is 1


# ---------------- 2D GEOMETRY (width 1, height TALL) ----------------
def area(p):
    return 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))


def centroid(p):
    a = area(p)
    cx = cy = 0.0
    for u, v in zip(p, p[1:] + p[:1]):
        cross = u[0] * v[1] - v[0] * u[1]
        cx += (u[0] + v[0]) * cross
        cy += (u[1] + v[1]) * cross
    return cx / (6 * a), cy / (6 * a)


def clean(p):
    out = []
    for q in p:
        if not out or math.dist(q, out[-1]) > MIN_EDGE * 0.5:
            out.append(q)
    if len(out) > 1 and math.dist(out[0], out[-1]) <= MIN_EDGE * 0.5:
        out.pop()
    return out


def point_seg_dist(q, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = dx * dx + dy * dy
    t = 0 if d == 0 else max(0, min(1, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / d))
    return math.dist(q, (a[0] + t * dx, a[1] + t * dy))


def solid(outline, hole=None, top=None):
    """A piece: its outline loops, plus the flat faces that cap them."""
    loops = [clean(outline)] + ([hole] if hole else [])
    return {"loops": loops, "tops": top or [loops[0]]}


def arc(cx, cy, r, start, end, steps):
    return [(cx + r * math.cos(start + (end - start) * k / steps),
             cy + r * math.sin(start + (end - start) * k / steps))
            for k in range(steps + 1)]


def blocks(n, rng):
    """Squares and rectangles on a grid, as (x0, y0, x1, y1) in grid units."""
    rects = [(0, 0, GRID, round(GRID * TALL))]
    while len(rects) < n:
        can = [r for r in rects if max(r[2] - r[0], r[3] - r[1]) >= 4]
        if not can:
            break
        r = max(can, key=lambda q: (q[2] - q[0]) * (q[3] - q[1]) * rng.uniform(0.7, 1.3))
        x0, y0, x1, y1 = r
        w, h = x1 - x0, y1 - y0
        wide = w > h if w != h else rng.random() < 0.5
        length = w if wide else h
        cut = round(length * rng.choice((1 / 2, 1 / 2, 1 / 3, 2 / 3)))
        cut = max(2, min(length - 2, cut))
        rects.remove(r)
        if wide:
            rects += [(x0, y0, x0 + cut, y1), (x0 + cut, y0, x1, y1)]
        else:
            rects += [(x0, y0, x1, y0 + cut), (x0, y0 + cut, x1, y1)]
    return rects


def punched(x0, y0, x1, y1, rng):
    """Block with a round hole. Its cap is two n-gons so it stays clean."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    r = min(x1 - x0, y1 - y0) * rng.choice((0.28, 0.36))
    ring = arc(cx, cy, r, -math.pi / 2, 3 * math.pi / 2, 48)[:-1]
    bottom, top = (cx, y0), (cx, y1)
    outline = [(x0, y0), bottom, (x1, y0), (x1, y1), top, (x0, y1)]
    right = [bottom, (x1, y0), (x1, y1), top] + ring[24::-1]
    left = [top, (x0, y1), (x0, y0), bottom, ring[0]] + ring[:23:-1]
    piece = {"loops": [outline, ring[::-1]], "tops": [right, left]}
    return [piece] + ([solid(ring)] if FILL_HOLES else [])


def arc_cut(x0, y0, x1, y1, rng):
    """Cut a quarter circle from a corner, or an arch from one side."""
    turn = rng.randrange(4)
    w, h = (x1 - x0, y1 - y0) if turn % 2 == 0 else (y1 - y0, x1 - x0)

    def place(points):   # rotate the local shape into the block
        maps = (lambda u, v: (x0 + u, y0 + v), lambda u, v: (x1 - v, y0 + u),
                lambda u, v: (x1 - u, y1 - v), lambda u, v: (x0 + v, y1 - u))
        return [maps[turn](u, v) for u, v in points]

    if rng.random() < 0.5:                                    # quarter circle
        r = 0.78 * min(w, h)
        curve = arc(0, 0, r, 0, math.pi / 2, 20)
        cut = [(0, 0)] + curve
        rest = curve[:1] + [(w, 0), (w, h), (0, h)] + curve[:0:-1]
    else:                                                     # arch
        c = w / 2
        r = min(0.38 * w, 0.78 * h)
        curve = arc(c, 0, r, 0, math.pi, 28)
        cut = curve
        rest = [(0, 0)] + curve[::-1] + [(w, 0), (w, h), (0, h)]
    return [solid(place(rest)), solid(place(cut))]


def dissection(n, rng):
    pieces = []
    rects = blocks(n, rng)
    rng.shuffle(rects)
    arcs = round(len(rects) * ARC_CHANCE)
    circles = round(len(rects) * CIRCLE_CHANCE)
    diagonals = round(len(rects) * TRIANGLE_CHANCE)
    for i, r in enumerate(rects):
        sy = TALL / round(GRID * TALL)
        x0, y0, x1, y1 = r[0] / GRID, r[1] * sy, r[2] / GRID, r[3] * sy
        if i < arcs:
            pieces += arc_cut(x0, y0, x1, y1, rng)
        elif i < arcs + circles:
            pieces += punched(x0, y0, x1, y1, rng)
        elif diagonals and max(r[2] - r[0], r[3] - r[1]) <= 2.5 * min(r[2] - r[0],
                                                                      r[3] - r[1]):
            diagonals -= 1            # skip long strips: their tips are too sharp
            a, b, c, d = (x0, y0), (x1, y0), (x1, y1), (x0, y1)
            halves = ((a, b, c), (a, c, d)) if rng.random() < 0.5 else ((a, b, d), (b, c, d))
            pieces += [solid(list(half)) for half in halves]
        else:
            pieces.append(solid([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]))
    return pieces


def voronoi(n, rng):
    sites = []
    spacing = 0.7 * math.sqrt(TALL / n)
    while len(sites) < n:
        q = (rng.random(), rng.random() * TALL)
        if all(math.dist(q, s) > spacing for s in sites):
            sites.append(q)
        else:
            spacing *= 0.995
    cells = []
    for s in sites:
        cell = [(0, 0), (1, 0), (1, TALL), (0, TALL)]
        for o in sites:
            if o == s:
                continue
            nx, ny = o[0] - s[0], o[1] - s[1]
            limit = nx * (s[0] + o[0]) / 2 + ny * (s[1] + o[1]) / 2
            out = []
            for a, b in zip(cell, cell[1:] + cell[:1]):
                da = nx * a[0] + ny * a[1] - limit
                db = nx * b[0] + ny * b[1] - limit
                if da <= 0:
                    out.append(a)
                if da * db < 0:
                    t = da / (da - db)
                    out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            cell = out
        cells.append(cell)
    return cells


def triangles(n, rng):
    gx = max(1, round(math.sqrt(n / 2 / TALL)))
    gy = max(1, round(gx * TALL))
    pts = {}
    for i in range(gx + 1):
        for j in range(gy + 1):
            x = (i + (rng.uniform(-0.3, 0.3) if 0 < i < gx else 0)) / gx
            y = (j + (rng.uniform(-0.3, 0.3) if 0 < j < gy else 0)) * TALL / gy
            pts[i, j] = (x, y)
    out = []
    for i in range(gx):
        for j in range(gy):
            a, b, c, d = pts[i, j], pts[i + 1, j], pts[i + 1, j + 1], pts[i, j + 1]
            out += [[a, b, c], [a, c, d]] if rng.random() < 0.5 else [[a, b, d], [b, c, d]]
    return out


def assign_colours(pieces, count, rng):
    """Avoid giving touching pieces the same colour where possible."""
    def touching(p, q):
        return any(point_seg_dist(v, a, b) < 0.003
                   for one, two in ((p, q), (q, p))
                   for lo in one["loops"] for v in lo
                   for other in two["loops"]
                   for a, b in zip(other, other[1:] + other[:1]))
    chosen = []
    used = [0] * count
    for i, p in enumerate(pieces):
        taken = {chosen[j] for j in range(i) if touching(p, pieces[j])}
        free = [c for c in range(count) if c not in taken] or list(range(count))
        c = min(free, key=lambda k: (used[k], rng.random()))
        chosen.append(c)
        used[c] += 1
    return chosen


# ---------------- BLENDER ----------------
def make_material(hex_colour, finish):
    """A palette colour with a procedural surface."""
    name = f"{NAME}_{finish}_{hex_colour}"
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if not mat.node_tree:
        mat.use_nodes = True
    srgb = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    coords = nodes.new("ShaderNodeTexCoord").outputs["Object"]

    def math_node(operation, a, value):
        n = nodes.new("ShaderNodeMath")
        n.operation = operation
        link(a, n.inputs[0])
        n.inputs[1].default_value = value
        return n.outputs[0]

    def noise(scale, detail=4, stretch=None, vector=None):
        vector = vector or coords
        if stretch:
            v = nodes.new("ShaderNodeVectorMath")
            v.operation = "MULTIPLY"
            link(vector, v.inputs[0])
            v.inputs[1].default_value = stretch
            vector = v.outputs[0]
        n = nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        link(vector, n.inputs["Vector"])
        return n.outputs[0]

    def colour(source, amount):
        """Lighten and darken the palette colour following a texture."""
        shade = nodes.new("ShaderNodeMapRange")
        shade.inputs["From Min"].default_value = 0.35
        shade.inputs["From Max"].default_value = 0.65
        shade.inputs["To Min"].default_value = 1 - amount
        shade.inputs["To Max"].default_value = 1 + amount
        link(source, shade.inputs["Value"])
        paint = nodes.new("ShaderNodeHueSaturation")
        paint.inputs["Color"].default_value = (*linear, 1)
        link(shade.outputs["Result"], paint.inputs["Value"])
        link(paint.outputs["Color"], bsdf.inputs["Base Color"])

    def bumps(*layers):
        normal = None
        for source, depth in layers:
            bump = nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = TEXTURE_BUMP
            bump.inputs["Distance"].default_value = depth
            link(source, bump.inputs["Height"])
            if normal:
                link(normal, bump.inputs["Normal"])
            normal = bump.outputs["Normal"]
        link(normal, bsdf.inputs["Normal"])

    rough, metallic, specular, coat = 0.92, 0.0, 0.15, 0.0
    if finish == "plaster":
        colour(noise(2.5, 6), TEXTURE_VARIATION)
        bumps((noise(7), 0.05), (noise(45), 0.012))
    elif finish == "wood":
        # Each piece gets grain running one of two ways.
        attr = nodes.new("ShaderNodeAttribute")
        attr.attribute_name = "piece_random"
        turn = math_node("GREATER_THAN", attr.outputs[2], 0.5)
        turn = math_node("MULTIPLY", turn, math.pi / 2)
        spin = nodes.new("ShaderNodeVectorRotate")
        link(coords, spin.inputs["Vector"])
        link(turn, spin.inputs["Angle"])
        grain = noise(1.0, 6, (1.2, 22, 22), spin.outputs[0])
        colour(grain, TEXTURE_VARIATION * 3)
        bumps((grain, 0.015))
        rough, specular = 0.55, 0.35
    elif finish == "ceramic":
        colour(noise(1.5, 2), TEXTURE_VARIATION * 0.7)
        bumps((noise(3, 1), 0.04))            # soft ripples in the glaze
        rough, specular, coat = 0.15, 0.5, 0.6
    elif finish == "metal":
        brushed = noise(1.0, 5, (1.5, 90, 90))
        colour(brushed, TEXTURE_VARIATION)
        bumps((brushed, 0.006))
        rough, metallic, specular = 0.32, 1.0, 0.5
    else:
        raise ValueError(f"Unknown FINISH: {finish}")

    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Specular IOR Level"].default_value = specular
    bsdf.inputs["Coat Weight"].default_value = coat
    link(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (*linear, 1)
    mat.metallic, mat.roughness = metallic, rough
    return mat


def make_mesh(pieces, colours, rng):
    """One mesh of closed prisms (height 1), plus per-piece attributes."""
    verts, faces, mats, centres, randoms = [], [], [], [], []
    for piece, colour in zip(pieces, colours):
        base = len(verts)
        cx, cy = centroid(piece["loops"][0])
        centre = ((cx - 0.5) * SIZE, (cy - TALL / 2) * SIZE, 0.0)
        r = rng.random()
        points = [q for loop in piece["loops"] for q in loop]
        index = {(round(x, 7), round(y, 7)): i for i, (x, y) in enumerate(points)}
        n = len(points)
        for z in (0.0, 1.0):
            verts += [((x - 0.5) * SIZE, (y - TALL / 2) * SIZE, z) for x, y in points]

        new = []
        for cap in piece["tops"]:
            ids = [base + index[round(x, 7), round(y, 7)] for x, y in cap]
            new.append(ids[::-1])                  # bottom
            new.append([i + n for i in ids])       # top
        start = base
        for loop in piece["loops"]:                # side walls
            m = len(loop)
            new += [[start + i, start + (i + 1) % m,
                     start + (i + 1) % m + n, start + i + n] for i in range(m)]
            start += m
        faces += new
        mats += [colour] * len(new)
        centres += [centre] * (2 * n)
        randoms += [r] * (2 * n)

    mesh = bpy.data.meshes.new(NAME)
    mesh.from_pydata(verts, [], faces)
    for finish in (FINISHES if FINISH == "mix" else [FINISH]):
        for hex_colour in PALETTES[PALETTE]:
            mesh.materials.append(make_material(hex_colour, finish))
    for poly, m in zip(mesh.polygons, mats):
        poly.material_index = m
    attr = mesh.attributes.new("piece_center", "FLOAT_VECTOR", "POINT")
    attr.data.foreach_set("vector", [c for v in centres for c in v])
    attr = mesh.attributes.new("piece_random", "FLOAT", "POINT")
    attr.data.foreach_set("value", randoms)
    mesh.update()
    return mesh


def make_background():
    """A large sheet like handmade paper or limestone, just under the pieces."""
    def linear(hex_colour):
        srgb = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        return (*[c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
                  for c in srgb], 1)

    base, fleck = (linear(c) for c in BACKGROUNDS[BACKGROUND])
    name = f"{NAME}_background_{BACKGROUND}"
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if not mat.node_tree:
        mat.use_nodes = True
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    coords = nodes.new("ShaderNodeTexCoord").outputs["Object"]

    def noise(scale, detail):
        n = nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        link(coords, n.inputs["Vector"])
        return n.outputs[0]

    ramp = nodes.new("ShaderNodeValToRGB")          # soft, cloudy patches
    stops = ramp.color_ramp.elements
    stops[0].position, stops[0].color = 0.42, base
    stops[1].position, stops[1].color = 0.68, fleck
    link(noise(1.1, 9), ramp.inputs[0])
    link(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nodes.new("ShaderNodeBump")              # fine fibre and grain
    bump.inputs["Strength"].default_value = 0.4
    bump.inputs["Distance"].default_value = 0.02
    link(noise(22, 8), bump.inputs["Height"])
    link(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.95
    bsdf.inputs["Specular IOR Level"].default_value = 0.1
    link(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = base

    half = SIZE * max(1, TALL, 1 / TALL) * 3        # well beyond the camera
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(-half, -half, -0.002), (half, -half, -0.002),
                      (half, half, -0.002), (-half, half, -0.002)], [], [(0, 1, 2, 3)])
    mesh.materials.append(mat)
    return bpy.data.objects.new(name, mesh)


def make_node_group():
    """Geometry Nodes: extrude height, random height and spread."""
    old = bpy.data.node_groups.get(NAME)
    if old:
        bpy.data.node_groups.remove(old)
    ng = bpy.data.node_groups.new(NAME, "GeometryNodeTree")
    ng.is_modifier = True
    ui = ng.interface
    ui.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    for label, value in (("Thickness", THICKNESS),
                         ("Height Variation", HEIGHT_VARIATION),
                         ("Spread", SPREAD)):
        s = ui.new_socket(label, in_out="INPUT", socket_type="NodeSocketFloat")
        s.default_value = value
        s.min_value = 0.01 if label == "Thickness" else 0.0
    ui.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    def node(kind, x, y, **props):
        n = ng.nodes.new(kind)
        n.location = (x, y)
        for key, value in props.items():
            setattr(n, key, value)
        return n

    link = ng.links.new
    gin = node("NodeGroupInput", -1400, 0)
    gout = node("NodeGroupOutput", 900, 0)
    move = node("GeometryNodeSetPosition", 650, 0)

    def named(name, kind, y):
        n = node("GeometryNodeInputNamedAttribute", -1400, y, data_type=kind)
        n.inputs["Name"].default_value = name
        return n.outputs["Attribute"]

    def calc(operation, a, b=None):
        n = node("ShaderNodeMath", -500, len(ng.nodes) * -40, operation=operation)
        for socket, value in zip(n.inputs, (a, b)):
            if isinstance(value, (int, float)):
                socket.default_value = value
            elif value is not None:
                link(value, socket)
        return n.outputs[0]

    rnd = named("piece_random", "FLOAT", -200)
    centre = named("piece_center", "FLOAT_VECTOR", -400)
    pos = node("GeometryNodeInputPosition", -1400, -600)
    sep = node("ShaderNodeSeparateXYZ", -1200, -600)
    link(pos.outputs[0], sep.inputs[0])
    where = node("ShaderNodeSeparateXYZ", -1200, -400)
    link(centre, where.inputs[0])

    # t goes once round the circle per loop, so every motion repeats exactly.
    frame = node("GeometryNodeInputSceneTime", -1400, 200).outputs["Frame"]
    t = calc("MULTIPLY", calc("SUBTRACT", frame, 1),
             2 * math.pi / (LOOP_SECONDS * FPS))
    k = ANIM_STRENGTH
    lift_all, grow, spread = 0.0, 0.0, 0.0

    def pulse(angle, sharpness):
        return calc("POWER", calc("MAXIMUM", calc("SINE", angle), 0.0), sharpness)

    if ANIMATION == "wave":          # a ripple crossing from corner to corner
        along = calc("ADD", where.outputs["X"], where.outputs["Y"])
        along = calc("MULTIPLY", along, 4.0 / (SIZE * (1 + TALL) / 2))
        lift_all = calc("MULTIPLY", pulse(calc("SUBTRACT", t, along), 3), 0.6 * k)
    elif ANIMATION == "breathe":     # opens up, then closes again
        swing = calc("SUBTRACT", 1.0, calc("COSINE", t))
        spread = calc("MULTIPLY", swing, 0.07 * k)
    elif ANIMATION == "equalizer":   # each piece rises to its own rhythm
        angle = calc("ADD", t, calc("MULTIPLY", rnd, 2 * math.pi))
        grow = calc("MULTIPLY", calc("ADD", calc("SINE", angle), 1.0), 0.3 * k)
    elif ANIMATION == "popup":       # pieces jump out and settle, one by one
        jump = pulse(calc("ADD", t, calc("MULTIPLY", rnd, 2 * math.pi)), 6)
        lift_all = calc("MULTIPLY", jump, 0.9 * k)
        spread = calc("MULTIPLY", jump, 0.1 * k)
    elif ANIMATION != "none":
        raise ValueError(f"Unknown ANIMATION: {ANIMATION}")

    height = calc("ADD", gin.outputs["Thickness"],
                  calc("MULTIPLY", rnd, gin.outputs["Height Variation"]))
    height = calc("ADD", height, grow)
    # Position Z is 0 on the bottom and 1 on the top of each piece.
    z = calc("MULTIPLY", sep.outputs["Z"], calc("SUBTRACT", height, 1.0))
    z = calc("ADD", z, lift_all)

    push = node("ShaderNodeVectorMath", 100, -400, operation="SCALE")
    link(centre, push.inputs[0])
    link(calc("ADD", gin.outputs["Spread"], spread), push.inputs["Scale"])
    xyz = node("ShaderNodeSeparateXYZ", 280, -400)
    link(push.outputs[0], xyz.inputs[0])
    offset = node("ShaderNodeCombineXYZ", 460, -300)
    link(xyz.outputs["X"], offset.inputs["X"])
    link(xyz.outputs["Y"], offset.inputs["Y"])
    link(z, offset.inputs["Z"])
    link(gin.outputs["Geometry"], move.inputs["Geometry"])
    link(offset.outputs[0], move.inputs["Offset"])
    link(move.outputs["Geometry"], gout.inputs["Geometry"])
    return ng


def add_studio_lights(col):
    """Key, fill and rim area lamps, all aimed at the centre of the artwork."""
    distance = SIZE * max(1, TALL) * 1.2
    power = 7 * distance ** 2 * LIGHT_STRENGTH   # keeps exposure steady at any size
    lamps = (  # name, compass angle, height angle, share of power, size, colour
        ("key",  135, 45, 1.0,        SHADOW_SOFTNESS,     (1.0, 0.95, 0.88)),
        ("fill", -25, 40, FILL_RATIO, SHADOW_SOFTNESS * 2, (0.88, 0.93, 1.0)),
        ("rim",   55, 25, 0.4,        SHADOW_SOFTNESS,     (1.0, 1.0, 1.0)),
    )
    for label, around, up, share, size, tint in lamps:
        a, e = math.radians(around), math.radians(up)
        data = bpy.data.lights.new(f"{NAME}_{label}", "AREA")
        data.shape = "DISK"
        data.size = distance * size
        data.energy = power * share
        data.color = tint
        lamp = bpy.data.objects.new(data.name, data)
        lamp.location = (distance * math.cos(e) * math.cos(a),
                         distance * math.cos(e) * math.sin(a),
                         distance * math.sin(e))
        lamp.rotation_euler = (math.pi / 2 - e, 0, a + math.pi / 2)
        col.objects.link(lamp)


def setup_render(scene):
    render = scene.render
    video = RENDER_FOR == "video"
    long_side = 1920 if video else 3840
    render.resolution_x = 2 * round(long_side * min(1, 1 / TALL) / 2)   # even sizes
    render.resolution_y = 2 * round(long_side * min(1, TALL) / 2)
    render.resolution_percentage = 100
    scene.frame_start, scene.frame_end = 1, LOOP_SECONDS * FPS
    scene.frame_set(1)
    render.fps = FPS
    image = render.image_settings
    if hasattr(image, "media_type"):          # Blender 5.0 and newer
        image.media_type = "VIDEO" if video else "IMAGE"
    if video:
        for engine in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):   # name varies
            try:
                render.engine = engine
                break
            except TypeError:
                pass
        scene.eevee.taa_render_samples = 64
        image.file_format = "FFMPEG"
        render.ffmpeg.format = "MPEG4"
        render.ffmpeg.codec = "H264"
        render.ffmpeg.constant_rate_factor = "HIGH"
    else:
        render.engine = "CYCLES"
        scene.cycles.samples = 256
        scene.cycles.use_denoising = True
        image.file_format = "PNG"
    render.filepath = f"//{NAME}_{MODE}_{ANIMATION}_"     # next to your .blend


def main():
    rng = random.Random(SEED)
    makers = {"DISSECTION": dissection, "VORONOI": voronoi, "TRIANGLES": triangles}
    pieces = makers[MODE](COMPLEXITY, rng)
    if MODE != "DISSECTION":
        pieces = [solid(p) for p in pieces]
    count = len(PALETTES[PALETTE])
    colours = assign_colours(pieces, count, rng)
    if FINISH == "mix":      # material slots are grouped by finish
        colours = [c + count * rng.randrange(len(FINISHES)) for c in colours]

    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    col = bpy.data.collections.get(NAME)
    if col:                                   # remove only what this script made
        for ob in list(col.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
    else:
        col = bpy.data.collections.new(NAME)
        bpy.context.scene.collection.children.link(col)

    obj = bpy.data.objects.new(NAME, make_mesh(pieces, colours, rng))
    col.objects.link(obj)
    if BACKGROUND != "none":
        col.objects.link(make_background())
    obj.modifiers.new("Pieces", "NODES").node_group = make_node_group()
    bevel = obj.modifiers.new("Bevel", "BEVEL")
    bevel.width = BEVEL
    bevel.segments = 3
    bevel.limit_method = "ANGLE"
    bevel.angle_limit = math.radians(35)
    bevel.use_clamp_overlap = False   # short curve edges would shrink every bevel

    for other in bpy.context.selected_objects:
        other.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    cam_data = bpy.data.cameras.new(NAME + "_cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = SIZE * max(1, TALL) * 1.2
    cam = bpy.data.objects.new(cam_data.name, cam_data)
    cam.location = (0, -6, 10)
    cam.rotation_euler = (math.atan2(6, 10), 0, 0)
    col.objects.link(cam)
    add_studio_lights(col)
    bpy.context.scene.camera = cam
    # A soft grey sky gives ceramic and metal something to reflect.
    world = bpy.data.worlds.get(NAME) or bpy.data.worlds.new(NAME)
    if not world.node_tree:
        world.use_nodes = True
    sky = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    sky.inputs["Color"].default_value = (0.6, 0.6, 0.62, 1)
    sky.inputs["Strength"].default_value = 0.35
    bpy.context.scene.world = world
    setup_render(bpy.context.scene)
    bpy.context.scene.view_settings.view_transform = "Standard"   # truer paint colours
    print(f"{NAME}: {len(pieces)} pieces ({MODE}, seed {SEED})")


if __name__ == "__main__":
    main()