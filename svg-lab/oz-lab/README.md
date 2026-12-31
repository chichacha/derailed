# OZ Lab
**DERAILED / An experiment in character systems**

A front-facing, editable SVG interpretation of Chi's Clay Oz Scarecrow. The Blender Python script remains untouched. This standalone starter is an exploration of paper-puppet rigging, not a mesh-to-SVG converter.

## Run locally
Unzip the archive. Copy the `oz-lab/` folder into DERAILED wherever experiments live. In a terminal inside `oz-lab/`:

```sh
python3 -m http.server 8000
```

On Windows, `py -m http.server 8000` also works. Open http://localhost:8000/ in your browser. Stop the server with Ctrl+C. No npm install, build step, CDN, or framework. A local web server is necessary because the module fetches JSON and SVG assets; opening index.html directly may fail.

## Playground
- Click a pose, or select a joint from the menu / pivot overlay; rotate it with the slider. Hips X/Y moves the body independently of its root.
- Swap left eye, right eye and mouth independently or select an expression. Left/right mean **the character's** left/right; in front view character-left is screen-right.
- Adjust pupil direction; the values use the original look-control range, converted to small SVG offsets.
- Wave or walk runs a procedural loop. Stop holds the displayed frame. Editing a body joint also stops motion.
- Export SVG downloads a standalone vector drawing of the current pose and face. Joint overlay/background/UI are excluded; hidden face variants, bone IDs, and local transforms remain. Open the file in a browser, Illustrator or Inkscape. Hidden options may require viewing the layers/XML panel. No raster image is embedded.
- Reset restores the neutral pose and original face.

## Files
```
oz-lab/
  index.html
  style.css
  scarecrow-preview.png    # rendered neutral SVG reference
  README.md
  data/
    characters.json         # renderer-neutral identity / asset references
    palette.json            # original full Blender COL palette
    expressions.json        # original EYES, MOUTHS and FACES vocabulary
    scarecrow-rig.json      # 2D-specific hierarchy, pivots, limits
    scarecrow-poses.json    # 2D-specific angles and hip offsets
  svg/scarecrow.svg         # editable rest pose, all facial variants
  js/rig2d.js               # reusable FK and replacement faces
  js/playground.js          # UI, animation and SVG export
  package.json             # ES module declaration, no runtime dependencies
  tests/core.mjs            # dependency-free rig logic tests
  tests/smoke.cjs           # optional browser checks (requires Playwright)
```

## How FK works
A bone is a named SVG group. Its origin is its pivot. The child group is nested inside the parent, so the browser composes all transforms for us. For example:

```xml
<g id="upper_arm.R" transform="translate(-36 -29) rotate(52)">
  <!-- sleeve paths -->
  <g id="forearm.R" transform="translate(0 46) rotate(3)">
    <!-- forearm paths and nested hand -->
  </g>
</g>
```

The rig computes local transforms as `translate(pivot) rotate(restAngle + poseAngle)`. A pivot is relative to its parent, not the canvas. Moving the shoulder rotates the elbow and hand as well. SVG coordinates: x right, y down; positive angles are clockwise. The JSON limits are practical editing limits, not anatomical constraints. The `look` bone retains its original name, but the pupils are translated in their individual SVG groups; it isn't a rotational joint.

## Mapping to Blender
- Shared **identity and vocabulary**: the Scarecrow's palette, names/features, main bones, expression state names and preset names.
- Renderer-specific implementation: art paths, numeric pivots/rotation angles, animation curves and layering. Blender's x/y/z Euler rotations and aim vectors do not map one-to-one to 2D angles.
- The SVG preserves root, hips, spine, chest, neck, head, bilateral arm/leg/hand/finger bones, hat_tip and look. Blender's eye/lid/mouth helper bones are represented by named replacement groups rather than deforming bones. IK handle bones aren't included: this first rig is FK only.
- The pose names Rest, Stand, Wave, Walk, Sit, Cheer and Sketch are from the source. Their values are hand-authored 2D interpretations. Eyes/mouth preset choices match the source FACES definitions, including null meaning leave unchanged.
- The flat painted-paper aesthetic is intentional; there is no attempt at realistic clay shading, skinning, depth, profile views or occlusion switching.
- A future Blender consumer can read the shared metadata, but the current Blender script has not been modified or connected to this project.

## Extend slowly
1. Edit the artwork in `svg/scarecrow.svg`. Keep group IDs, nesting and data attributes intact.
2. Edit pivots in the rig JSON when changing joint placement. Update the SVG's rest transforms too so the file opens correctly on its own.
3. Duplicate a pose in the pose JSON and edit the angles. The UI discovers the new preset.
4. Add another expression by combining existing variants in expressions.json. Adding an entirely new eye or mouth variant also needs artwork in the SVG.
5. Later, add Dorothy/Tin Man as separate assets using the same biped vocabulary. Lion/Toto need quadruped artwork; Crow needs an avian hierarchy. The UI currently loads the first catalog entry.

Run `node tests/core.mjs` for a dependency-free logic test (Node.js required).

Optional: run `node tests/smoke.cjs` while the server is running, with Playwright installed and Chromium available. Install Playwright and its Chromium browser if not present. Set `CHROMIUM_PATH` to use a system Chromium or `OZ_URL` to use a different server URL if needed. Runtime itself has no dependencies.
