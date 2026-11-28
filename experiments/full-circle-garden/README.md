# Full Circle 02 — Parallel Gardens

**Same geometry. A different imagination.**

This is one garden engine with multiple artistic worlds, not separate copies of the application. A world can be inspired by a place, art movement, fictional universe, season, or imaginary rule.

## Files

- `index.html`: shared workspace and CSS
- `engine.js`: geometry, filtering, drawing, animation, world portal, locale selection and export
- `worlds/original.js`: original Edition 02 design and six studies
- `worlds/japanese.js`: 数の庭, with its own art direction and five additional motifs
- `worlds/wonderland.js`: Down the Rabbit Hole, seven new storybook motifs and six studies
- `worlds/midnight.js`: The Garden After Midnight, six celestial motifs and six studies
- `worlds/geometric.js`: The Geometric Conservatory, seven geometric motifs and six studies
- `worlds/upside-down.js`: The Upside-Down Garden, six improbable motifs and six studies with alternative growth laws
- `locales/ja.js`: Japanese interface dictionary, independent of worlds

World and locale scripts are plain JavaScript configuration objects instead of fetched JSON so local file:// previews work without a server. They have no rendering code. All assets are local, with no external runtime dependencies. Quarto's existing experiments/ resources rule copies these files into docs during rendering.

## World contract (v2)

Register a unique key on `window.GardenWorlds` and include the script before engine.js. Use the existing worlds as examples.

- id, label, lang, title, kicker, lede, optional subtitle and English lede
- composer and customTitle: editorial voice
- theme: CSS tokens (paper, ink, muted, line, accent, panel)
- palettes and paletteLabels: arrays of at least two six-digit hex colors
- papers and paperLabels: background/foreground color pairs
- shapes: optional SVG path definitions in normalized coordinates, with labels
- mixed: optional ordered set of shape IDs for modular assignment
- defaults and presets: complete valid control values; retain the six stable study IDs (sunflower, eccentric, prime, spiral, porcelain, confetti)
- descriptions: study subtitles
- optional preset growthRule: normal (default), inward, mirror, inwardMirror. Inward uses r/R = (1 − n/N)^p; mirror negates the angular direction. The law selector is exposed in the Upside-Down world.

A portal crossing preserves the divergence angle, count, radial exponent, filter and current growth progress. It stops active animation and swaps the appearance to the corresponding study in the destination world. All worlds except Upside-Down use the original geometry. Upside-Down applies the destination study's growth rule, deliberately changing coordinates without changing the base parameters or selected indices. Leaving it restores ordinary geometry. Loading a preset explicitly applies that study's complete configuration. Language changes only interface text, not the artwork; Auto follows the world's preferred locale. Artwork names and cultural palette names belong to the world rather than the interface locale.

JSON exports include world, language, actual palette colors, paper colors and custom shape definitions. SVG/PNG exports show the current visual world.

## Future world ideas (not yet implemented)

- The Beauty of Broken Things: kintsugi-inspired tessellation and reconstruction (a distinct Full Circle edition).
- A world inspired by an art movement, a season, or a fictional place.

## Local checks

Open index.html directly, or render the Quarto site. Verify all six worlds, including inward growth and reflected winding, and return to original, Auto/English/Japanese, each preset, all world-specific shapes, custom palette, modulo filters, growth/morphing, and SVG/PNG/JSON exports. Re-render docs before merging.
