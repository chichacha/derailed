# SVG Lab

An independent DERAILED creative-coding experiment: clean vector geometry, soft materials, reusable characters and playful motion.

## First experiment: Oz Reimagined

The character designs originated in Chi's own 2021 Procreate drawings. This library contains six editable vector reinterpretations: scarecrow, tin woodman, lion, girl, terrier, and crow. Each SVG is self-contained (no bitmap or external dependency). Original drawings and Blender files are not included. The static SVGs are the source assets; rigged versions live separately.

## Try the playground

From the repository root:

```sh
python3 -m http.server 8000
```

Open http://localhost:8000/svg-lab/playground/ in a browser. No npm packages or build step. Select any character, and try the lion's expression, head and tail controls, 12 fps idle motion, and current-pose SVG export. The other five characters are static for now. Open the exported SVG in Illustrator for manual edits.

## Structure

- `characters/oz/assets/`: original vector asset exports and character sheet
- `characters/oz/rigs/`: independent rigged SVG and JSON joint/variant definition
- `characters/oz/expressions/`: named expression presets
- `src/`: small reusable SVG rig controller
- `playground/`: browser-based experiment
- `primitives/`, `materials/`, `generators/`: future reusable geometric building blocks, appearance and procedural composition

The rig uses group IDs and explicit pivots in SVG user units, not skeletal weights. Facial variants are separate native vector groups; JavaScript toggles visibility. Static asset exports remain unchanged. The idle motion is intentionally stepped, inspired by clay animation.

Next experiments: tin arm joints, character-specific accessories, reusable material palettes, spatial primitives and eventually animation timelines.

## New experiment: OZ Lab — Scarecrow FK rig

[OZ Lab](oz-lab/README.md) is a self-contained articulated Scarecrow study based on the Clay Oz Blender character specification. It includes 22 named rig groups, pose presets, independent eye and mouth swaps, procedural walk/wave loops, and editable SVG export. The original Oz vector assets and Lion playground remain unchanged.

With the server above running, open http://localhost:8000/svg-lab/oz-lab/ to try it. See the OZ Lab README for the shared JSON specifications, rigging conventions, tests, and limitations.
