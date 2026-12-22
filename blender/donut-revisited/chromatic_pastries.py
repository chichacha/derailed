"""CHROMATIC PASTRIES — seamless colour studies with Donut Composer.

Open this external file in Blender's Scripting workspace and Run Script.
Geometry is built only once; material Base Colors are animated in HSL.
"""
import colorsys
import importlib
import math
import sys
from pathlib import Path

import bpy

# ---------------------------------------------------------------------------
# Art direction. Copy your favourite composer values here, or use None for
# COMPOSER overrides below to inherit the corresponding local composer values.
# ---------------------------------------------------------------------------
DONUT_COUNT = 112                # 7 columns × 16 rows
COLUMNS = 7
LAYOUT = "honeycomb"
DECORATION_STYLE = "super_sampler"
HUE_START = 345
SATURATION = .62
LIGHTNESS = .68
BACKGROUND_HEX = "#E8BFC7"
CAMERA_MARGIN = 1.12             # smaller = tighter crop (minimum 1.05)
SEED = None                      # inherit the composer seed
SAMPLER_SHUFFLE = None           # inherit the composer decoration order

ANIMATION_STYLE = "radial_wave"  # hue_rotation | saturation_pulse |
                                  # lightness_pulse | colour_wave | radial_wave
HUE_ROTATIONS = 1                # signed whole turns; negative = reverse
RADIAL_RINGS = 1.25              # hue cycles from centre to farthest donut
SATURATION_RANGE = (.20, .85)
LIGHTNESS_RANGE = (.45, .85)
ANIMATE_ACCENTS = False          # True: also animate coloured candies/stripes
                                  # cream/near-neutral accents always stay fixed

FPS = 24
DURATION = 6                     # seconds; whole number of frames required
OUTPUT_PRESET = "instagram_reel"
RENDER_ENGINE = "EEVEE"          # EEVEE | CYCLES
EEVEE_SAMPLES = 64
CYCLES_SAMPLES = 64
DENOISE = True                   # Cycles only
PREVIEW = True                   # 540 × 960, up to 24 render samples
OUTPUT_FORMAT = "MP4"            # MP4 | PNG (PNG sequence for long renders)
RENDER_ANIMATION = False         # build now, render manually when ready
TAKE = "chromatic-001"
OVERWRITE = False
# ---------------------------------------------------------------------------

text_block = getattr(bpy.context.space_data, "text", None)
ROOT = (Path(bpy.path.abspath(text_block.filepath)).resolve().parent
        if text_block and text_block.filepath else Path(__file__).resolve().parent)
sys.path.insert(0, str(ROOT))
import donut_composer as composer
importlib.reload(composer)


def validate():
    if ANIMATION_STYLE not in ("hue_rotation", "saturation_pulse",
                               "lightness_pulse", "colour_wave", "radial_wave"):
        raise ValueError("Unknown ANIMATION_STYLE.")
    if not isinstance(HUE_ROTATIONS, int) or HUE_ROTATIONS == 0:
        raise ValueError("HUE_ROTATIONS must be a nonzero integer for a seamless loop.")
    if not math.isfinite(RADIAL_RINGS) or RADIAL_RINGS <= 0:
        raise ValueError("RADIAL_RINGS must be positive and finite.")
    if RENDER_ENGINE not in ("EEVEE", "CYCLES") or EEVEE_SAMPLES < 1:
        raise ValueError("Choose EEVEE or CYCLES and positive render samples.")
    for lo, hi in (SATURATION_RANGE, LIGHTNESS_RANGE):
        if not 0 <= lo <= hi <= 1:
            raise ValueError("HSL ranges must be ordered within 0–1.")
    total = FPS * DURATION
    if not isinstance(FPS, int) or FPS < 1 or total < 2 or total != int(total):
        raise ValueError("Choose positive integer FPS and a duration of whole frames.")
    if OUTPUT_FORMAT not in ("MP4", "PNG"):
        raise ValueError("OUTPUT_FORMAT must be MP4 or PNG.")
    return int(total)


def to_srgb(c):
    return 12.92*c if c <= .0031308 else 1.055*c**(1/2.4)-.055


def to_linear(c):
    return c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4


def color_at(initial, phase, row, radius=0.0, icing_hue=None):
    """Convert scene-linear RGB to HSL, animate, then return scene-linear RGBA.

    Phase is [0, 1] over the entire loop. This is HSL lightness, not exposure
    or the Value control of Blender's HSV node.
    """
    h, l, s = colorsys.rgb_to_hls(*(to_srgb(c) for c in initial[:3]))
    if ANIMATION_STYLE == "hue_rotation":
        h = (h + HUE_ROTATIONS * phase) % 1
    elif ANIMATION_STYLE == "radial_wave":
        # Concentric hue bands propagate outward when HUE_ROTATIONS > 0.
        # Preserve each accent's original hue offset from its own icing.
        offset = h - icing_hue if icing_hue is not None else 0.0
        h = (composer.HUE_START/360 + RADIAL_RINGS*radius
             - HUE_ROTATIONS*phase + offset) % 1
    elif ANIMATION_STYLE == "saturation_pulse":
        t = (1-math.cos(math.tau*phase))/2
        s = SATURATION_RANGE[0] + t*(SATURATION_RANGE[1]-SATURATION_RANGE[0])
    elif ANIMATION_STYLE == "lightness_pulse":
        t = (1-math.cos(math.tau*phase))/2
        l = LIGHTNESS_RANGE[0] + t*(LIGHTNESS_RANGE[1]-LIGHTNESS_RANGE[0])
    else:
        # One saturation band travels down the staggered grid per loop.
        rows = math.ceil(composer.DONUT_COUNT/composer.COLUMNS)
        t = (1-math.cos(math.tau*(phase-row/rows)))/2
        s = SATURATION_RANGE[0] + t*(SATURATION_RANGE[1]-SATURATION_RANGE[0])
    return (*[to_linear(c) for c in colorsys.hls_to_rgb(h,l,s)], initial[3])


def materials_on(obj):
    """Include direct mesh/curve slots and procedural sprinkle materials."""
    for slot in obj.material_slots:
        if slot.material:
            yield slot.material
    for mod in obj.modifiers:
        if mod.type == "NODES" and mod.node_group:
            for node in mod.node_group.nodes:
                if node.bl_idname == "GeometryNodeSetMaterial":
                    mat = node.inputs["Material"].default_value
                    if mat:
                        yield mat


def animate(scene, total):
    roots = sorted((obj for obj in scene.objects if obj.type == "EMPTY"
                    and "icing_hex" in obj), key=lambda obj: int(obj.name.split(" | ", 1)[0]))
    # Actual XY positions, not row/column indices: works with staggered rows.
    center_x = (min(o.location.x for o in roots)+max(o.location.x for o in roots))/2
    center_y = (min(o.location.y for o in roots)+max(o.location.y for o in roots))/2
    distances = [math.hypot(o.location.x-center_x, o.location.y-center_y) for o in roots]
    max_radius = max(distances) or 1.0
    seen = set()
    for i, root in enumerate(roots):
        radius = distances[i]/max_radius
        icing_rgb = tuple(int(root["icing_hex"][j:j+2], 16)/255 for j in (1, 3, 5))
        icing_hue = colorsys.rgb_to_hls(*icing_rgb)[0]
        for obj in root.children:
            for mat in materials_on(obj):
                if mat in seen:
                    continue
                is_icing = mat.name.startswith("Donut | icing")
                is_accent = mat.name.startswith(("Donut | candy", "Piped icing"))
                if not (is_icing or (ANIMATE_ACCENTS and is_accent)):
                    continue
                bsdf = mat.node_tree.nodes.get("Principled BSDF")
                socket = bsdf.inputs["Base Color"]
                initial = tuple(socket.default_value)
                if is_accent:
                    _, l, s = colorsys.rgb_to_hls(*(to_srgb(c) for c in initial[:3]))
                    if l > .91 or s < .12:  # preserve very light and neutral candy
                        continue
                seen.add(mat)
                first = color_at(initial, 0, i//composer.COLUMNS, radius,
                                 icing_hue if is_accent else None)
                # Extra, identical endpoint is keyed but NOT rendered. Thus
                # frame total joins frame 1 with exactly one frame of motion.
                for step in range(total+1):
                    socket.default_value = first if step == total else color_at(
                        initial, step/total, i//composer.COLUMNS, radius,
                        icing_hue if is_accent else None)
                    socket.keyframe_insert(data_path="default_value", frame=step+1,
                                           group="Chromatic Pastries | HSL")
    scene.frame_start = 1
    scene.frame_end = total
    scene.frame_set(1)
    print(f"Animated {len(seen)} materials across {total} rendered frames.")
    return len(seen)


def output_folder():
    folder = (ROOT/"renders"/"chromatic-pastries"/TAKE/
              f"{ANIMATION_STYLE}-{RENDER_ENGINE.lower()}-{OUTPUT_PRESET}-{FPS}fps{'-preview' if PREVIEW else ''}")
    if not OVERWRITE:
        base = folder
        index = 2
        while folder.exists() and any(folder.iterdir()):
            folder = base.with_name(f"{base.name}-{index:02}")
            index += 1
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def build():
    total = validate()
    # Use the same composition and studio builder as the still artwork.
    overrides = dict(DONUT_COUNT=DONUT_COUNT, COLUMNS=COLUMNS, LAYOUT=LAYOUT,
                     DECORATION_STYLE=DECORATION_STYLE, PALETTE_MODE="wheel",
                     HUE_START=HUE_START, SATURATION=SATURATION, LIGHTNESS=LIGHTNESS,
                     BACKGROUND_HEX=BACKGROUND_HEX, SEED=SEED,
                     SAMPLER_SHUFFLE=SAMPLER_SHUFFLE, CAMERA_ELEVATION=90,
                     CAMERA_MARGIN=CAMERA_MARGIN,
                     OUTPUT_PRESET=OUTPUT_PRESET, CYCLES_SAMPLES=CYCLES_SAMPLES,
                     DENOISE=DENOISE, PREVIEW=PREVIEW, RENDER_STILL=False, TAKE=TAKE)
    for name, value in overrides.items():
        if value is not None:
            setattr(composer, name, value)
    scene = composer.build()
    scene.name = f"DERAILED | Chromatic Pastries | {ANIMATION_STYLE}"
    if RENDER_ENGINE == "EEVEE":
        # EEVEE's engine identifier differs across Blender releases.
        try:
            scene.render.engine = "BLENDER_EEVEE_NEXT"
        except (TypeError, ValueError):
            scene.render.engine = "BLENDER_EEVEE"
        eevee = getattr(scene, "eevee", None)
        if eevee is not None and hasattr(eevee, "taa_render_samples"):
            eevee.taa_render_samples = min(24, EEVEE_SAMPLES) if PREVIEW else EEVEE_SAMPLES
    scene.render.fps = FPS
    scene.render.fps_base = 1
    # Fixed sampling seed avoids intentional frame-to-frame noise variation.
    if hasattr(scene.cycles, "use_animated_seed"):
        scene.cycles.use_animated_seed = False
    animate(scene, total)
    folder = output_folder()
    if OUTPUT_FORMAT == "MP4":
        # Blender 5 separates video media type from the image format.
        if hasattr(scene.render.image_settings, "media_type"):
            scene.render.image_settings.media_type = "VIDEO"
        else:
            scene.render.image_settings.file_format = "FFMPEG"
        scene.render.ffmpeg.format = "MPEG4"
        scene.render.ffmpeg.codec = "H264"
        scene.render.ffmpeg.constant_rate_factor = "HIGH"
        scene.render.ffmpeg.audio_codec = "NONE"
        scene.render.filepath = str(folder/"chromatic-pastries.mp4")
    else:
        if hasattr(scene.render.image_settings, "media_type"):
            scene.render.image_settings.media_type = "IMAGE"
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = str(folder/"frame_")
    scene["chromatic_style"] = ANIMATION_STYLE
    scene["chromatic_loop_seconds"] = DURATION
    print(f"Chromatic Pastries ready: {total} frames | {folder}")
    if RENDER_ANIMATION:
        bpy.ops.render.render(animation=True, scene=scene.name)
    return scene


if __name__ == "__main__":
    build()
