"""Weather Donuts / Rain & Light — run this external file in Blender.

Reads local data/refined/daily_weather.json. Builds a NEW scene, leaving
other scenes untouched. F12 renders the active scene; no automatic .blend save.
"""
from pathlib import Path
import sys
import math
import importlib
from types import SimpleNamespace

import bpy
from mathutils import Vector

# ── Artist controls ──────────────────────────────────────────────────────
YEAR = 2025
CITY_IDS = ("victoria", "vancouver")  # order in the portrait
RAIN_CAP_MM = None        # None = maximum across selected city-years; set a
                          # fixed mm cap for comparisons with future artworks
RAIN_MAPPING = "sqrt"     # sqrt emphasizes light rain; "linear" is proportional
LAYOUT = "portrait"       # portrait (stacked) or landscape (side by side)
PREVIEW = True
ENGINE = "CYCLES"         # or "BLENDER_EEVEE_NEXT" (Blender 4.3+)
AUTO_RENDER = False       # True writes a PNG immediately
DENOISE = True            # False if your Blender build lacks denoising support
SHOW_LABELS = True
SHOW_MONTH_TICKS = True
SUNSHINE_ACCENT = False  # optional warm tint from sunshine/daylight ratio
BACKGROUND = "#153A40"
GLAZE = "#F6DDB0"
RAIN = "#176BA4"
MISSING = "#C65D80"
LABEL = "#E6E9DE"
COLOR_MANAGEMENT = "Khronos PBR Neutral"
SEED = 42                # same subtle baked shape for every city

# ── Load the R contract and reuse the original donut toolkit ─────────────
def script_dir():
    # Blender's Text Editor may set __file__ to an internal text name.
    path = Path(globals().get("__file__", "")).expanduser()
    if path.is_file():
        return path.resolve().parent
    space = getattr(bpy.context, "space_data", None)
    text = getattr(space, "text", None)
    if text and text.filepath:
        return Path(bpy.path.abspath(text.filepath)).resolve().parent
    raise RuntimeError("Open build_weather_donuts.py from disk in Blender first.")

HERE = script_dir()
for p in (HERE.parent / "donut-revisited", HERE):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import weather_data as wd
import donut_surface
import dough
import materials
import studio
for module in (wd, donut_surface, dough, materials, studio):
    importlib.reload(module)

DATA_PATH = HERE / "data" / "refined" / "daily_weather.json"
CFG = SimpleNamespace(SEED=SEED, MAJOR_RADIUS=1.0, MINOR_RADIUS=.38,
                      DOUGH_IRREGULARITY=.024, ICING_DRIP_STRENGTH=0)
CROWN = math.pi / 2
INNER_END = CROWN + 1.32
STEPS_PER_DAY = 4
CROSS_STEPS = 32


def make_mesh(collection, name, vertices, faces, mats):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    for mat in mats:
        mesh.materials.append(mat)
    for face in mesh.polygons:
        face.use_smooth = True
    return obj


def outer_edge(hours):
    fraction = wd.daylight_width(hours)
    # An icing crown remains for unknown or zero daylight. Additional
    # outer radial reach is proportional to daylight on a shared 0–24h scale.
    reach = .10 + .87 * (fraction if fraction is not None else 0)
    return CROWN - math.asin(reach)


def glaze_materials():
    regular = materials.base("Weather | honey glaze", GLAZE, .3)[0]
    missing = materials.base("Weather | missing daylight", MISSING, .46)[0]
    sunny = []
    if SUNSHINE_ACCENT:
        # Use linear RGB interpolation from cool glaze to golden sunlight.
        a, b = materials.linear_rgba(GLAZE), materials.linear_rgba("#F8B34E")
        for i in range(9):
            mat, bsdf = materials.base(f"Weather | sunshine {i}/8", GLAZE, .3)
            rgba = tuple(x + i / 8 * (y - x) for x, y in zip(a, b))
            mat.diffuse_color = rgba
            bsdf.inputs["Base Color"].default_value = rgba
            sunny.append(mat)
    return [regular, missing, *sunny]


def icing(collection, surface, rows, mats):
    n = len(rows)
    nu = n * STEPS_PER_DAY
    nv = CROSS_STEPS + 1
    vertices, faces = [], []
    # Sample from half a day before Jan 1, with exact values at day centres.
    # Interpolate between neighbouring known values; do not invent unknowns.
    for i in range(nu):
        d = i / STEPS_PER_DAY - .5
        left = math.floor(d)
        a, b = rows[left % n]["daylight_hours"], rows[(left + 1) % n]["daylight_hours"]
        t = d - left
        if a is None or b is None:
            hours = rows[math.floor(d + .5) % n]["daylight_hours"]
        else:
            hours = a + (b - a) * t
        u = wd.day_angle(d, n)
        outer = outer_edge(hours)
        for j in range(nv):
            v = outer + (INNER_END - outer) * j / CROSS_STEPS
            vertices.append(surface.point(u, v, icing=True))
    for i in range(nu):
        k = (i + 1) % nu
        for j in range(nv - 1):
            # u decreases, so reverse winding to point normals outward.
            faces.append((i*nv+j, i*nv+j+1, k*nv+j+1, k*nv+j))
    obj = make_mesh(collection, "02 | Daylight glaze", vertices, faces, mats)
    for face in obj.data.polygons:
        row = rows[(face.index // CROSS_STEPS) // STEPS_PER_DAY]
        h, sun = row["daylight_hours"], row["sunshine_hours"]
        face.material_index = (1 if h is None else
                               2 + round(8 * min(sun / h, 1))
                               if SUNSHINE_ACCENT and sun is not None and h > 0
                               else 0)
    solid = obj.modifiers.new("Glaze thickness", "SOLIDIFY")
    solid.thickness = .032
    solid.offset = -1
    return obj


def strokes(collection, name, paths, mat, radius):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 3
    cu.use_fill_caps = True
    for path in paths:
        spline = cu.splines.new("POLY")
        spline.points.add(len(path) - 1)
        for point, xyz in zip(spline.points, path):
            point.co = (*xyz, 1)
    obj = bpy.data.objects.new(name, cu)
    collection.objects.link(obj)
    cu.materials.append(mat)
    return obj


def rainfall(collection, surface, rows, cap, rain_mat, missing_mat):
    wet, unknown = [], []
    for i, row in enumerate(rows):
        fraction = wd.rain_fraction(row["rain_mm"], cap, RAIN_MAPPING)
        if fraction == 0:
            continue
        u = wd.day_angle(i, len(rows))
        # Every mark starts on the crown, extending inward with radial reach
        # proportional to the selected rain mapping. No marks for dry days.
        reach = .86 * fraction if fraction is not None else .13
        start = .10
        path = []
        for j in range(13):
            v = CROWN + math.asin(start + reach * j / 12)
            p = surface.point(u, v, icing=True) + .008 * surface.normal(u, v)
            path.append(p)
        (unknown if fraction is None else wet).append(path)
    if wet:
        strokes(collection, "03 | Rainfall strokes", wet, rain_mat, .006)
    if unknown:
        strokes(collection, "04 | Unknown rainfall", unknown, missing_mat, .006)


def text_obj(scene, body, loc, size, mat):
    curve = bpy.data.curves.new(body, "FONT")
    curve.body = body
    curve.size = size
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.materials.append(mat)
    obj = bpy.data.objects.new(body, curve)
    scene.collection.objects.link(obj)
    obj.location = loc
    return obj


def setup_studio(scene, centers, label_mat, cap):
    wide = LAYOUT == "landscape"
    extent = max(abs(x if wide else y) for x, y in centers) + 1.72
    # Largest camera dimension is the long axis. Keep equal scale per donut.
    # For 2 cities, 1080 x 1920 / 1920 x 1080 works; other counts use
    # a custom aspect ratio so they never crop.
    short_span = 4.25
    long_px = max(1920, round(1080 * (2*extent + .55) / short_span))
    long_px += long_px % 2
    scene.render.resolution_x, scene.render.resolution_y = (
        (long_px, 1080) if wide else (1080, long_px))
    camera = bpy.data.cameras.new("Weather | orthographic")
    camera.type = "ORTHO"
    camera.ortho_scale = long_px / 1080 * short_span
    obj = bpy.data.objects.new("Weather | camera", camera)
    scene.collection.objects.link(obj)
    obj.location = (0, 0, 15)
    obj.rotation_euler = (0, 0, 0)
    scene.camera = obj
    floor_mat = materials.base("Weather | deep teal paper", BACKGROUND, .83)[0]
    make_mesh(scene.collection, "Studio | ground",
              [(-100,-100,-.01),(100,-100,-.01),(100,100,-.01),(-100,100,-.01)],
              [(0,1,2,3)], [floor_mat])
    studio.area(scene, "Studio | softbox", (-3, 4, 7), 1400, 5, (1,.93,.83), (0,0,0))
    studio.area(scene, "Studio | fill", (4,-2,5), 500, 4, (.8,.92,1), (0,0,0))
    world = bpy.data.worlds.new("Weather | world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = .25
    scene.world = world
    scene.render.engine = ENGINE
    if ENGINE == "CYCLES":
        scene.cycles.samples = 16 if PREVIEW else 96
        scene.cycles.use_denoising = DENOISE
    scene.render.resolution_percentage = 50 if PREVIEW else 100
    scene.render.image_settings.file_format = "PNG"
    try:
        scene.view_settings.view_transform = COLOR_MANAGEMENT
    except (TypeError, ValueError):
        print(f"{COLOR_MANAGEMENT} unavailable; using AgX.")
        scene.view_settings.view_transform = "AgX"
    if SHOW_LABELS:
        half_y = camera.ortho_scale / 2 if not wide else short_span / 2
        text_obj(scene, "RAIN / LIGHT", (0, half_y-.23, .005), .15, label_mat)
        text_obj(scene, f"{YEAR}  ·  RAIN SCALE  0–{cap:.1f} mm ({RAIN_MAPPING})",
                 (0, -half_y+.21, .005), .087, label_mat)


def build():
    if LAYOUT not in ("portrait", "landscape"):
        raise ValueError("LAYOUT must be portrait or landscape.")
    if RAIN_MAPPING not in ("sqrt", "linear"):
        raise ValueError("RAIN_MAPPING must be sqrt or linear.")
    payload, groups = wd.load_year(DATA_PATH, YEAR, CITY_IDS)
    cap = wd.rain_scale(groups, RAIN_CAP_MM)
    scene = bpy.data.scenes.new(f"Weather Donuts | {YEAR} | {LAYOUT}")
    if bpy.context.window:
        bpy.context.window.scene = scene
    surface = donut_surface.DonutSurface(CFG)
    dough_mat = materials.dough()
    mats = glaze_materials()
    rain_mat = materials.base("Weather | blue rain", RAIN, .31)[0]
    missing_mat = materials.base("Weather | unknown rain", MISSING, .5)[0]
    label_mat = materials.base("Weather | typography", LABEL, .8)[0]
    spacing = 3.28
    centers = []
    for i, (city_id, rows) in enumerate(groups.items()):
        offset = (i - (len(groups) - 1)/2) * spacing
        x, y = (offset, 0) if LAYOUT == "landscape" else (0, -offset)
        centers.append((x,y))
        collection = bpy.data.collections.new(f"{rows[0]['city']} | {YEAR}")
        scene.collection.children.link(collection)
        parent = bpy.data.objects.new(f"{city_id} | city-year", None)
        collection.objects.link(parent)
        parent.location = (x, y, 0)
        parent["city_id"] = city_id
        parent["year"] = YEAR
        parent["days"] = len(rows)
        parent["rain_cap_mm"] = cap
        parent["rain_mapping"] = RAIN_MAPPING
        parent["source"] = str(payload["source"])
        baked = dough.build(scene, surface, dough_mat, nu=384, nv=96)
        collection.objects.link(baked)
        scene.collection.objects.unlink(baked)
        icing(collection, surface, rows, mats)
        rainfall(collection, surface, rows, cap, rain_mat, missing_mat)
        if SHOW_MONTH_TICKS:
            paths = []
            for j, row in enumerate(rows):
                if row["date"].endswith("-01"):
                    u = wd.day_angle(j, len(rows))
                    paths.append([(r * math.cos(u), r * math.sin(u), .005)
                                  for r in (1.49, 1.59 if j == 0 else 1.53)])
            strokes(collection, "05 | Month ticks (Jan longest)", paths, label_mat, .008)
        for obj in list(collection.objects):
            if obj != parent:
                obj.parent = parent
        if SHOW_LABELS:
            text_obj(scene, rows[0]["city"], (x,y+.05,.006), .18, label_mat)
            text_obj(scene, str(YEAR), (x,y-.13,.006), .10, label_mat)
        rain_values = [r["rain_mm"] for r in rows if r["rain_mm"] is not None]
        clipped = sum(v > cap for v in rain_values)
        print(f"{city_id}: {len(rows)} days | {sum(v > 0 for v in rain_values)} rainy | "
              f"{len(rows)-len(rain_values)} unknown rain | {clipped} capped")
    setup_studio(scene, centers, label_mat, cap)
    output = HERE / "renders" / str(YEAR)
    output.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(output / (
        f"{'-'.join(CITY_IDS)}-{LAYOUT}-{RAIN_MAPPING}" + ("-preview" if PREVIEW else "") + ".png"))
    scene["data_path"] = str(DATA_PATH)
    scene["rain_cap_mm"] = cap
    print(f"Weather Donuts ready. Shared rain scale: {cap:.3f} mm. F12 to render.")
    if AUTO_RENDER:
        bpy.ops.render.render(write_still=True, scene=scene.name)
    return scene


if __name__ == "__main__":
    build()
