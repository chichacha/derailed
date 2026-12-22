"""Weather Donuts / Rain & Light — run this external file in Blender.

Reads local data/refined/daily_weather.json. Builds a NEW scene, leaving
other scenes untouched. F12 renders the active scene; no automatic .blend save.
"""
from pathlib import Path
import sys
import math
import importlib
import random
import hashlib
from types import SimpleNamespace

import bpy

# ── Artist controls ──────────────────────────────────────────────────────
YEAR = 2025
CITY_IDS = ("victoria", "vancouver")  # order in the portrait
MM_PER_SPRINKLE = 4.0    # shared scale: ~250 candies for 1000 mm of annual rain
SPRINKLE_DISTRIBUTION = "monthly"  # "monthly" or "scattered" (uniform around ring)
SPRINKLE_LENGTH = .050    # slightly smaller candies fit dense rainy months
SPRINKLE_RADIUS = .010
SPRINKLE_GAP = .060       # minimum centre separation
AUTO_FIT_SPRINKLES = True  # retry crowded months with smaller candies, shared across cities
MIN_SPRINKLE_SCALE = .5   # smallest allowed fraction of the configured candy dimensions
MAX_SPRINKLES = 1800     # safety limit; increase mm per sprinkle for very wet cities
SPRINKLE_PALETTE = ("#FFF3D8", "#F6AEC4", "#E4D26A", "#69C6C4", "#4B76A8")
DST_GLITCH = True
GLITCH_STRENGTH = .42     # subtle angular step in glaze edge
GLITCH_WIDTH_DAYS = 3.0  # artistic exaggeration around each transition
DAYLIGHT_DRAPE = .18     # subtle seasonal edge variation; 0 disables it
GLAZE_POLAR = "#779CCB"
GLAZE_EQUATOR = "#FF9D56"
LONGITUDE_TEXTURE = True
DOUGH_PORE_SCALE = (42, 92)  # west to east (artistic, not climatic)
LAYOUT = "portrait"
PREVIEW = True
ENGINE = "CYCLES"
AUTO_RENDER = False
DENOISE = True
SHOW_LABELS = True
SHOW_HEADER = False
SHOW_MONTH_TICKS = False
SHOW_RAIN_TOTAL = False
CITY_FONT = None         # e.g. "/Users/chisato/Library/Fonts/SourceSerif4-Regular.otf"
YEAR_FONT = None         # independent font path; None = Blender built-in
CITY_FONT_SIZE = .19
YEAR_FONT_SIZE = .105
BACKGROUND = "#153A40"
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
                      DOUGH_IRREGULARITY=.065, ICING_DRIP_STRENGTH=.72)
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


def edge_bounds(surface, index, rows, changes):
    n = len(rows)
    u = wd.day_angle(index, n)
    outer, inner = surface.bounds(u)
    outer += .32  # leave a visible baked rim in the overhead composition
    # Daylight stays a subtle secondary influence, rather than a chart edge.
    i = math.floor(index)
    a, b = rows[i % n]["daylight_hours"], rows[(i+1) % n]["daylight_hours"]
    if a is not None and b is not None:
        hours = a + (b-a) * (index-i)
        outer -= DAYLIGHT_DRAPE * (hours - 12) / 12
    for day, delta in changes:
        distance = (index-day+n/2) % n - n/2
        if abs(distance) < GLITCH_WIDTH_DAYS:
            # Short day pulls the edge inward; long day pushes it outward.
            # Deliberate sharp change at date centre, eased on either side.
            edge = (1 - abs(distance)/GLITCH_WIDTH_DAYS)
            outer += (-1 if delta > 0 else 1) * GLITCH_STRENGTH * edge * (1 if distance >= 0 else -.35)
    return max(-1.25, min(.8, outer)), inner


def glaze_material(city, warmth):
    mat, bsdf = materials.base(f"{city} | latitude glaze", GLAZE_POLAR, .27)
    a, b = materials.linear_rgba(GLAZE_POLAR), materials.linear_rgba(GLAZE_EQUATOR)
    rgba = tuple(x + warmth*(y-x) for x,y in zip(a,b))
    mat.diffuse_color = rgba
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Coat Weight"].default_value = .20
    bsdf.inputs["Coat Roughness"].default_value = .28
    return mat


def longitude_dough(city, eastness):
    mat = materials.dough()
    mat.name = f"{city} | longitude dough"
    if LONGITUDE_TEXTURE:
        # Original helper has two independent Noise Texture nodes.
        pores = max((n for n in mat.node_tree.nodes if n.type == "TEX_NOISE"),
                    key=lambda n: n.inputs["Scale"].default_value)
        lo, hi = DOUGH_PORE_SCALE
        pores.inputs["Scale"].default_value = lo+(hi-lo)*eastness
    return mat


def icing(collection, surface, rows, changes, mat):
    n = len(rows)
    nu, nv = n * STEPS_PER_DAY, CROSS_STEPS + 1
    vertices, faces = [], []
    for i in range(nu):
        d = i / STEPS_PER_DAY - .5
        u = wd.day_angle(d, n)
        outer, inner = edge_bounds(surface, d, rows, changes)
        for j in range(nv):
            vertices.append(surface.point(u, outer+(inner-outer)*j/CROSS_STEPS, icing=True))
    for i in range(nu):
        k = (i+1) % nu
        for j in range(nv-1):
            faces.append((i*nv+j, i*nv+j+1, k*nv+j+1, k*nv+j))
    obj = make_mesh(collection, "02 | Geographic glaze", vertices, faces, [mat])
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


def capsule(vertices, faces, center, axis, normal, length, radius):
    """Rounded rod mesh, oriented tangentially to the icing."""
    side = axis.cross(normal).normalized()
    up = side.cross(axis).normalized()
    base = len(vertices)
    sides = 10
    half = max(0, length/2-radius)
    # Single pole at each end avoids degenerate cap faces.
    vertices.append(center-axis*(half+radius))
    for end, angles in ((-1, (-math.pi/3, -math.pi/6, 0)),
                        (1, (0, math.pi/6, math.pi/3))):
        for angle in angles:
            axial = end*half+radius*math.sin(angle)
            radial = radius*math.cos(angle)
            for j in range(sides):
                theta = math.tau*j/sides
                vertices.append(center+axis*axial+radial*(side*math.cos(theta)+up*math.sin(theta)))
    rings = 6
    tip = len(vertices)
    vertices.append(center+axis*(half+radius))
    for j in range(sides):
        k = (j+1)%sides
        faces.append((base, base+1+j, base+1+k))
        for r in range(rings-1):
            a = base+1+r*sides
            faces.append((a+j,a+sides+j,a+sides+k,a+k))
        a = base+1+(rings-1)*sides
        faces.append((a+j,tip,a+k))


class SprinklePackingError(ValueError):
    """The requested number of candies did not fit at this size."""


def plan_rainfall(surface, rows, changes, count, city_id, months, scale):
    """Prepare geometry in memory; do not modify the scene until all cities fit."""
    # Reproducible positions independent of Python's process-randomized hash.
    seed = int.from_bytes(hashlib.sha256(f"{SEED}:{city_id}:{YEAR}".encode()).digest()[:8], "big")
    rng = random.Random(seed)
    parts = [([], []) for _ in SPRINKLE_PALETTE]
    grid = {}
    gap = SPRINKLE_GAP * scale
    radius = SPRINKLE_RADIUS * scale
    length = SPRINKLE_LENGTH * scale
    regions = [(m["start"], m["end"], m["count"], f"month {m['month']:02d}")
               for m in months] if SPRINKLE_DISTRIBUTION == "monthly" else [
                   (0, len(rows), count, "year")]
    for start, end, target, label in regions:
        placed = 0
        attempts = 0
        while placed < target and attempts < max(2000, target*250):
            attempts += 1
            d = start + rng.random() * (end-start)
            u = wd.day_angle(d, len(rows))
            lo, hi = edge_bounds(surface, d, rows, changes)
            # Avoid the very edge and hidden underside; angular position
            # represents the month in monthly mode, not the individual day.
            v = rng.uniform(max(.36, lo+.15), min(math.pi-.36, hi-.15))
            normal = surface.normal(u,v)
            center = surface.point(u,v,icing=True) + normal*(radius*.82)
            cell = tuple(math.floor(x/gap) for x in center)
            nearby = (p for dx in (-1,0,1) for dy in (-1,0,1) for dz in (-1,0,1)
                      for p in grid.get((cell[0]+dx,cell[1]+dy,cell[2]+dz), []))
            if any((center-p).length < gap for p in nearby):
                continue
            tangent = (surface.point(u+.001,v,True)-surface.point(u-.001,v,True)).normalized()
            tangent = (tangent-normal*tangent.dot(normal)).normalized()
            theta = rng.uniform(0,math.tau)
            axis = tangent*math.cos(theta)+normal.cross(tangent)*math.sin(theta)
            verts, faces = rng.choice(parts)
            capsule(verts, faces, center, axis, normal,
                    length*rng.uniform(.85,1.15), radius)
            grid.setdefault(cell, []).append(center)
            placed += 1
        if placed != target:
            raise SprinklePackingError(f"{city_id}, {label}: could pack only {placed}/{target} sprinkles.")
    return parts


def fit_rainfall(surface, groups, recipes):
    """Find one candy size for the entire comparison, preserving counts."""
    scale = 1.0
    while True:
        try:
            plans = {}
            for city_id, rows in groups.items():
                _, _, _, count, _, _, changes, months = recipes[city_id]
                plans[city_id] = plan_rainfall(surface, rows, changes, count,
                                               city_id, months, scale)
            return scale, plans
        except SprinklePackingError as exc:
            if not AUTO_FIT_SPRINKLES or scale <= MIN_SPRINKLE_SCALE:
                raise SprinklePackingError(f"{exc} Packing failed at {scale:.0%} candy size. "
                                           "Increase MM_PER_SPRINKLE, reduce SPRINKLE_GAP/size, or enable auto-fit "
                                           "with a smaller MIN_SPRINKLE_SCALE. No sprinkles were moved.") from exc
            next_scale = max(MIN_SPRINKLE_SCALE, scale*.9)
            print(f"Sprinkle packing at {scale:.0%}: {exc} Retrying all cities at {next_scale:.0%}.")
            scale = next_scale


def rainfall(collection, parts, candy_mats):
    for i, (verts, faces) in enumerate(parts):
        if verts:
            make_mesh(collection, f"03 | Rain candy {i+1:02d}", verts, faces, [candy_mats[i]])


def load_font(path):
    if path is None:
        return None
    file = Path(path).expanduser()
    if not file.is_absolute():
        file = HERE / file
    if not file.is_file():
        raise FileNotFoundError(f"Font not found: {file}. Set CITY_FONT/YEAR_FONT to a valid font or None.")
    return bpy.data.fonts.load(str(file), check_existing=True)


def text_obj(scene, body, loc, size, mat, font=None, max_width=None):
    curve = bpy.data.curves.new(body, "FONT")
    curve.body = body
    curve.size = size
    if font is not None:
        curve.font = font
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.materials.append(mat)
    obj = bpy.data.objects.new(body, curve)
    scene.collection.objects.link(obj)
    obj.location = loc
    if max_width is not None:
        bpy.context.view_layer.update()
        if obj.dimensions.x > max_width:
            obj.scale *= max_width/obj.dimensions.x
    return obj


def setup_studio(scene, centers, label_mat, year_font):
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
    if SHOW_HEADER:
        half_y = camera.ortho_scale / 2 if not wide else short_span / 2
        text_obj(scene, "WEATHER DONUTS", (0, half_y-.23, .005), .15, label_mat, year_font)
        text_obj(scene, f"{YEAR}  ·  1 sprinkle ≈ {MM_PER_SPRINKLE:g} mm of rain",
                 (0, -half_y+.21, .005), .087, label_mat, year_font)


def build():
    if LAYOUT not in ("portrait", "landscape"):
        raise ValueError("LAYOUT must be portrait or landscape.")
    if SPRINKLE_DISTRIBUTION not in ("monthly", "scattered"):
        raise ValueError("SPRINKLE_DISTRIBUTION must be monthly or scattered.")
    if (SPRINKLE_RADIUS <= 0 or SPRINKLE_LENGTH < 2*SPRINKLE_RADIUS
            or SPRINKLE_GAP <= 0 or GLITCH_WIDTH_DAYS <= 0 or not SPRINKLE_PALETTE):
        raise ValueError("Invalid sprinkle dimensions, palette or glitch width.")
    if not math.isfinite(MIN_SPRINKLE_SCALE) or not 0 < MIN_SPRINKLE_SCALE <= 1:
        raise ValueError("MIN_SPRINKLE_SCALE must be in (0, 1].")
    payload, groups = wd.load_year(DATA_PATH, YEAR, CITY_IDS)
    recipes = {}
    for city_id, rows in groups.items():
        meta = wd.city_metadata(payload, city_id)
        warmth, eastness = wd.geographic_factors(meta["requested_latitude"], meta["requested_longitude"])
        count, total, missing = wd.sprinkle_budget(rows, MM_PER_SPRINKLE)
        if count > MAX_SPRINKLES:
            raise ValueError(f"{city_id}: {count} sprinkles exceeds MAX_SPRINKLES. Increase MM_PER_SPRINKLE.")
        changes = wd.dst_transitions(rows, meta["weather_timezone"]) if DST_GLITCH else []
        months = wd.monthly_sprinkle_budget(rows, count)
        recipes[city_id] = (meta, warmth, eastness, count, total, missing, changes, months)
    surface = donut_surface.DonutSurface(CFG)
    candy_scale, candy_plans = fit_rainfall(surface, groups, recipes)
    print(f"Shared candy size: {candy_scale:.1%} of configured dimensions.")
    city_font = load_font(CITY_FONT) if SHOW_LABELS else None
    year_font = load_font(YEAR_FONT) if SHOW_LABELS or SHOW_HEADER else None
    scene = bpy.data.scenes.new(f"Weather Donuts | {YEAR} | {LAYOUT}")
    if bpy.context.window:
        bpy.context.window.scene = scene
    candy_mats = [materials.base(f"Weather | candy {i+1}", color, .34)[0]
                  for i,color in enumerate(SPRINKLE_PALETTE)]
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
        meta, warmth, eastness, count, total, missing, changes, months = recipes[city_id]
        parent["latitude"] = meta["requested_latitude"]
        parent["longitude"] = meta["requested_longitude"]
        parent["timezone"] = meta["weather_timezone"]
        parent["known_rain_mm"] = total
        parent["unknown_rain_days"] = missing
        parent["sprinkle_count"] = count
        parent["mm_per_sprinkle"] = MM_PER_SPRINKLE
        parent["sprinkle_distribution"] = SPRINKLE_DISTRIBUTION
        parent["sprinkle_size_scale"] = candy_scale
        parent["sprinkle_length"] = SPRINKLE_LENGTH * candy_scale
        parent["sprinkle_radius"] = SPRINKLE_RADIUS * candy_scale
        parent["sprinkle_gap"] = SPRINKLE_GAP * candy_scale
        parent["monthly_known_rain_mm"] = [m["rain_mm"] for m in months]
        parent["monthly_missing_rain_days"] = [m["missing"] for m in months]
        if SPRINKLE_DISTRIBUTION == "monthly":
            parent["monthly_sprinkle_counts"] = [m["count"] for m in months]
        parent["dst_dates"] = ", ".join(rows[i]["date"] for i, _ in changes) or "none"
        dough_mat = longitude_dough(city_id, eastness)
        glaze_mat = glaze_material(city_id, warmth)
        parent["source"] = str(payload["source"])
        baked = dough.build(scene, surface, dough_mat, nu=384, nv=96)
        collection.objects.link(baked)
        scene.collection.objects.unlink(baked)
        icing(collection, surface, rows, changes, glaze_mat)
        rainfall(collection, candy_plans[city_id], candy_mats)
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
            text_obj(scene, rows[0]["city"], (x,y+.075,.006), CITY_FONT_SIZE, label_mat, city_font, 1.06)
            text_obj(scene, str(YEAR), (x,y-.11,.006), YEAR_FONT_SIZE, label_mat, year_font, 1.06)
            if SHOW_RAIN_TOTAL or missing:
                qualifier = "known " if missing else ""
                text_obj(scene, f"{qualifier}{total:.0f} mm" + (" *" if missing else ""),
                         (x,y-.26,.006), .07, label_mat, year_font, 1.0)
        print(f"{city_id}: {count} sprinkles | {total:.1f} mm known rain | "
              f"{missing} unknown rain days | DST: {parent['dst_dates']}")
        if SPRINKLE_DISTRIBUTION == "monthly":
            print("  Jan–Dec: " + ", ".join(f"{m['month']:02d}: {m['count']} ({m['rain_mm']:.1f} mm)"
                                            for m in months))
    setup_studio(scene, centers, label_mat, year_font)
    output = HERE / "renders" / str(YEAR)
    output.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(output / (
        f"{'-'.join(CITY_IDS)}-{LAYOUT}-geographic-{SPRINKLE_DISTRIBUTION}" + ("-preview" if PREVIEW else "") + ".png"))
    scene["data_path"] = str(DATA_PATH)
    scene["mm_per_sprinkle"] = MM_PER_SPRINKLE
    scene["sprinkle_distribution"] = SPRINKLE_DISTRIBUTION
    scene["sprinkle_size_scale"] = candy_scale
    print(f"Weather Donuts ready. Shared scale: {MM_PER_SPRINKLE:g} mm per sprinkle. F12 to render.")
    if AUTO_RENDER:
        bpy.ops.render.render(write_still=True, scene=scene.name)
    return scene


if __name__ == "__main__":
    build()
