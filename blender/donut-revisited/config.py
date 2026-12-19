"""Donut Revisited — edit these settings in Positron."""

SEED = 2021
PALETTE = "Strawberry"  # Strawberry | Classic Chocolate | Tokyo Pop | Porcelain | Matcha
MAJOR_RADIUS = 1.0
MINOR_RADIUS = 0.53
DOUGH_IRREGULARITY = 0.035
ICING_DRIP_STRENGTH = 1.0
SPRINKLE_COUNT = 480
SPRINKLE_STYLE = "mixed"  # rods | pearls | mixed
COLOUR_RULE = "confetti"  # confetti | bands
SPRINKLE_RADIUS = 0.018
SPRINKLE_HALF_LENGTH = 0.029
CAMERA_AZIMUTH = -65  # degrees
CAMERA_ELEVATION = 43
RESOLUTION = 1200
CYCLES_SAMPLES = 64
DENOISE = True  # disable if your Blender build has no denoiser
RENDER_STILL = False
SAVE_SCENE = False

# Shared output dimensions (width, height). Keep RESOLUTION above for the
# original square still builder; motion studies select a named preset.
OUTPUT_PRESETS = {
    "preview": (540, 960),
    "instagram_square": (1080, 1080),
    "instagram_portrait": (1080, 1440),
    "instagram_reel": (1080, 1920),
    "desktop_4k": (3840, 2160),
}
