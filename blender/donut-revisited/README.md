# Donut Revisited — 2021 → 2026 🍩

One donut. Five years later. This time, with Python.

An original procedural reconstruction inspired by Chi's own 2021 donut render.
The first study is one pink frosted donut in a Cycles portrait studio, with
editable candy instances, seeded drips, a baked-dough material and palette controls.

## Run in Blender

1. Check out the feature branch and open this folder in Positron.
2. Open `config.py`, choose a palette, seed and sprinkle style, then save.
3. Open Blender's **Scripting** workspace. In the Text Editor use **Text > Open**
   to open the external `build.py` file in this folder. (Do not paste it into an
   unsaved text block; relative paths are needed.)
4. Select **Run Script** (Alt-P). It builds a new independent scene. Your other
   scenes are not deleted. Every re-run creates another scene, so remove old
   generated scenes manually once you no longer need them.
5. Press Numpad 0 for the camera view; F12 renders the still in Cycles.
   To start with a quick preview, reduce RESOLUTION to 512 and CYCLES_SAMPLES
   to 24–32. Increase for your final still.
6. Select `03 | Procedural sprinkles` and open Geometry Nodes to inspect the
   live instance graph. The source is a point mesh with orientation, colour
   and shape attributes. The node graph builds pearls and rods and assigns
   materials; edit the settings in config.py and rebuild to change the points.

If the Blender build lacks a denoiser, set DENOISE=False and increase samples.
The script does not configure your GPU; choose your rendering devices in Blender
Preferences if desired.

## Decoration controls

| Control | What to change |
|---|---|
| SEED | Reproducible dough, icing and candy variation |
| PALETTE | Any named palette in palettes.json |
| DOUGH_IRREGULARITY | Small baked-shape perturbations |
| ICING_DRIP_STRENGTH | Set 0 for a simple icing boundary; increase for drips |
| SPRINKLE_COUNT | Target count; very high counts may not fit |
| SPRINKLE_STYLE | rods, pearls or mixed |
| COLOUR_RULE | confetti (seeded colours) or bands (angular sectors) |
| SPRINKLE_RADIUS / HALF_LENGTH | Candy dimensions |
| MAJOR_RADIUS / MINOR_RADIUS | Torus proportions (major must exceed minor) |
| CAMERA_AZIMUTH / ELEVATION | Portrait angle |
| PALETTE JSON | Custom icing, backdrop and sprinkle hex colours |

The controls assume small variations around the default donut proportions;
very large changes could require studio reframing or revised candy spacing.
Placement rejects nearby centres but doesn't guarantee no rod intersections.
The icing is a designed surface, not a fluid simulation.

## Files

- `config.py` — creative controls
- `donut_surface.py` — shared toroidal surface, drip functions, normals
- `dough.py` — closed baked mesh
- `icing.py` — open parametric surface with thickness and soft edges
- `materials.py` — procedural shaders, linear RGB conversion and material palette
- `sprinkles.py` — seeded area-weighted sampling, point attributes, live Geometry Nodes
- `studio.py` — camera, three area lights, ground and Cycles render settings
- `build.py` — orchestrates the scene
- `batch_bake.py` — renders a queue of flavour recipes and seeds to local PNGs
- `donut_anatomy.py` — annotated exploded and assembled portrait plates
- `zero_gravity.py` — six-second zero-gravity motion study with baked physics and Instagram presets
- `sprinkle_escape.py` — choreographed contact, procedural sprinkle burst and cobalt-blue studio
- `donut_rabbit_hole.py` — Return of the Donut: a teal portal and escaping ideas
- `palettes.json` — fourteen colour families (Tokyo Pop and Porcelain inspired by
  existing DERAILED palettes)

## Batch baking — a dozen donuts

Open `batch_bake.py` in Blender's Text Editor and Run Script. The default
order is one of each of twelve flavours, using the same teal floor, camera
and Cycles lighting.

| Flavour | Decoration |
|---|---|
| Strawberry | Pastel sprinkles |
| Classic Chocolate | Original chocolate recipe |
| Matcha | Original matcha recipe |
| Vanilla Glaze | Plain glaze |
| Maple Glaze | Plain maple glaze |
| Lemon | Yellow and white sprinkles |
| Blueberry | Purple and white pearls |
| Raspberry | Berry and cream sprinkles |
| Salted Caramel | Small salt-like pearls |
| Cookies & Cream | Dark cookie-like pearls |
| Birthday Cake | Mixed rainbow sprinkles |
| Cinnamon Sugar | Fine sugar-like granules and matte coating |

Tokyo Pop and Porcelain remain available for custom orders.
With SEEDS = [20261219], the batch makes twelve donuts. Each additional seed
adds a complete dozen, in flavour/seed order. Set USE_FLAVOUR_DECORATIONS =
False to use the original shared sprinkle controls instead. The optional
decoration and finish recipes in palettes.json customize the count, style,
radius and icing shader for batch renders. Salt, cookie bits and cinnamon
sugar are stylized approximations using the existing procedural geometry.

- OUTPUT_PRESET = "instagram_reel" makes 1080 × 1920 stills for the vertical
  montage. Use "instagram_portrait" for 1080 × 1440 standalone posts.
- BACKGROUND_HEX = "#268579" overrides each palette's backdrop; use None
  to restore the original individual palette backgrounds.
- SHOT = "full" centres the donut with comfortable margins. Set "closeup"
  for an intentional cropped icing detail.
- PREVIEW = True halves both dimensions at the selected aspect ratio and
  uses 24 Cycles samples. PREVIEW = False uses config.py's Cycles samples.
- Edit FLAVOURS, SEEDS and BATCH_NAME for a different collection.
- MAKE_MP4 = True stitches the exact requested PNGs in flavour/seed order,
  holding each for HOLD_SECONDS (default .4 seconds, 30 fps, 4.8 seconds
  for the twelve-image order). No additional Blender animation rendering.
  Set MAKE_MP4 = False for standalone stills like close-ups.
- Requires FFmpeg with libx264 for the movie; it looks on PATH and in the
  usual Homebrew locations, or set FFMPEG_PATH. If unavailable or encoding
  fails, all PNGs and the ordered slideshow.ffconcat remain on disk.
- Output: renders/batch-03-dozen/instagram_reel/full/ (full-preview for
  previews, closeup for close-ups). Previous batches are untouched.
  Existing PNGs are skipped unless OVERWRITE = True. Use a fresh BATCH_NAME
  for changed camera, lighting, material or other creative settings.
  Resolution mismatches in existing PNGs raise an error rather than mixing
  incompatible frames. The MP4 is regenerated from the current order.

For an installed FFmpeg, run from the output folder to encode manually:

```sh
ffmpeg -f concat -safe 0 -i slideshow.ffconcat -vf "fps=30,format=yuv420p" -c:v libx264 -crf 18 -movflags +faststart donut-slideshow.mp4
```

The automatic encoder caps the movie at the exact requested number of frames.
The manifest repeats the last still so its duration is honored.

All twelve recipes were tested with a small 180 × 320 Cycles render in Blender
4.3.2 (8 samples, denoising off), and the resulting slideshow was verified at
30 fps and 4.8 seconds. Final-resolution renders and Blender 5.3 were not
tested directly.

## Anatomy of a Donut — technical illustration

Open `donut_anatomy.py` as an external script in Blender and Run Script.
A new independent scene shows a Classic Chocolate donut, with separated
sprinkle instances, chocolate icing, baked dough and a regular reference
torus. The reference torus is a construction diagram, not a fourth edible
layer. The geometry is generated by the same asset modules as the bakery;
the anatomy-specific studio uses a softer icing finish, warm paper,
orthographic camera, editable text and leader lines.

- Default: 1080 × 1440 Instagram portrait, Cycles, seed 20261219.
- VIEW_MODE = "exploded" or "assembled"; the latter aligns the edible
  components at their original coordinates and omits the reference grid.
- SHOW_LABELS = False hides the editorial title, labels and guides.
- LAYER_SPACING controls vertical separation (minimum 1.9).
- TITLE_FONT and LABEL_FONT accept local font paths; the script tries
  common system fonts and falls back to Blender's built-in font.
- PREVIEW = True renders at 540 × 720 and 24 samples.
- RENDER_STILL = False builds only; press F12 to render or change to True
  to write a PNG under renders/anatomy/anatomy-001/.
- SAVE_SCENE = True saves a local editable .blend under scenes/ without
  overwriting existing files. You can also use File > Save As manually.

For hands-on exploration, use the named Outliner collections to isolate
the dough, icing, sprinkles, reference and labels. Select a component and
enter Edit Mode or inspect its modifiers in Properties. The sprinkles
retain their live Geometry Nodes and source point attributes. Moving or
sculpting individual layers does not automatically reposition the
sprinkles, and manual edits do not write back to Python. Rerunning creates
a fresh scene. Annotation lines are generated at build time, not constrained
to edited geometry.

Tested in Blender 4.3.2 at 1080 × 1440 (exploded, 64 Cycles samples,
denoising disabled) and 540 × 720 (assembled). Blender 5.3 was not
available for direct testing.

## Donut Family — a knolling plate

Open `donut_family.py` as an external script and Run Script. This is a
separate portrait scene with six different modeled forms, not six palette
changes on one torus. `family_shapes.py` contains the reusable builders.

| Shape | Geometry |
|---|---|
| glazed_ring | Existing irregular parametric torus, glazed shader |
| french_cruller | Twisted periodic fluting on a toroidal surface |
| jelly_filled | Closed flattened bun with a dimple and exposed jam plug |
| old_fashioned | Scalloped cake torus, recessed caramelized crease |
| maple_bar | Rounded superellipse bun and separate frosting surface |
| twist | Pair of capped tubular helical sweeps |

- Default: 1080 × 1440 Instagram portrait, 2 columns by 3 rows, Cycles,
  overhead orthographic camera and editable typography.
- LAYOUT = "single", SINGLE_SHAPE = "french_cruller" isolates one model.
- Edit SHAPES, CRULLER_FLUTES, CRULLER_DEPTH, TWIST_TURNS and SEED.
- TITLE_FONT and LABEL_FONT accept paths (relative to script or absolute).
- PREVIEW = True uses half resolution and 24 samples.
- RENDER_STILL = True writes to renders/donut-family/family-001/.
  Otherwise build only, then press F12 to render.
- SAVE_SCENE = True saves an editable .blend in scenes/ without overwriting.
- Each type is isolated in its own Outliner collection for manual editing.

The models are stylized mathematical approximations. Glaze and powdered
sugar are shaders rather than simulations; the jelly plug shows a filling
at the surface, not a modeled internal cavity. The twist strands overlap
intentionally and are not fused into one solid. Relative sizes are
illustrative rather than measured. The existing bakery and anatomy scripts
are unchanged.

Tested in Blender 4.3.2 with a six-object Cycles portrait preview; denoising
was disabled on the test machine. Blender 5.3 was not tested directly.

## Motion Lab — Zero G 001

Open `zero_gravity.py` as an external script in Blender and Run Script.
The script makes a new scene with four donuts from the existing asset modules,
a soft neutral studio, and zero gravity. A short kinematic launch supplies
initial velocities to Blender's rigid-body solver. The dough is the rigid body;
icing and sprinkle geometry follow it. The collision hull approximates the
donut's outer shape (other objects cannot pass through the hole).

The solver runs before playback and samples the motion into transform
keyframes. This means the baked animation can be scrubbed and saved in a
.blend without relying on a live physics cache. To change the physics or
launch parameters, edit the script and rerun it. It is not a seamless loop.

- Press Numpad 0 to view the camera, then Space to play the timeline.
- Edit FPS, DURATION, MOTION_SPEED, and the per-donut recipes to experiment.
- The default is OUTPUT_PRESET = "instagram_reel", 1080 × 1920 at 30 fps
  (180 frames for six seconds). Use "preview" for 540 × 960 at the same
  aspect ratio. The shared OUTPUT_PRESETS dictionary is in config.py:
  instagram_square (1080 × 1080), instagram_portrait (1080 × 1440),
  instagram_reel (1080 × 1920), preview (540 × 960), and
  desktop_4k (3840 × 2160).
- The camera fits the entire baked motion with FRAME_MARGIN on each edge.
  The launch positions are staggered for vertical composition, and remain
  consistent across presets. The original square still builder and batch
  bakery continue to use their existing RESOLUTION settings.
- EEVEE is the default engine; choose CYCLES for a final render if desired.
- By default RENDER_ANIMATION is false: the script builds the scene only.
  Use Render > Render Animation when ready, or set RENDER_ANIMATION = True and rerun.
- PNG output goes into renders/zero-gravity/zero-g-001/instagram_reel-30fps/frame_0001.png
  and onward. Preset and frame rate have separate output folders; use a new
  TAKE for other changed settings. Existing PNGs are skipped.
- OUTPUT_FORMAT = "MP4" requests an H.264 movie instead, if supported by
  the installed Blender build. PNG sequences are safer for long renders.
- Optional conversion of the PNG sequence using FFmpeg (if installed):

```sh
ffmpeg -framerate 30 -i blender/donut-revisited/renders/zero-gravity/zero-g-001/instagram_reel-30fps/frame_%04d.png -c:v libx264 -pix_fmt yuv420p blender/donut-revisited/renders/zero-gravity/zero-g-001/instagram_reel-30fps/zero-g-001-instagram_reel-30fps.mp4
```

The new scene can be saved locally with File > Save As; other scenes are not
deleted. The render directory stays Git-ignored.

## Motion Lab — Sprinkle Escape 001

Open `sprinkle_escape.py` as an external script in Blender and Run Script.
Two seeded donuts approach, touch at the choreographed impact (2 seconds),
and recoil as their sprinkles release into a cobalt-blue studio. The sprinkle
point mesh retains the original candy shape, scale and material group.
Geometry Nodes uses the scene frame, a per-sprinkle release frame, launch
velocity, and spin to switch from attached to airborne candy and move it
through space. The release is scripted, not a collision detector or granular
physics solver; the slowing is an artistic drag control, and candy can drift
out of frame. No simulation cache is needed; scrub to any frame.

- FPS = 30, DURATION = 6, OUTPUT_PRESET = "instagram_reel" (1080 × 1920).
- Use OUTPUT_PRESET = "preview" for 540 × 960 testing.
- Edit IMPACT_SECONDS, RELEASE_WINDOW, RELEASE_FRACTION, BURST_SPEED, DRAG,
  BACKGROUND_HEX, FLAVOURS and SEEDS to explore the motion.
- The default build does not render. Switch to Layout, enter the camera
  view, then play or scrub. Timeline markers identify the narrative beats.
- EEVEE is the default; choose CYCLES for final rendering if desired.
- Set RENDER_ANIMATION = True or select Render > Render Animation.
  OUTPUT_FORMAT = "PNG" saves to
  renders/sprinkle-escape/escape-001/instagram_reel-30fps/frame_0001.png
  and onward; change TAKE when rendering a revised version.
  MP4 requests an H.264 movie if supported by the installed Blender build.
- The sample counts for the default configuration are 960 initial candy
  instances, of which 933 release (the fraction is probabilistic and seeded).

Optional encode after the PNG render, with FFmpeg installed:

```sh
ffmpeg -framerate 30 -i blender/donut-revisited/renders/sprinkle-escape/escape-001/instagram_reel-30fps/frame_%04d.png -c:v libx264 -pix_fmt yuv420p blender/donut-revisited/renders/sprinkle-escape/escape-001/instagram_reel-30fps/escape-001.mp4
```

## Motion Lab — Return of the Donut: Down the Rabbit Hole

Open `donut_rabbit_hole.py` in Blender's Text Editor and Run Script.
This alternate take on Sprinkle Escape uses one strawberry donut (seed
20261219), a real opening in a matte teal floor, a recessed shaft with a
rounded edge, and a curved teal backdrop. Side lighting creates actual
shadows and tonal variation. The donut begins above the portal, drops and
tumbles through the opening, and its sprinkles rise and disperse like ideas.
The camera tilts and pushes closer as the scene progresses.

The descent is animated deliberately, not a rigid-body or fluid simulation.
The same seeded Geometry Nodes fields from sprinkle_escape.py handle candy
release. Existing Zero G and Sprinkle Escape scripts are unchanged. The
scene is not a seamless loop; the final shot is the empty opening and a
drifting candy cloud, and some candy intentionally travels off-screen.

- Default: seven seconds, 30 fps, 210 frames, 1080 × 1920 Reel.
- OUTPUT_PRESET = "preview" uses 540 × 960 with the same composition.
- Edit FLOOR_HEX, WALL_HEX, TUNNEL_HEX, FLAVOUR, SEED, RELEASE_SECONDS,
  RELEASE_WINDOW, RELEASE_FRACTION, and BURST_SPEED for art direction.
- RENDER_ANIMATION = False builds the scene only; switch to Layout to
  scrub, and use Render > Render Animation when ready.
- PNG output: renders/rabbit-hole/rabbit-hole-001/instagram_reel-30fps/
  (or preview-30fps/). Use a new TAKE when changing creative settings.
  OUTPUT_FORMAT = "MP4" requests H.264 if the installed Blender supports it.
- The render and .blend files remain local and Git-ignored.

## Saving and publishing

Both SAVE_SCENE and RENDER_STILL are false initially. Enable them for automatic
local output under scenes/ and renders/, or save via Blender's normal UI. Existing
automatically named .blend files are not overwritten. Working files, backups and
renders are ignored by Git; back them up independently.

For publication, select finished web-optimized images (or a film embed) and copy
them into an exhibition under experiments/. The production folder is not a
published gallery.

Terminal alternative, with Blender on PATH:

```sh
blender --background --python-exit-code 1 --python blender/donut-revisited/build.py
```

## Validation

Tested with Blender 4.3.2: default seeded build produced 480 candy points and a
Cycles preview with the expected materials and camera. This Linux build lacks
OpenImageDenoise, so preview denoising was disabled. Blender 5.3 was not available
for direct testing. Rendering and animation remain local; no public exhibit is
created yet.

Future studies: floating donuts, icing variations, meaningful data-driven
decoration and animation. Keep the first render simple and enjoy it.

## Donut Composer — colour, decoration, composition

Open `donut_composer.py` as an external file in Blender's Text Editor and run it. The
default study creates a dozen doughnuts arranged clockwise in a colour wheel;
each has a different icing hue and a rotating mix of decorations, including editable piped stripes.
Everything is generated in a fresh scene and each specimen has its own named
collection and transform parent, so you can move or rotate it manually.

| Creative control | Options |
| --- | --- |
| `LAYOUT` | `wheel`, `knolling`, `honeycomb`, `spiral` |
| `PALETTE_MODE` | `wheel`, `analogous`, `monochrome`, `triadic`, `flavours`, `custom` |
| `ACCENT_RULE` | `complementary`, `analogous`, `monochrome`, `confetti`, `recipe`, `custom` |
| `DECORATION_STYLE` | `sampler` (original six shape families), `super_sampler` (customizable mixed collection), `mixed`, `pearls`, `rings`, `tiles`, `petals`, `shards`, `rods`, `sprinkles`, `stripes`, `none` |

Suggested experiments:

```python
# Tiled decoration collection
LAYOUT = "knolling"
COLUMNS = 6
DONUT_COUNT = 48
DECORATION_STYLE = "super_sampler"
SAMPLER_SHUFFLE = True
OUTPUT_PRESET = "instagram_portrait"
```

`super_sampler` cycles through `SUPER_SAMPLER_STYLES` (stripes, the six larger
ornaments, classic sprinkles, plain icing and mixed decorations). The three
stripe entries in the default 12-item sequence give stripes more presence.
Change or repeat entries to customize the mix. `SAMPLER_SHUFFLE = True` shuffles
each cycle reproducibly using `SEED` to avoid repeating patterns along grid rows.
The original six-style `sampler` is unchanged. Spacing accounts for the widest
selected decoration type. The current limit is 120 specimens; larger studies may
need substantial Blender memory and render time.


```python
# Piped icing graphic study
LAYOUT = "wheel"
PALETTE_MODE = "wheel"
DECORATION_STYLE = "stripes"
STRIPE_COUNT = 7
STRIPE_RADIUS = .055
STRIPE_ANGLE = 35
STRIPE_WAVE = .025
STRIPE_COLOUR_RULE = "cream"
```

Use `STRIPE_WAVE = 0` for straight parallel lines, or `.10` for wavy drizzle.
Use `STRIPE_COLOUR_RULE = "accent"` for the first accent colour, `"alternating"`
for multiple accents, or `"custom"` with `STRIPE_HEX` for a specific hex colour.
Each stroke is ray-projected onto the icing mesh and split where it encounters
the hole or leaves the surface. The paths are tapered, bevelled Blender curves
that can be edited separately. `STRIPE_COUNT` is the number of parallel lines,
not the number of resulting disconnected curve segments; the JSON records both.


```python
# A geometric colour study
LAYOUT = "wheel"
PALETTE_MODE = "wheel"
DECORATION_STYLE = "sampler"
DECORATION_RADIUS = .18

# An editorial knolling plate
LAYOUT = "knolling"
COLUMNS = 3
PALETTE_MODE = "analogous"
DECORATION_STYLE = "rings"
OUTPUT_PRESET = "instagram_portrait"
ROTATION_VARIATION = 0

# A porcelain-inspired pattern study
LAYOUT = "honeycomb"
PALETTE_MODE = "custom"
CUSTOM_ICING_HEX = ["#F1EBDF"]
ACCENT_RULE = "custom"
CUSTOM_ACCENT_HEX = ["#12385D", "#477E89", "#829EB1"]
DECORATION_STYLE = "tiles"
```

The layout algorithms automatically compute positions using a conservative minimum
center-to-center separation. The large candy generator samples the actual icing
surface, aligns the pieces with its local normal, and rejects nearby pieces. It is
a geometric placement rule rather than a rigid-body simulation; crowded requests
may place fewer pieces than requested. Larger ornaments are direct editable
meshes grouped by donut; the `sprinkles` mode uses the existing live Geometry Nodes
graph instead.

Set `PREVIEW = True` to render at half resolution and up to 24 samples. Set
`RENDER_STILL = True` to automatically save a PNG and a matching JSON recipe (hues,
accent palettes, seeds, placement positions, and actual topping counts) in
`renders/donut-composer/`. Set `PREVIEW = False` for final renders; use a unique
`TAKE` or explicitly enable `OVERWRITE` to replace a previous render. Outputs remain
ignored by Git. Set `DENOISE = False` if the Blender build lacks a denoiser.


## Chromatic Pastries — seamless colour studies

Open `chromatic_pastries.py` as an external file in Blender's Text Editor and
Run Script. It reuses the composer to build 112 stationary doughnuts in a
seven-column, 16-row honeycomb, with the super sampler and a pastel pink studio.
The suggested palette is an approximation; copy the exact HUE_START,
SATURATION, LIGHTNESS and BACKGROUND_HEX from your favourite still recipe.
Set those controls to None to inherit them from your local donut_composer.py.
Other composer details (stripe geometry, accent rule, spacing, etc.) are
inherited. The camera is top-down, and the canvas is a 9:16 Reel. The default 112-donut
layout fills the 9:16 canvas densely. Try 78 with six columns for a less dense
pattern, or 105 with seven columns for a little more breathing room. CAMERA_MARGIN = 1.12
controls the overall framing; lower it toward 1.05 for smaller borders.
For the original 3:4 portrait artwork, use 60 and
OUTPUT_PRESET = "instagram_portrait". Larger counts require more memory.

| ANIMATION_STYLE | Effect |
| --- | --- |
| `hue_rotation` | All icing hues make a full turn around the colour wheel; relative hue spacing stays fixed. |
| `saturation_pulse` | Colours pulse between SATURATION_RANGE endpoints and back. |
| `lightness_pulse` | HSL lightness pulses between LIGHTNESS_RANGE endpoints and back. |
| `colour_wave` | A saturation wave travels down the honeycomb rows. |
| `radial_wave` (default) | Concentric hue bands travel outward from the centre, calculated from actual XY distance. |

`HUE_ROTATIONS` must be a nonzero whole number (negative reverses direction).
`RADIAL_RINGS` controls the number of hue cycles from the centre to the
farthest donut; 1.25 is the default. Radial mode replaces the original
row-wise hue progression with concentric colours; saturation and lightness
stay fixed. The radial phase repeats exactly at the loop boundary.
`ANIMATE_ACCENTS = True` additionally animates coloured candy and piping,
including live Geometry Nodes sprinkle materials; very light and neutral
accents remain fixed. Dough, background, geometry, camera and lights remain
unchanged. Material Base Color sockets receive ordinary Blender keyframes in
scene-linear RGB, calculated from sRGB HSL. No frame handler or script needs
to run during rendering. The duplicate endpoint is keyed at frame 145, but
only frames 1–144 are rendered for the default 6-second, 24 fps loop.

- `RENDER_ENGINE = "EEVEE"` is the faster default for the full motion study.
  `"CYCLES"` remains available. EEVEE_SAMPLES and CYCLES_SAMPLES are separate.
- `PREVIEW = True`: 540 × 960, up to 24 render samples.
- `PREVIEW = False`: 1080 × 1920, 64 samples by default.
- For a detailed still, scrub to a favourite frame, duplicate the camera
  or move it to an oblique close-up, switch the render engine to Cycles in
  Blender, and render a still. The main loop uses a stationary top-down camera.
- `RENDER_ANIMATION = False`: build the scene, switch to Layout, use Material
  Preview or Rendered shading, and scrub the timeline before rendering.
- Choose Render > Render Animation to render the whole loop (or set
  `RENDER_ANIMATION = True` before running). Rendering may take a while.
- Default `OUTPUT_FORMAT = "MP4"` outputs an H.264 video without audio.
  Choose `"PNG"` for individual frames so a long render can be resumed.
- Output: `renders/chromatic-pastries/<TAKE>/<style>-<engine>-<preset>-<FPS>fps[-preview]/`.
  Nonempty output folders get a numbered suffix unless OVERWRITE is enabled.
  All output remains Git-ignored.

For a PNG sequence at the default 24 fps, run in the output folder:

```sh
ffmpeg -framerate 24 -start_number 1 -i frame_%04d.png -c:v libx264 -pix_fmt yuv420p -movflags +faststart chromatic-pastries.mp4
```

The loop was checked with 60 specimens in Blender 4.3.2, including a small
two-frame H.264 Cycles render and exact equality of the first and extra
endpoint material colour. The 78-donut layout was also built, checked for
camera clipping and loop closure, and rendered as a small Cycles still.
A full-resolution six-second render and Blender 5.x
testing remain local to your machine.

The radial-wave build was checked with all 112 donuts in Blender 4.3.2:
colour keyframes vary with both distance and time, and all icing colours
match at the loop boundary. EEVEE scene setup was verified; the headless
test renderer reported EGL context errors, so EEVEE image output needs
checking in your desktop Blender.

## Camera studies

Build Chromatic Pastries with RENDER_ANIMATION = False, or run Donut Composer.
In the resulting scene open gentle_orbit.py in Blender's Text Editor and run it.
Use View → Cameras → Active Camera in the 3D viewport, then play the timeline.

- MOVE = "orbit" swings 8 degrees either way around the pastry centre.
- MOVE = "dolly" moves the lens closer and back without changing focal length.

Edit MOVE and run again to switch. Each movement has its own reusable perspective
camera and cube pivot. Choose Studio | camera in Scene Properties to go back.
The rig uses pastry bounds, so the cursor and original camera can stay anywhere.
Rerun after changing the timeline, aspect ratio or layout. The camera loops once
over the full scene frame range. No render starts automatically. Choose a fresh
output path before rendering another take to avoid replacing earlier frames.
