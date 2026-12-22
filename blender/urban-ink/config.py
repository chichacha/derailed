"""Urban Ink — edit these controls before running build.py."""

LOCATION = "shibuya"
PALETTE = "Porcelain"
RULE = "confetti"  # area | compact | type | confetti | mono
SEED = 42
OUTPUT = "buildings"  # buildings | geometry_nodes (ink outlines) | grease_pencil
MIN_HEIGHT_M = 5.0
MAX_HEIGHT_M = 65.0
HEIGHT_SEED = 42        # artistic, not measured building heights
MATERIAL_PRESET = "paper"  # paper | ceramic | metal
CROP_M = 1500  # camera width in geographical metres
CENTER_M = (0, 0)
MIN_AREA_M2 = 0
SCALE = 0.01  # 100 geographical metres = 1 Blender unit
STROKE_RADIUS_M = 0.65
# Studio controls — tweak the generated camera and lights in Blender too.
MATERIAL_MODE = "lit"   # lit (Principled BSDF) | flat (original emission ink)
INK_ROUGHNESS = 0.48
PAPER_ROUGHNESS = 0.80
CAMERA_ELEVATION = 60.0  # 90 = overhead, 60 = oblique view
CAMERA_AZIMUTH = -45.0   # horizontal orbit direction for oblique views
CAMERA_ZOOM = 1.0       # higher = wider orthographic view
KEY_POWER = 900        # watts at 1500 m crop; scaled for other crop sizes
FILL_POWER = 400
RIM_POWER = 550
WORLD_STRENGTH = 0.30
RENDER_ENGINE = "BLENDER_EEVEE_NEXT"  # or "CYCLES"
COLOR_MANAGEMENT = "Khronos PBR Neutral"  # lit only; flat keeps Standard
RESOLUTION = 1600
RENDER_STILL = False  # enable to save a PNG in renders/
SAVE_SCENE = False  # enable to save a .blend in scenes/ (local only)
