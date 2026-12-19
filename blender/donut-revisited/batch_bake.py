"""Bake a collection of donut stills. Open this external file in Blender and Run Script."""
import importlib
import sys
from pathlib import Path
from types import SimpleNamespace

import bpy

# Edit the bakery order here, save, then run the script in Blender.
FLAVOURS = ["Strawberry", "Classic Chocolate", "Tokyo Pop", "Matcha"]
SEEDS = [2021]
BATCH_NAME = "batch-01"
PREVIEW = False  # True: 512 px / 24 samples; False: use config.py
OVERWRITE = False

# Work from either Blender's Text Editor or the command line.
text = getattr(bpy.context.space_data, "text", None)
ROOT = (Path(bpy.path.abspath(text.filepath)).resolve().parent
        if text and text.filepath else Path(__file__).resolve().parent)
sys.path.insert(0, str(ROOT))

import config, donut_surface, materials, dough, icing, sprinkles, studio

for module in (config, donut_surface, materials, dough, icing, sprinkles, studio):
    importlib.reload(module)


def bake_scene(cfg):
    """Use the same recipe and studio as build.py."""
    palette = materials.read_palette(cfg.PALETTE)
    surface = donut_surface.DonutSurface(cfg)
    scene = studio.new_scene()
    scene["palette"] = cfg.PALETTE
    scene["seed"] = cfg.SEED
    dough_obj = dough.build(scene, surface, materials.dough())
    icing.build(scene, surface, materials.icing(palette))
    _, count = sprinkles.build(scene, surface, cfg, materials.sprinkles(palette))
    studio.setup(scene, cfg, palette, min(v.co.z for v in dough_obj.data.vertices) - .002)
    scene["sprinkle_count"] = count
    return scene


def main(flavours=None, seeds=None, preview=PREVIEW, output_root=None, overrides=None):
    flavours = FLAVOURS if flavours is None else flavours
    seeds = SEEDS if seeds is None else seeds
    settings = {key: value for key, value in vars(config).items() if key.isupper()}
    if preview:
        settings.update(RESOLUTION=512, CYCLES_SAMPLES=24)
    settings.update(overrides or {})
    folder = Path(output_root) if output_root is not None else (
        ROOT / "renders" / (BATCH_NAME + ("-preview" if preview else ""))
    )
    folder.mkdir(parents=True, exist_ok=True)
    orders = [(flavour, seed) for flavour in flavours for seed in seeds]
    # Validate palette names before starting the render queue.
    for flavour in flavours:
        materials.read_palette(flavour)

    if settings["MAJOR_RADIUS"] <= settings["MINOR_RADIUS"] or settings["MINOR_RADIUS"] <= 0:
        raise ValueError("Choose a major radius larger than the positive minor radius.")
    if settings["SPRINKLE_STYLE"] not in ("rods", "pearls", "mixed") or settings["COLOUR_RULE"] not in ("confetti", "bands"):
        raise ValueError("Unknown sprinkle style or colour rule in config.py.")
    if settings["SPRINKLE_COUNT"] < 0 or min(settings["SPRINKLE_RADIUS"], settings["SPRINKLE_HALF_LENGTH"]) <= 0:
        raise ValueError("Sprinkle count must be nonnegative and dimensions positive.")

    for index, (flavour, seed) in enumerate(orders, 1):
        slug = flavour.lower().replace(" ", "-")
        path = folder / f"donut-{slug}-{seed}.png"
        if path.exists() and not OVERWRITE:
            print(f"[{index}/{len(orders)}] Already baked: {path.name}", flush=True)
            continue

        print(f"[{index}/{len(orders)}] Baking {flavour}, seed {seed}...", flush=True)
        cfg = SimpleNamespace(**{**settings, "PALETTE": flavour, "SEED": seed})
        scene = bake_scene(cfg)
        scene.name = f"Donut | {flavour} | {seed}"
        # Render to a temporary PNG first; an interrupted batch won't mark it complete.
        partial = path.with_suffix(".partial.png")
        scene.render.filepath = str(partial)
        result = bpy.ops.render.render(write_still=True, scene=scene.name)
        if "FINISHED" not in result or not partial.is_file():
            raise RuntimeError(f"Render did not finish: {path.name}")
        partial.replace(path)
        scene.render.filepath = str(path)
        print(f"Saved: {path}", flush=True)

    print(f"Bakery finished! Output: {folder}", flush=True)


if __name__ == "__main__":
    main()
