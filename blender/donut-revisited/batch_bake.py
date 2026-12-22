"""Bake consistent Cycles portraits and optionally stitch them into an MP4.

Open this external file in Blender and Run Script, or run Blender headless.
All PNGs, the ordered slideshow manifest and optional MP4 stay Git-ignored.
"""
import importlib
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import bpy
from mathutils import Vector

# The bakery order. Same camera, lighting and background for every recipe.
FLAVOURS = [
    "Strawberry", "Classic Chocolate", "Matcha",
    "Vanilla Glaze", "Maple Glaze", "Lemon",
    "Blueberry", "Raspberry", "Salted Caramel",
    "Cookies & Cream", "Birthday Cake", "Cinnamon Sugar",
]
SEEDS = [20261219]               # one of each; extra seeds make extra dozens
BATCH_NAME = "batch-03-dozen"
USE_FLAVOUR_DECORATIONS = True  # recipe-specific toppings and glaze finish
OUTPUT_PRESET = "instagram_reel"  # 1080x1920; or instagram_portrait (1080x1440)
BACKGROUND_HEX = "#268579"       # shared teal; None uses each palette's background
SHOT = "full"                    # full | closeup
PREVIEW = False                  # same composition at half resolution, 24 samples
OVERWRITE = False

# Cut between the stills, in the exact order above.
MAKE_MP4 = True
SLIDESHOW_FPS = 30
HOLD_SECONDS = .4                # duration per finished picture
FFMPEG_PATH = None               # auto-detect; set explicitly if needed

# Work from Blender's Text Editor or the command line.
text = getattr(bpy.context.space_data, "text", None)
ROOT = (Path(bpy.path.abspath(text.filepath)).resolve().parent
        if text and text.filepath else Path(__file__).resolve().parent)
sys.path.insert(0, str(ROOT))
import config, donut_surface, materials, dough, icing, sprinkles, studio

for module in (config, donut_surface, materials, dough, icing, sprinkles, studio):
    importlib.reload(module)


def flavour_icing(palette, use_recipe):
    """Vary the glaze finish without changing the original shared materials."""
    mat = materials.icing(palette)
    recipe = palette.get("finish", {}) if use_recipe else {}
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if "roughness" in recipe:
        bsdf.inputs["Roughness"].default_value = recipe["roughness"]
    if "coat" in recipe:
        bsdf.inputs["Coat Weight"].default_value = recipe["coat"]
    if recipe.get("bump", 0) > 0:
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        coords = nodes.new("ShaderNodeTexCoord")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 85
        noise.inputs["Detail"].default_value = 2
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = recipe["bump"]
        bump.inputs["Distance"].default_value = .012
        links.new(coords.outputs["Object"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def bake_scene(cfg):
    """Build the original donut recipe in a consistent teal portrait studio."""
    palette = dict(materials.read_palette(cfg.PALETTE))
    if cfg.BACKGROUND_HEX is not None:
        palette["background"] = cfg.BACKGROUND_HEX
    if USE_FLAVOUR_DECORATIONS:
        recipe = palette.get("decoration", {})
        for key, setting in [("count","SPRINKLE_COUNT"), ("style","SPRINKLE_STYLE"),
                             ("radius","SPRINKLE_RADIUS")]:
            if key in recipe:
                setattr(cfg, setting, recipe[key])
    surface = donut_surface.DonutSurface(cfg)
    scene = studio.new_scene()
    scene["palette"] = cfg.PALETTE
    scene["seed"] = cfg.SEED
    dough_obj = dough.build(scene, surface, materials.dough())
    icing.build(scene, surface, flavour_icing(palette, USE_FLAVOUR_DECORATIONS))
    # Glazed classics are intentionally bare, not missing geometry.
    count = 0
    if cfg.SPRINKLE_COUNT > 0:
        _, count = sprinkles.build(scene, surface, cfg, materials.sprinkles(palette))
    studio.setup(scene, cfg, palette, min(v.co.z for v in dough_obj.data.vertices) - .002)
    scene["sprinkle_count"] = count
    scene["shot"] = cfg.SHOT

    # Keep horizontal framing consistent across vertical formats.
    # Blender ortho_scale is the longest side of the camera frame.
    w, h = cfg.OUTPUT_WIDTH, cfg.OUTPUT_HEIGHT
    size = (cfg.MAJOR_RADIUS + cfg.MINOR_RADIUS) / 1.53
    # Full shot has comfortable space around the donut; closeup intentionally crops.
    view_width = (4.05 if cfg.SHOT == "full" else 2.15) * size
    view_height = view_width*h/w
    scene.camera.data.ortho_scale = max(view_width, view_height)
    if cfg.SHOT == "closeup":
        a = math.radians(cfg.CAMERA_AZIMUTH)
        # Look at the front-left icing rim, not the centre of the hole.
        target = Vector((.55*math.cos(a)-.24*math.sin(a),
                         .55*math.sin(a)+.24*math.cos(a), .72)) * size
        studio.aim(scene.camera, target)
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGB"

    # A slightly more directional key than the original neutral studio.
    # Actual matte floor and soft contact shadows give teal some depth.
    for obj in scene.objects:
        if obj.type != "LIGHT":
            continue
        if obj.name.startswith("Studio | key"):
            obj.data.energy, obj.data.size = 680, 2.2
        elif obj.name.startswith("Studio | fill"):
            obj.data.energy, obj.data.size = 190, 4.0
        elif obj.name.startswith("Studio | rim"):
            obj.data.energy, obj.data.size = 420, 3.0
    return scene


def find_ffmpeg():
    """Blender launched from macOS Finder may not inherit Homebrew's PATH."""
    if FFMPEG_PATH:
        return str(Path(FFMPEG_PATH).expanduser())
    detected = shutil.which("ffmpeg")
    if detected:
        return detected
    for path in ("/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg"):
        if Path(path).is_file():
            return path
    return None


def make_slideshow(folder, paths):
    """Encode exactly the requested stills, not arbitrary PNGs in the folder."""
    if not paths:
        return
    frames_per_image = max(1, round(HOLD_SECONDS*SLIDESHOW_FPS))
    duration = frames_per_image/SLIDESHOW_FPS
    # ffconcat paths relative to the manifest make it portable.
    def file_line(path):
        escaped = path.name.replace("'", "'\\''")
        return f"file '{escaped}'"
    lines = ["ffconcat version 1.0"]
    for path in paths:
        lines.extend([file_line(path), f"option framerate {SLIDESHOW_FPS}", f"duration {duration:.9f}"])
    # Concat needs the last image repeated for its duration to be respected.
    lines.extend([file_line(paths[-1]), f"option framerate {SLIDESHOW_FPS}"])
    manifest = folder/"slideshow.ffconcat"
    manifest.write_text("\n".join(lines)+"\n", encoding="utf-8")
    ffmpeg = find_ffmpeg()
    movie = folder/"donut-slideshow.mp4"
    if not ffmpeg:
        print(f"FFmpeg not found. PNGs and ordered slideshow.ffconcat are ready in {folder}.")
        print("Install FFmpeg separately or set FFMPEG_PATH to encode the MP4.")
        return
    partial = folder/"donut-slideshow.partial.mp4"
    args = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
            "-f", "concat", "-safe", "0", "-i", manifest.name,
            "-vf", f"fps={SLIDESHOW_FPS},pad=ceil(iw/2)*2:ceil(ih/2)*2,format=yuv420p",
            "-frames:v", str(len(paths)*frames_per_image),
            "-c:v", "libx264", "-crf", "18", "-movflags", "+faststart", partial.name]
    try:
        subprocess.run(args, cwd=folder, check=True)
        partial.replace(movie)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"MP4 encoding failed: {exc}. All stills and the manifest are unchanged.")
        return
    print(f"Saved slideshow: {movie} ({len(paths)*duration:.2f} seconds)", flush=True)


def main(flavours=None, seeds=None, preview=PREVIEW, output_root=None,
         overrides=None, encode=MAKE_MP4):
    flavours = FLAVOURS if flavours is None else flavours
    seeds = SEEDS if seeds is None else seeds
    settings = {key: value for key, value in vars(config).items() if key.isupper()}
    settings.update(BACKGROUND_HEX=BACKGROUND_HEX, SHOT=SHOT)
    width, height = config.OUTPUT_PRESETS[OUTPUT_PRESET]
    if preview:
        width, height = width//2, height//2
        settings["CYCLES_SAMPLES"] = 24
    settings.update(OUTPUT_WIDTH=width, OUTPUT_HEIGHT=height)
    settings.update(overrides or {})
    if settings["SHOT"] not in ("full","closeup"):
        raise ValueError("Choose SHOT = full or closeup")
    if min(settings["OUTPUT_WIDTH"],settings["OUTPUT_HEIGHT"]) < 1:
        raise ValueError("Choose positive output dimensions")
    if SLIDESHOW_FPS < 1 or HOLD_SECONDS <= 0:
        raise ValueError("Check slideshow duration and frame rate")
    folder = Path(output_root) if output_root is not None else (
        ROOT/"renders"/BATCH_NAME/OUTPUT_PRESET/(settings["SHOT"]+("-preview" if preview else ""))
    )
    folder.mkdir(parents=True, exist_ok=True)
    orders = [(flavour, seed) for flavour in flavours for seed in seeds]
    if not orders:
        raise ValueError("Choose at least one flavour and seed")
    for flavour in flavours:
        materials.read_palette(flavour)
    if settings["MAJOR_RADIUS"] <= settings["MINOR_RADIUS"] or settings["MINOR_RADIUS"] <= 0:
        raise ValueError("Choose a major radius larger than the positive minor radius.")
    if settings["SPRINKLE_STYLE"] not in ("rods","pearls","mixed") or settings["COLOUR_RULE"] not in ("confetti","bands"):
        raise ValueError("Unknown sprinkle style or colour rule in config.py.")
    if settings["SPRINKLE_COUNT"] < 0 or min(settings["SPRINKLE_RADIUS"],settings["SPRINKLE_HALF_LENGTH"]) <= 0:
        raise ValueError("Sprinkle count must be nonnegative and dimensions positive.")
    paths = []
    for index, (flavour, seed) in enumerate(orders, 1):
        slug = re.sub(r"[^a-z0-9]+", "-", flavour.lower()).strip("-")
        path = folder/f"donut-{slug}-{seed}.png"
        paths.append(path)
        if path.exists() and not OVERWRITE:
            # Avoid silently stitching older images at a different resolution.
            image = bpy.data.images.load(str(path), check_existing=False)
            actual = tuple(image.size)
            bpy.data.images.remove(image)
            if actual != (settings["OUTPUT_WIDTH"],settings["OUTPUT_HEIGHT"]):
                raise ValueError(f"Existing PNG dimensions differ: {path}. Use a new BATCH_NAME or OVERWRITE=True.")
            print(f"[{index}/{len(orders)}] Already baked: {path.name}", flush=True)
            continue
        print(f"[{index}/{len(orders)}] Baking {flavour}, seed {seed}...", flush=True)
        cfg = SimpleNamespace(**{**settings, "PALETTE": flavour, "SEED": seed})
        scene = bake_scene(cfg)
        scene.name = f"Donut | {flavour} | {seed} | {cfg.SHOT}"
        partial = path.with_suffix(".partial.png")
        scene.render.filepath = str(partial)
        result = bpy.ops.render.render(write_still=True, scene=scene.name)
        if "FINISHED" not in result or not partial.is_file():
            raise RuntimeError(f"Render did not finish: {path.name}")
        partial.replace(path)
        scene.render.filepath = str(path)
        print(f"Saved: {path}", flush=True)

    if encode:
        make_slideshow(folder, paths)
    print(f"Bakery finished! Output: {folder}", flush=True)


if __name__ == "__main__":
    main()
