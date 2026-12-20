"""Anatomy of a Donut — editable exploded-view technical illustration.

Open this external file in Blender's Text Editor and Run Script. The
scientific-looking plate explains the digital model, not baking chemistry.
"""
import importlib
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import bpy
from mathutils import Vector

# Art direction ------------------------------------------------------------
FLAVOUR = "Classic Chocolate"
SEED = 20261219
VIEW_MODE = "exploded"           # exploded | assembled
LAYER_SPACING = 2.2              # vertical separation in Blender units
SHOW_LABELS = True
BACKGROUND_HEX = "#F3EADD"
INK_HEX = "#342C27"
OUTPUT_PRESET = "instagram_portrait"
PREVIEW = False                  # 540 x 720, 24 samples
RENDER_STILL = False             # F12 when ready, or True to render to disk
SAVE_SCENE = False               # optional local editable .blend
TAKE = "anatomy-001"
TITLE_FONT = None                # optional absolute path to a serif .ttf/.otf
LABEL_FONT = None                # optional absolute path to a sans-serif font

text = getattr(bpy.context.space_data, "text", None)
ROOT = (Path(bpy.path.abspath(text.filepath)).resolve().parent
        if text and text.filepath else Path(__file__).resolve().parent)
sys.path.insert(0, str(ROOT))
import config, donut_surface, materials, dough, icing, sprinkles, studio
for module in (config, donut_surface, materials, dough, icing, sprinkles, studio):
    importlib.reload(module)


def ink(name, colour):
    """An unlit material for legible, camera-facing typography and rules."""
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = materials.linear_rgba(colour)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = mat.diffuse_color
    out = nodes.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(emission.outputs[0], out.inputs["Surface"])
    return mat


def load_font(explicit, candidates):
    if explicit:
        return bpy.data.fonts.load(str(Path(explicit).expanduser()), check_existing=True)
    for candidate in candidates:
        if Path(candidate).exists():
            return bpy.data.fonts.load(candidate, check_existing=True)
    return bpy.data.fonts.get("Bfont")


def collection(scene, name):
    coll = bpy.data.collections.new(name)
    scene.collection.children.link(coll)
    return coll


def move_to(obj, coll):
    for previous in list(obj.users_collection):
        previous.objects.unlink(obj)
    coll.objects.link(obj)


def base_torus(scene, cfg, material):
    """Ideal reference torus: same radii and flattened Z as the baked mesh."""
    nu, nv = 48, 16
    vertices, faces = [], []
    for i in range(nu):
        u = math.tau * i / nu
        for j in range(nv):
            v = math.tau * j / nv
            r = cfg.MAJOR_RADIUS + cfg.MINOR_RADIUS * math.cos(v)
            vertices.append((r * math.cos(u), r * math.sin(u),
                             cfg.MINOR_RADIUS * (.94 + .84 * math.sin(v))))
            faces.append((i*nv+j, ((i+1)%nu)*nv+j,
                          ((i+1)%nu)*nv+(j+1)%nv, i*nv+(j+1)%nv))
    mesh = bpy.data.meshes.new("Reference | regular torus topology")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("04 | Reference torus (not a physical layer)", mesh)
    scene.collection.objects.link(obj)
    mesh.materials.append(material)
    wire = obj.modifiers.new("Topology demonstration", "WIREFRAME")
    wire.thickness = .009
    wire.use_even_offset = True
    return obj


def build():
    if VIEW_MODE not in ("exploded", "assembled"):
        raise ValueError("VIEW_MODE must be exploded or assembled.")
    if LAYER_SPACING < 1.9:
        raise ValueError("Use LAYER_SPACING >= 1.9 to avoid overlapping layers.")
    cfg = SimpleNamespace(**{k: v for k, v in vars(config).items() if k.isupper()})
    cfg.PALETTE, cfg.SEED = FLAVOUR, SEED
    palette = materials.read_palette(FLAVOUR)
    recipe = palette.get("decoration", {})
    for key, setting in (("count", "SPRINKLE_COUNT"), ("style", "SPRINKLE_STYLE"),
                         ("radius", "SPRINKLE_RADIUS")):
        if key in recipe:
            setattr(cfg, setting, recipe[key])
    if cfg.SPRINKLE_COUNT <= 0:
        raise ValueError("The anatomy plate requires a decorated flavour with sprinkles.")
    surface = donut_surface.DonutSurface(cfg)
    scene = studio.new_scene()
    scene.name = "DERAILED | Anatomy of a Donut"
    scene["palette"], scene["seed"] = FLAVOUR, SEED
    exploded = VIEW_MODE == "exploded"
    geometry = collection(scene, "01 | Editable donut components")
    reference = collection(scene, "02 | Reference geometry")
    annotation = collection(scene, "03 | Editorial annotations")
    stage = collection(scene, "04 | Studio")
    dark = ink("Plate | dark ink", INK_HEX)
    muted = ink("Plate | muted ink", "#554B41")
    rule = ink("Plate | guide ink", "#A79784")
    paper = ink("Plate | warm paper", BACKGROUND_HEX)
    wire_mat, _ = materials.base("Reference | bronze wire", "#837568", .63)
    baked = dough.build(scene, surface, materials.dough())
    glaze_mat = materials.icing(palette)
    # Slightly softer highlights for the technical plate, without changing
    # the shared material recipe used by build.py and the batch bakery.
    shader = glaze_mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = .38
    shader.inputs["Coat Weight"].default_value = .12
    glaze = icing.build(scene, surface, glaze_mat)
    candy, count = sprinkles.build(scene, surface, cfg, materials.sprinkles(palette))
    if not count:
        raise RuntimeError("No sprinkles could be placed; check the geometry and count.")
    scene["sprinkle_count"] = count
    for obj in (baked, glaze, candy):
        move_to(obj, geometry)
    if exploded:
        wire = base_torus(scene, cfg, wire_mat)
        move_to(wire, reference)
        for i, obj in enumerate((wire, baked, glaze, candy)):
            obj.location.z = i * LAYER_SPACING
    # Orthographic camera: vertical stack reads clearly without perspective.
    target = Vector((1.15 if exploded else 0, 0,
                     1.5 * LAYER_SPACING + .79 if exploded else .55))
    elevation = math.radians(25 if exploded else 43)
    cam_data = bpy.data.cameras.new("Anatomy | orthographic camera")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = max(11.6, 3 * LAYER_SPACING * math.cos(elevation) + 5.6) if exploded else 7.8
    cam = bpy.data.objects.new("Anatomy | camera", cam_data)
    stage.objects.link(cam)
    cam.location = target + Vector((0, -math.cos(elevation), math.sin(elevation))) * 20
    studio.aim(cam, target)
    scene.camera = cam
    q = cam.rotation_euler.to_quaternion()
    width, height = cfg.OUTPUT_PRESETS[OUTPUT_PRESET]
    h = cam_data.ortho_scale / max(1, width / height)
    w = h * width / height
    # Scale annotations with layout, in camera-space; no shadows from labels.
    def screen(x, y, depth=4):
        return cam.location + q @ Vector((x, y, -depth))

    def project(p):
        c = q.inverted() @ (Vector(p) - cam.location)
        return c.x, c.y

    def overlay(obj):
        obj.visible_shadow = False
        obj.visible_diffuse = False
        obj.visible_glossy = False
        obj.visible_transmission = False

    def line(name, coords, mat=rule, thickness=.006):
        curve = bpy.data.curves.new(name, "CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = thickness
        curve.bevel_resolution = 2
        spline = curve.splines.new("POLY")
        spline.points.add(len(coords)-1)
        for pt, (x, y) in zip(spline.points, coords):
            pt.co = (*screen(x, y, 4.2), 1)
        obj = bpy.data.objects.new(name, curve)
        annotation.objects.link(obj)
        curve.materials.append(mat)
        overlay(obj)
        return obj

    serif = load_font(TITLE_FONT, [
        "/System/Library/Fonts/Supplemental/Georgia.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"])
    sans = load_font(LABEL_FONT, [
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"])

    def label(name, body, x, y, size, mat=dark, font=sans):
        data = bpy.data.curves.new(name, "FONT")
        data.body = body
        data.font = font
        data.size = size
        data.space_line = 1.15
        data.align_y = "TOP_BASELINE"
        obj = bpy.data.objects.new(name, data)
        annotation.objects.link(obj)
        data.materials.append(mat)
        obj.location = screen(x, y)
        obj.rotation_euler = cam.rotation_euler
        overlay(obj)
        return obj

    # A camera-facing paper backdrop behind the geometry (no horizon line).
    mesh = bpy.data.meshes.new("Plate | backdrop")
    mesh.from_pydata([screen(x, y, 38) for x, y in
                     [(-w, -h), (w, -h), (w, h), (-w, h)]], [], [(0, 1, 2, 3)])
    mesh.update()
    backdrop = bpy.data.objects.new("Plate | background", mesh)
    stage.objects.link(backdrop)
    mesh.materials.append(paper)
    overlay(backdrop)

    if SHOW_LABELS:
        left, right = -w/2 + .44, w/2 - .44
        top, bottom = h/2, -h/2
        label("Kicker", "DERAILED  /  PROCEDURAL STUDIES", left, top-.47, .17, muted)
        label("Title", "Anatomy of a Donut", left, top-1.06, .65 if exploded else .39, dark, serif)
        label("Subtitle", f"{FLAVOUR.upper()}  /  DIGITAL CONSTRUCTION", left, top-1.45, .18, muted)
        line("Header rule", [(left, top-1.68), (right, top-1.68)])
        if exploded:
            # Anchor each leader to an actual point of its corresponding layer.
            # The wireframe is explicitly a construction reference, not edible.
            descriptions = [
                (candy, "01  Sprinkles", f"{count} seeded points\nGeometry Nodes instances"),
                (glaze, "02  Chocolate icing" if FLAVOUR == "Classic Chocolate" else "02  Icing",
                 "Draped parametric surface\nSolidify + rounded edge"),
                (baked, "03  Baked dough", "Irregular toroidal mesh\nProcedural colour + bump"),
                (wire, "04  Reference torus", "Major + minor radius\nConstruction grid"),
            ]
            label_x = .95
            for obj, heading, detail in descriptions:
                vertex = max(obj.data.vertices, key=lambda v: v.co.x)
                # Update-free transform: objects only have translation.
                ax, ay = project(vertex.co + obj.location)
                cy = project(obj.location + Vector((0, 0, .52)))[1]
                line(heading + " | leader", [(ax+.045, ay),
                     (label_x-.30, cy), (label_x-.09, cy)], rule)
                label(heading, heading, label_x, cy+.15, .29)
                label(heading + " | detail", detail, label_x, cy-.20, .225, muted)
            # Dashed vertical registration marks only in the space between layers.
            for i in range(3):
                low = project(Vector((0, 0, i*LAYER_SPACING+.52)))[1]
                high = project(Vector((0, 0, (i+1)*LAYER_SPACING+.52)))[1]
                center = (low + high) / 2
                cx = project((0,0,0))[0]
                for delta in (-.12, .09):
                    line(f"Alignment {i}-{delta}", [(cx, center+delta), (cx, center+delta+.07)], rule, .004)
        line("Footer rule", [(left, bottom+.65), (right, bottom+.65)])
        label("Footer", f"SEED {SEED}   /   PYTHON + GEOMETRY NODES + CYCLES",
              left, bottom+.36, .155, muted)

    mid = target.z
    for name, location, power, size, colour in [
        ("Key", (-4,-6,mid+5), 850, 5.5, (1,.91,.81)),
        ("Fill", (5,-3,mid+2), 450, 5, (.85,.92,1)),
        ("Rim", (0,4,mid+4), 600, 4, (1,.90,.78)),
    ]:
        move_to(studio.area(scene, "Anatomy | "+name, location, power, size, colour,
                            (0,0,mid)), stage)
    world = bpy.data.worlds.new("Anatomy | world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = .35
    scene.world = world
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24 if PREVIEW else cfg.CYCLES_SAMPLES
    scene.cycles.use_denoising = cfg.DENOISE
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 50 if PREVIEW else 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    folder = ROOT / "renders" / "anatomy" / TAKE
    folder.mkdir(parents=True, exist_ok=True)
    slug = f"{FLAVOUR.lower().replace(' ', '-')}-{SEED}-{VIEW_MODE}"
    scene.render.filepath = str(folder / f"{slug}{'-preview' if PREVIEW else ''}.png")
    if bpy.context.window:
        bpy.context.view_layer.objects.active = glaze
        glaze.select_set(True)
    print(f"Anatomy | {FLAVOUR} | {count} sprinkle instances | {VIEW_MODE}")
    if RENDER_STILL:
        bpy.ops.render.render(write_still=True, scene=scene.name)
    if SAVE_SCENE:
        path = ROOT / "scenes" / f"{TAKE}-{slug}.blend"
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            print(f"Not overwriting {path}; use File > Save As or change TAKE.")
        else:
            bpy.ops.wm.save_as_mainfile(filepath=str(path))
    return scene


if __name__ == "__main__":
    build()
