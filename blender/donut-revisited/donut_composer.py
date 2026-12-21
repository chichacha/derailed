"""DONUT COMPOSER — a reusable colour, decoration and composition studio.

Open this external file in Blender's Scripting workspace and Run Script.
The scene is independent of previous studies; previous scenes are retained.
It reuses the existing parametric dough and icing, and adds editable large
candy meshes or the existing live Geometry Nodes sprinkles.
"""
import colorsys
import importlib
import math
import random
import sys
from pathlib import Path
from types import SimpleNamespace

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# ---------------------------------------------------------------------------
# Creative controls — change these in Positron, then re-run in Blender.
# ---------------------------------------------------------------------------
SEED = 20261220
DONUT_COUNT = 12
MAX_DONUT_COUNT = 120             # safety limit for large tiled scenes

# Composition: wheel | knolling | honeycomb | spiral
LAYOUT = "wheel"
COLUMNS = 4                       # knolling/honeycomb columns
EDGE_GAP = .42                    # minimum conservative gap between donuts
SIZE_VARIATION = .04              # +/- proportion of donut size
ROTATION_VARIATION = 12           # degrees, seeded; zero = precise alignment

# Colour: wheel | analogous | monochrome | triadic | flavours | custom
PALETTE_MODE = "wheel"
HUE_START = 345                   # degrees; wheel sweeps 360 degrees
SATURATION = .62                  # HSL, not scene-linear RGB
LIGHTNESS = .60
CUSTOM_ICING_HEX = ["#D98AAB", "#82BDB3", "#F3CB73", "#8A6AB0"]
FLAVOURS = ["Strawberry", "Classic Chocolate", "Matcha", "Vanilla Glaze",
            "Maple Glaze", "Lemon", "Blueberry", "Raspberry",
            "Salted Caramel", "Cookies & Cream", "Birthday Cake", "Cinnamon Sugar"]
ACCENT_RULE = "complementary"      # complementary | analogous | monochrome | confetti | recipe | custom
CUSTOM_ACCENT_HEX = ["#12385D", "#477E89", "#829EB1"]

# Decoration: sampler | super_sampler | mixed | pearls | rings | tiles | petals | shards |
# rods | sprinkles | stripes | none. Sampler rotates one shape family per donut.
DECORATION_STYLE = "super_sampler"
DECORATION_COUNT = 18             # requested per donut, fewer if space is tight
DECORATION_RADIUS = .18           # large ornaments, in Blender units
DECORATION_GAP = .035             # minimum conservative gap between ornaments
DECORATION_VARIATION = .20        # +/- proportion of ornament size
SPRINKLE_COUNT = 480              # only for decoration style "sprinkles"
# Ordered repeatable pattern. Repeat a name to give it more weight.
SUPER_SAMPLER_STYLES = ["stripes", "pearls", "rings", "stripes", "tiles", "petals",
                        "sprinkles", "shards", "rods", "stripes", "none", "mixed"]
SAMPLER_SHUFFLE = False           # True = seeded shuffle of each complete style cycle

# Piped icing: parallel curves projected onto the real glazed surface.
STRIPE_COUNT = 7                  # parallel lines before the hole splits them
STRIPE_RADIUS = .055              # round piping radius; .08 for bold ribbons
STRIPE_ANGLE = 35                 # degrees from horizontal in a top view
STRIPE_WAVE = .025                # 0 = straight; .10 = playful drizzle
STRIPE_COLOUR_RULE = "cream"       # cream | accent | alternating | custom
STRIPE_HEX = "#63351F"             # used when STRIPE_COLOUR_RULE = "custom"

# Studio and output.
BACKGROUND_HEX = "#F4EBDD"         # try #28685E or #F2A8BC
CAMERA_ELEVATION = 90             # 90 = top-down; 55 = oblique
OUTPUT_PRESET = "instagram_square"
CAMERA_MARGIN = 1.12
CYCLES_SAMPLES = 64
DENOISE = True
PREVIEW = True                    # half-resolution at 24 samples
RENDER_STILL = False              # F12 manually, or True to write PNG + recipe
TAKE = "super-sampler-001"
OVERWRITE = False                 # keep existing renders
# ---------------------------------------------------------------------------

text_block = getattr(bpy.context.space_data, "text", None)
ROOT = (Path(bpy.path.abspath(text_block.filepath)).resolve().parent
        if text_block and text_block.filepath else Path(__file__).resolve().parent)
sys.path.insert(0, str(ROOT))
import config, donut_surface, materials, dough, icing, sprinkles, studio
for module in (config, donut_surface, materials, dough, icing, sprinkles, studio):
    importlib.reload(module)

TAU = math.tau
GOLDEN_ANGLE = math.pi * (3 - math.sqrt(5))
ORNAMENTS = ("pearls", "rings", "tiles", "petals", "shards", "rods")


def decoration_styles(count):
    """Assign a decoration family to every donut before computing its layout."""
    if DECORATION_STYLE == "sampler":
        cycle = list(ORNAMENTS)
    elif DECORATION_STYLE == "super_sampler":
        cycle = list(SUPER_SAMPLER_STYLES)
        if not cycle or any(style not in (*ORNAMENTS, "mixed", "sprinkles", "stripes", "none")
                            for style in cycle):
            raise ValueError("SUPER_SAMPLER_STYLES must contain valid individual decoration styles.")
    else:
        return [DECORATION_STYLE] * count
    rng = random.Random(SEED+461)
    selected = []
    while len(selected) < count:
        batch = cycle.copy()
        if SAMPLER_SHUFFLE:
            rng.shuffle(batch)
        selected.extend(batch)
    return selected[:count]


def validate():
    if not 1 <= DONUT_COUNT <= MAX_DONUT_COUNT or COLUMNS < 1:
        raise ValueError(f"Choose 1–{MAX_DONUT_COUNT} donuts and at least one column.")
    if LAYOUT not in ("wheel", "knolling", "honeycomb", "spiral"):
        raise ValueError("Unknown LAYOUT.")
    if PALETTE_MODE not in ("wheel", "analogous", "monochrome", "triadic", "flavours", "custom"):
        raise ValueError("Unknown PALETTE_MODE.")
    if ACCENT_RULE not in ("complementary", "analogous", "monochrome", "confetti", "recipe", "custom"):
        raise ValueError("Unknown ACCENT_RULE.")
    if DECORATION_STYLE not in (*ORNAMENTS, "sampler", "super_sampler", "mixed", "sprinkles", "stripes", "none"):
        raise ValueError("Unknown DECORATION_STYLE.")
    if (not 0 <= SIZE_VARIATION < .5 or not 0 <= DECORATION_VARIATION < .8
            or DECORATION_RADIUS <= 0 or min(EDGE_GAP, DECORATION_GAP) < 0
            or DECORATION_COUNT < 0 or SPRINKLE_COUNT < 0):
        raise ValueError("Check scale variation, radius, count and gap controls.")
    if not 1 <= STRIPE_COUNT <= 24 or STRIPE_RADIUS <= 0 or STRIPE_WAVE < 0:
        raise ValueError("Choose 1–24 stripes, positive radius, and nonnegative wave.")
    if STRIPE_COLOUR_RULE not in ("cream", "accent", "alternating", "custom"):
        raise ValueError("Unknown STRIPE_COLOUR_RULE.")
    if STRIPE_COUNT > 1 and "stripes" in decoration_styles(DONUT_COUNT):
        stripe_spacing = 2*(config.MAJOR_RADIUS+config.MINOR_RADIUS+.12)*.83/(STRIPE_COUNT-1)
        if 2*STRIPE_RADIUS >= stripe_spacing:
            raise ValueError("Stripes overlap; reduce radius or stripe count.")
    if not 0 <= SATURATION <= 1 or not 0 <= LIGHTNESS <= 1:
        raise ValueError("SATURATION and LIGHTNESS must be between zero and one.")
    if not 10 <= CAMERA_ELEVATION <= 90 or CAMERA_MARGIN < 1.05:
        raise ValueError("Choose elevation 10–90 degrees and camera margin >= 1.05.")
    if OUTPUT_PRESET not in config.OUTPUT_PRESETS or CYCLES_SAMPLES < 1:
        raise ValueError("Unknown output preset or invalid render samples.")
    if PALETTE_MODE == "custom" and not CUSTOM_ICING_HEX:
        raise ValueError("Add at least one custom hex color.")
    if PALETTE_MODE == "flavours" and not FLAVOURS:
        raise ValueError("Add at least one flavour.")
    if not TAKE or Path(TAKE).name != TAKE or TAKE in (".", ".."):
        raise ValueError("TAKE must be a single folder-safe filename.")
    if ACCENT_RULE == "custom" and not CUSTOM_ACCENT_HEX:
        raise ValueError("Add at least one custom accent hex color.")
    for hexcode in [BACKGROUND_HEX, STRIPE_HEX, *CUSTOM_ICING_HEX, *CUSTOM_ACCENT_HEX]:
        if len(hexcode) != 7 or not hexcode.startswith("#"):
            raise ValueError("Use #RRGGBB hex codes.")
        int(hexcode[1:], 16)


def hsl(hue, saturation, lightness):
    """HSL -> sRGB hex; material helpers then convert hex to scene-linear RGB."""
    rgb = colorsys.hls_to_rgb(hue % 360 / 360,
                              max(0, min(1, lightness)),
                              max(0, min(1, saturation)))
    return "#" + "".join(f"{round(c*255):02X}" for c in rgb)


def hex_hue(hexcode):
    rgb = [int(hexcode[i:i+2], 16)/255 for i in (1, 3, 5)]
    hue, _, _ = colorsys.rgb_to_hls(*rgb)
    return hue * 360


def palette_for(i, n):
    """One source of truth for each specimen's icing and accent palette."""
    hue = HUE_START + i * 360/n
    light = LIGHTNESS
    if PALETTE_MODE == "analogous":
        hue = HUE_START + 70*i/max(1, n-1)
    elif PALETTE_MODE == "monochrome":
        hue = HUE_START
        light = .36 + .44*i/max(1, n-1)
    elif PALETTE_MODE == "triadic":
        hue = HUE_START + 120*(i % 3)
    if PALETTE_MODE == "flavours":
        base = dict(materials.read_palette(FLAVOURS[i % len(FLAVOURS)]))
        hue = hex_hue(base["icing"])
    elif PALETTE_MODE == "custom":
        colour = CUSTOM_ICING_HEX[i % len(CUSTOM_ICING_HEX)]
        hue = hex_hue(colour)
        base = {"name": f"Custom {i+1:02}", "icing": colour}
    else:
        base = {"name": f"Hue {hue%360:03.0f}", "icing": hsl(hue, SATURATION, light)}
    if ACCENT_RULE == "custom":
        accents = list(CUSTOM_ACCENT_HEX)
    elif ACCENT_RULE == "recipe" and base.get("sprinkles"):
        accents = base["sprinkles"]
    elif ACCENT_RULE == "complementary":
        accents = [hsl(hue+180, .64, .66), hsl(hue+180, .54, .82), "#FFF3DE"]
    elif ACCENT_RULE == "analogous":
        accents = [hsl(hue-35, .65, .74), hsl(hue+35, .65, .56), "#FFF3DE"]
    elif ACCENT_RULE == "monochrome":
        accents = [hsl(hue, .58, .34), hsl(hue, .54, .82), "#FFF3DE"]
    else:
        accents = ["#F8E8CC", "#F3C247", "#78CEC5", "#F18CA8", "#9C8ED3"]
    return {**base, "sprinkles": accents, "background": BACKGROUND_HEX}


def arrange(n, spacing):
    """Generate deterministic XY positions with at least spacing between centers.

    Wheel radius follows chord length. Other layouts are rescaled from unit
    positions by the shortest pairwise distance (including the spiral).
    """
    if n == 1:
        return [(0., 0.)]
    if LAYOUT == "wheel":
        radius = spacing/(2*math.sin(math.pi/n))
        return [(radius*math.sin(i*TAU/n), radius*math.cos(i*TAU/n)) for i in range(n)]
    if LAYOUT == "spiral":
        pts = [(math.sqrt(i)*math.cos(i*GOLDEN_ANGLE),
                math.sqrt(i)*math.sin(i*GOLDEN_ANGLE)) for i in range(n)]
    else:
        pts = []
        rows = math.ceil(n/COLUMNS)
        for i in range(n):
            row, col = divmod(i, COLUMNS)
            in_row = min(COLUMNS, n-row*COLUMNS)
            # Center even the incomplete last row; stagger honeycomb rows.
            x = col - (in_row-1)/2
            y = (rows-1)/2 - row
            if LAYOUT == "honeycomb":
                x += .5*(row % 2)
                y *= math.sqrt(3)/2
            pts.append((x,y))
    min_dist = min(math.dist(a,b) for i,a in enumerate(pts) for b in pts[i+1:])
    scale = spacing/min_dist
    xmid = (max(x for x,y in pts)+min(x for x,y in pts))/2
    ymid = (max(y for x,y in pts)+min(y for x,y in pts))/2
    return [((x-xmid)*scale,(y-ymid)*scale) for x,y in pts]


def sphere_mesh(rx, ry, rz, segments=16, rings=10):
    """Closed UV ellipsoid, with single poles and outward-facing polygons."""
    vertices = [(0,0,rz)]
    for j in range(1,rings):
        phi = math.pi*j/rings
        for i in range(segments):
            u = TAU*i/segments
            vertices.append((rx*math.sin(phi)*math.cos(u),
                             ry*math.sin(phi)*math.sin(u), rz*math.cos(phi)))
    vertices.append((0,0,-rz))
    bottom = len(vertices)-1
    faces = []
    for i in range(segments):
        k = (i+1)%segments
        faces.append((0,1+i,1+k))
        for j in range(rings-2):
            a = 1+j*segments
            faces.append((a+i,a+segments+i,a+segments+k,a+k))
        a = 1+(rings-2)*segments
        faces.append((a+i,bottom,a+k))
    return vertices, faces, True


def ring_mesh(major=.64, minor=.22, nu=22, nv=10):
    vertices, faces = [], []
    for i in range(nu):
        u = TAU*i/nu
        for j in range(nv):
            v = TAU*j/nv
            r = major+minor*math.cos(v)
            vertices.append((r*math.cos(u),r*math.sin(u),minor*math.sin(v)))
            faces.append((i*nv+j,((i+1)%nu)*nv+j,
                          ((i+1)%nu)*nv+(j+1)%nv,i*nv+(j+1)%nv))
    return vertices,faces,True


def prism_mesh(polygon, height, bevel=.16):
    """Small flat candy pieces with chamfered top/bottom edges."""
    vertices, faces = [], []
    m = len(polygon)
    for factor,z in [(1-bevel,-height/2),(1,-height*.30),
                     (1,height*.30),(1-bevel,height/2)]:
        vertices.extend((x*factor,y*factor,z) for x,y in polygon)
    faces.append(tuple(reversed(range(m))))
    for level in range(3):
        for i in range(m):
            j=(i+1)%m
            faces.append((level*m+i,level*m+j,(level+1)*m+j,(level+1)*m+i))
    faces.append(tuple(range(3*m,4*m)))
    return vertices,faces,False


def prototype(shape):
    if shape == "pearls":
        return sphere_mesh(.80,.80,.80)
    if shape == "rings":
        return ring_mesh()
    if shape == "petals":
        return sphere_mesh(.43,.92,.23)
    if shape == "rods":
        return sphere_mesh(.32,.91,.32)
    if shape == "tiles":
        # Octagonal corners give larger tiles a small handmade bevel.
        return prism_mesh([(-.56,-.36),(-.36,-.56),(.36,-.56),(.56,-.36),
                           (.56,.36),(.36,.56),(-.36,.56),(-.56,.36)], .40)
    if shape == "shards":
        return prism_mesh([(-.78,-.30),(.43,-.54),(.81,.03),(.03,.83)], .44)
    raise ValueError(shape)


def place_ornaments(surface, cfg, style, candy_mats, scene):
    """Sample the actual icing surface and assemble one editable topping mesh.

    Each ornament uses a tangent frame and a conservative bounding sphere.
    Rejection sampling avoids obvious intersections; it is not a physics sim.
    """
    rng = random.Random(cfg.SEED+891)
    templates = {shape: prototype(shape) for shape in ORNAMENTS}
    vertices, faces, face_materials, smooth_flags = [], [], [], []
    placed = []
    for attempt in range(max(1, DECORATION_COUNT*160)):
        if len(placed) >= DECORATION_COUNT:
            break
        shape = rng.choice(ORNAMENTS) if style == "mixed" else style
        verts, polys, smooth = templates[shape]
        size = DECORATION_RADIUS*rng.uniform(1-DECORATION_VARIATION,1+DECORATION_VARIATION)
        # Concentrate larger candy on the top of the icing, not near drips.
        u, v = rng.uniform(0,TAU), rng.uniform(.55,math.pi-.55)
        lo,hi = surface.bounds(u)
        if not lo+.18 < v < hi-.18:
            continue
        # Approximate area weighting avoids oversampling the inside rim.
        if rng.random() > (cfg.MAJOR_RADIUS+cfg.MINOR_RADIUS*math.cos(v))/(cfg.MAJOR_RADIUS+cfg.MINOR_RADIUS):
            continue
        p = surface.point(u,v,True)
        normal = surface.normal(u,v)
        # Bounding radius over the template in 3D, allowing a uniform gap.
        radius = max(math.sqrt(x*x+y*y+z*z) for x,y,z in verts)*size
        if any((p-q).length < radius+r+DECORATION_GAP for q,r in placed):
            continue
        tangent = normal.cross(Vector((0,0,1)))
        if tangent.length < .001:
            tangent = normal.cross(Vector((1,0,0)))
        tangent.normalize()
        bitangent = normal.cross(tangent).normalized()
        theta = rng.uniform(0,TAU)
        a = math.cos(theta)*tangent + math.sin(theta)*bitangent
        b = normal.cross(a).normalized()
        # The lowest point of the prototype touches the icing.
        lift = -min(z for x,y,z in verts)*size + .003
        center = p + normal*lift
        base = len(vertices)
        for x,y,z in verts:
            vertices.append(tuple(center+size*(a*x+b*y+normal*z)))
        mat_index = rng.randrange(len(candy_mats))
        for poly in polys:
            faces.append(tuple(base+j for j in poly))
            face_materials.append(mat_index)
            smooth_flags.append(smooth)
        placed.append((p,radius))
    mesh = bpy.data.meshes.new(f"{style} | surface ornaments")
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    for mat in candy_mats:
        mesh.materials.append(mat)
    for poly, idx, smooth in zip(mesh.polygons, face_materials, smooth_flags):
        poly.material_index = idx
        poly.use_smooth = smooth
    obj = bpy.data.objects.new(f"03 | {style.title()} decorations",mesh)
    scene.collection.objects.link(obj)
    obj["decoration_style"] = style
    obj["decoration_count"] = len(placed)
    return obj,len(placed)


def pipe_stripes(glaze, cfg, palette, scene):
    """Ray-project parallel icing strokes onto the glaze and split at the hole.

    Each uninterrupted run is a bevelled 3D curve. The curve is editable
    independently of the glaze, and joins the existing specimen parent.
    """
    mesh = glaze.data
    bvh = BVHTree.FromPolygons([v.co.copy() for v in mesh.vertices],
                               [tuple(p.vertices) for p in mesh.polygons])
    curve = bpy.data.curves.new("Piped icing | stripe paths", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = STRIPE_RADIUS
    curve.bevel_resolution = 4
    curve.use_fill_caps = True
    if STRIPE_COLOUR_RULE == "cream":
        colours = ["#FFF5E1"]
    elif STRIPE_COLOUR_RULE == "custom":
        colours = [STRIPE_HEX]
    elif STRIPE_COLOUR_RULE == "accent":
        colours = palette["sprinkles"][:1]
    else:
        colours = palette["sprinkles"]
    for i, colour in enumerate(colours):
        mat, shader = materials.base(f"Piped icing | {i+1} | {colour}", colour, .34)
        shader.inputs["Coat Weight"].default_value = .14
        curve.materials.append(mat)
    angle = math.radians(STRIPE_ANGLE)
    along = Vector((math.cos(angle), math.sin(angle), 0))
    across = Vector((-math.sin(angle), math.cos(angle), 0))
    radius = cfg.MAJOR_RADIUS + cfg.MINOR_RADIUS + .12
    half_span = radius * .83
    sample_count = max(100, math.ceil(2*(radius+.13)/.016))
    rng = random.Random(cfg.SEED+614)
    phase = rng.uniform(0, TAU)
    segments = 0
    actual_lines = 0

    def write_run(run, index):
        # Do not turn a few isolated hits at the edge into tiny icing dots.
        if len(run) < 4:
            return False
        spline = curve.splines.new("POLY")
        spline.points.add(len(run)-1)
        distance = [0.]
        for a,b in zip(run,run[1:]):
            distance.append(distance[-1]+(b-a).length)
        if distance[-1] < STRIPE_RADIUS * 2:
            curve.splines.remove(spline)
            return False
        for k,(point,co) in enumerate(zip(spline.points,run)):
            point.co = (*co,1)
            # Smoothly taper the physical ends of the icing.
            end = min(distance[k],distance[-1]-distance[k])
            point.radius = .18 + .82*min(1,end/(STRIPE_RADIUS*1.6))
        spline.material_index = index % len(colours)
        return True

    for i in range(STRIPE_COUNT):
        offset = 0 if STRIPE_COUNT == 1 else -half_span+2*half_span*i/(STRIPE_COUNT-1)
        run = []
        before = segments
        for j in range(sample_count+1):
            t = -radius-.13 + 2*(radius+.13)*j/sample_count
            ripple = STRIPE_WAVE*math.sin(t/radius*math.pi*2+phase)
            xy = along*t + across*(offset+ripple)
            hit, normal, _, _ = bvh.ray_cast(Vector((xy.x,xy.y,radius*3)),Vector((0,0,-1)),radius*6)
            # Vertical rays miss the hole. Restrict steep walls so icing
            # drapes visibly over the top but never bridges empty space.
            if hit is not None and normal.z > .12:
                p = hit + normal*(STRIPE_RADIUS*.62)
                if run and (p-run[-1]).length > STRIPE_RADIUS*2.2:
                    segments += int(write_run(run,i))
                    run = []
                run.append(p)
            else:
                segments += int(write_run(run,i))
                run = []
        segments += int(write_run(run,i))
        actual_lines += int(segments > before)
    obj = bpy.data.objects.new("03 | Piped icing stripes",curve)
    scene.collection.objects.link(obj)
    obj["decoration_style"] = "stripes"
    obj["decoration_count"] = segments
    obj["stripe_lines"] = actual_lines
    obj["stripe_colours"] = ", ".join(colours)
    return obj,segments


def move_to(obj, collection):
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    collection.objects.link(obj)


def build():
    validate()
    scene = studio.new_scene()
    scene.name = f"DERAILED | Donut Composer | {LAYOUT}"
    rng = random.Random(SEED)
    scales = [rng.uniform(1-SIZE_VARIATION,1+SIZE_VARIATION) for _ in range(DONUT_COUNT)]
    rotations = [math.radians(rng.uniform(-ROTATION_VARIATION,ROTATION_VARIATION)) for _ in scales]
    # Compute the footprint for the widest actual topping in this collection.
    styles = decoration_styles(DONUT_COUNT)
    extra = max(2*STRIPE_RADIUS if style == "stripes" else
                1.2*DECORATION_RADIUS*(1+DECORATION_VARIATION) if style in (*ORNAMENTS, "mixed") else
                0 for style in styles)
    footprint = (config.MAJOR_RADIUS+config.MINOR_RADIUS+.18+extra)*max(scales)
    positions = arrange(DONUT_COUNT,2*footprint+EDGE_GAP)
    shared_dough = materials.dough()
    records = []
    for i,((x,y),scale,angle) in enumerate(zip(positions,scales,rotations)):
        cfg = SimpleNamespace(**{k:v for k,v in vars(config).items() if k.isupper()})
        cfg.SEED, cfg.SPRINKLE_COUNT = SEED+i*104729, SPRINKLE_COUNT
        palette = palette_for(i,DONUT_COUNT)
        style = styles[i]
        label = f"{i+1:02} | {palette['name']} | {style}"
        group = bpy.data.collections.new(label)
        scene.collection.children.link(group)
        root = bpy.data.objects.new(label,None)
        group.objects.link(root)
        root.empty_display_type = "PLAIN_AXES"
        root.location,root.scale,root.rotation_euler = (x,y,0),(scale,)*3,(0,0,angle)
        surface = donut_surface.DonutSurface(cfg)
        body = dough.build(scene,surface,shared_dough)
        glaze = icing.build(scene,surface,materials.icing(palette))
        objects = [body,glaze]
        placed = 0
        if style == "stripes":
            candy,placed = pipe_stripes(glaze,cfg,palette,scene)
            objects.append(candy)
        elif style != "none":
            candy_mats = materials.sprinkles(palette)
            if style == "sprinkles":
                candy,placed = sprinkles.build(scene,surface,cfg,candy_mats)
            else:
                candy,placed = place_ornaments(surface,cfg,style,candy_mats,scene)
            objects.append(candy)
        # Put all parts under one transform so the donut is easily movable.
        for obj in objects:
            move_to(obj,group)
            obj.parent = root
        ground = min(v.co.z for v in body.data.vertices)
        root.location.z = -ground*scale+.005
        root["seed"],root["icing_hex"],root["decoration_count"] = cfg.SEED,palette["icing"],placed
        records.append({"name":label,"seed":cfg.SEED,"icing":palette["icing"],
                        "accents":palette["sprinkles"],"style":style,"count":placed,
                        "position":[x,y],"scale":scale,"rotation_deg":math.degrees(angle)})
        if style == "stripes":
            records[-1].update(stripe_lines=candy["stripe_lines"],
                               stripe_segments=placed, stripe_colours=candy["stripe_colours"],
                               stripe_radius=STRIPE_RADIUS, stripe_angle=STRIPE_ANGLE,
                               stripe_wave=STRIPE_WAVE)
        print(f"Composer {i+1:02}/{DONUT_COUNT}: {palette['icing']} | {style} | {placed}")
    setup_studio(scene,positions,footprint)
    scene["composer_seed"],scene["composer_layout"],scene["composer_palette"] = SEED,LAYOUT,PALETTE_MODE
    # The scene always opens ready to frame and render; rendering is optional.
    folder = ROOT/"renders"/"donut-composer"
    folder.mkdir(parents=True,exist_ok=True)
    stem = TAKE+("-preview" if PREVIEW else "")
    image = folder/(stem+".png")
    scene.render.filepath = str(image)
    if RENDER_STILL:
        if not OVERWRITE and image.exists():
            print(f"Existing render preserved: {image}. Change TAKE or enable OVERWRITE.")
        else:
            bpy.ops.render.render(write_still=True,scene=scene.name)
            import json
            image.with_suffix(".json").write_text(json.dumps({
                "seed":SEED,"layout":LAYOUT,"palette_mode":PALETTE_MODE,
                "background":BACKGROUND_HEX,"resolution":config.OUTPUT_PRESETS[OUTPUT_PRESET],
                "preview":PREVIEW,"specimens":records},indent=2)+"\n",encoding="utf-8")
    print(f"Composer ready: {DONUT_COUNT} donuts | {LAYOUT} | {image}")
    return scene


def setup_studio(scene, positions, footprint):
    xmin,xmax = min(x for x,y in positions)-footprint,max(x for x,y in positions)+footprint
    ymin,ymax = min(y for x,y in positions)-footprint,max(y for x,y in positions)+footprint
    center = Vector(((xmin+xmax)/2,(ymin+ymax)/2,.55))
    span = max(xmax-xmin,ymax-ymin)
    floor_mesh = bpy.data.meshes.new("Composer | studio floor")
    r = max(40,span*4)
    floor_mesh.from_pydata([(-r,-r,0),(r,-r,0),(r,r,0),(-r,r,0)],[],[(0,1,2,3)])
    floor_mesh.update()
    floor = bpy.data.objects.new("Studio | backdrop",floor_mesh)
    scene.collection.objects.link(floor)
    floor_mesh.materials.append(materials.base("Composer | background",BACKGROUND_HEX,.78)[0])
    camera_data = bpy.data.cameras.new("Composer | orthographic")
    camera_data.type = "ORTHO"
    camera = bpy.data.objects.new("Studio | camera",camera_data)
    scene.collection.objects.link(camera)
    e = math.radians(CAMERA_ELEVATION)
    camera.location = center+Vector((0,-math.cos(e),math.sin(e)))*max(20,span*2)
    if CAMERA_ELEVATION == 90:
        camera.rotation_euler = (0,0,0)
    else:
        studio.aim(camera,center)
    camera_data.clip_end = max(100,span*6)
    scene.camera = camera
    w,h = config.OUTPUT_PRESETS[OUTPUT_PRESET]
    aspect = w/h
    # Project the composition's conservative bounding box into camera space.
    # Includes the height of the icing and large decorations for oblique shots.
    inverse = camera.rotation_euler.to_quaternion().inverted()
    projected = [inverse@(Vector((x,y,z))-center)
                 for x in (xmin,xmax) for y in (ymin,ymax)
                 for z in (0,(1.25+2*max(STRIPE_RADIUS, DECORATION_RADIUS*(1+DECORATION_VARIATION)))*(1+SIZE_VARIATION))]
    screen_w = max(p.x for p in projected)-min(p.x for p in projected)
    screen_h = max(p.y for p in projected)-min(p.y for p in projected)
    camera_data.ortho_scale = CAMERA_MARGIN*max(screen_w,screen_h*aspect) if aspect>=1 else CAMERA_MARGIN*max(screen_w/aspect,screen_h)
    # Light power and size track stage size so the palette reads consistently.
    k = max(1,span/8)
    studio.area(scene,"Studio | key",center+Vector((-4,-5,8))*k,1300*k*k,5*k,(1,.94,.88),center)
    studio.area(scene,"Studio | fill",center+Vector((5,-1,6))*k,700*k*k,7*k,(.85,.94,1),center)
    studio.area(scene,"Studio | rim",center+Vector((1,6,7))*k,1050*k*k,6*k,(1,.96,.88),center)
    world = bpy.data.worlds.new("Composer | world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = .28
    scene.world = world
    scene.render.engine = "CYCLES"
    scene.cycles.samples = min(24,CYCLES_SAMPLES) if PREVIEW else CYCLES_SAMPLES
    scene.cycles.use_denoising = DENOISE
    scene.render.resolution_x,scene.render.resolution_y = w,h
    scene.render.resolution_percentage = 50 if PREVIEW else 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"


if __name__ == "__main__":
    build()
