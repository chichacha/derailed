# Experiments · 実験室

**A small museum of curiosity · 好奇心の博物館**

[← DERAILED](../README.md) · [Enter the museum](https://chichacha.github.io/derailed/experiments/index.html) · [Research laboratory](../research/README.md)

A collection of mathematical worlds, imaginary materials, interactive tools and beautifully unnecessary things. Each experiment starts with a question or a rule and makes it possible to play with the consequences.

Some are useful. Some are strange. Some become artwork. All are opportunities to learn something through making.

## The museum floor

| Room | Collection | Fascination |
| :---: | :--- | :--- |
| 01 | [Mathematics & Form](#room-01--mathematics--form) | Order beneath apparent chaos |
| 02 | [Colour & Matter](#room-02--colour--matter) | What colours could become |
| 03 | [Motion & Forces](#room-03--motion--forces) | Invisible influences made visible |
| 04 | [Depth & Space](#room-04--depth--space) | Escape the plane |
| 05 | [Place & Pattern](#room-05--place--pattern) | The geometry of familiar places |

The [live gallery](https://chichacha.github.io/derailed/experiments/index.html) is the visitor's catalogue, with collection and complete-index views. This README is its companion guide for understanding and continuing the work.

### Room 01 — Mathematics & Form

| Collection | Exhibit | Underlying ideas |
| :--- | :--- | :--- |
| Full Circle 01 | [Full Circle](https://chichacha.github.io/derailed/experiments/full-circle-lab/) | Digits, constants, circular patterns |
| Full Circle 02 | [The Garden of Numbers](https://chichacha.github.io/derailed/experiments/full-circle-garden/) | Phyllotaxis, golden angle, growth |
| Full Circle 03 | [The Shape of Numbers](https://chichacha.github.io/derailed/experiments/full-circle-shape-of-numbers/) | Fibonacci threads, sculpture, 3D geometry |
| Full Circle 04 | [The Shape of Sound](https://chichacha.github.io/derailed/experiments/full-circle-shape-of-sound/) | Oscillation, ratios, Lissajous figures, Web Audio |
| Invisible Order | [Invisible Order](https://chichacha.github.io/derailed/experiments/invisible-order/) | Dissection, Voronoi cells, triangular mosaics |
| Pentomino 01 | [Pentomino Pattern Lab](https://chichacha.github.io/derailed/experiments/pentomino-lab/) | Tilings, combinatorics, arrangements |
| Pentomino 02 | [Pentomino GLB Studio](https://chichacha.github.io/derailed/experiments/pentomino-glb-lab/) | 3D form, materials, GLB export |

### Room 02 — Colour & Matter

| Exhibit | Underlying ideas |
| :--- | :--- |
| [Colour Lab: Generate](https://chichacha.github.io/derailed/experiments/colour-lab/) | Harmony, contrast, reusable palette tokens |
| [Colour Lab: Curate](https://chichacha.github.io/derailed/experiments/colour-lab-curate/) | Curation, personal taste, palette collections |
| [Material Lab](https://chichacha.github.io/derailed/experiments/material-lab/) | Procedural textures, grain, simulated light, moodboards |

### Room 03 — Motion & Forces

| Exhibit | Underlying ideas |
| :--- | :--- |
| [The Gentle Wanderer](https://chichacha.github.io/derailed/experiments/invisible-forces/) | Seeded vector fields, organic trajectories |
| [The Vortex Garden](https://chichacha.github.io/derailed/experiments/invisible-forces-vortex-garden/) | Attractors, repellers, competing influences |

### Room 04 — Depth & Space

| Exhibit | Underlying ideas |
| :--- | :--- |
| [Parallel Playground](https://chichacha.github.io/derailed/experiments/invisible-forces-between-layers/) | Layered fields, spatial composition, retro materials |

### Room 05 — Place & Pattern

| Collection | Exhibit | Underlying ideas |
| :--- | :--- | :--- |
| Urban Fingerprints | [Streets of Direction](https://chichacha.github.io/derailed/experiments/urban-fingerprints/) | Street orientation, hierarchy, spatial structure |
| Urban Fingerprints | [Greater Tokyo](https://chichacha.github.io/derailed/experiments/urban-fingerprints-tokyo/) | Street-network portraits |
| Urban Cutouts | [Shapes of Dwelling](https://chichacha.github.io/derailed/experiments/urban-cutouts/) | Building footprints, size and shape |
| Urban Cutouts | [Greater Tokyo](https://chichacha.github.io/derailed/experiments/urban-cutouts-tokyo/) | Building morphology in familiar places |

## A museum of ideas, not just a catalogue of apps

```mermaid
flowchart LR
    N["Numbers"] --> F["Form"]
    N --> S["Sound"]
    F --> G["Geometry"]
    G --> P["Place"]
    C["Colour"] --> M["Materials"]
    M --> F
    V["Forces"] --> T["Motion"]
    T --> D["Depth"]
    D --> F
    G -. "Real-world patterns" .-> P
    classDef math fill:#dce6ee,stroke:#597e91,color:#263e3c
    classDef material fill:#f3ead9,stroke:#a28a62,color:#263e3c
    classDef motion fill:#dce7e0,stroke:#839d91,color:#263e3c
    class N,F,S,G,P math
    class C,M material
    class V,T,D motion
```

The connections are conceptual, not software dependencies. Techniques discovered in one room can inspire work in another: a mathematical tessellation can become an urban map, a palette can become a material, and a numerical sequence can become sound.

## The workbench

| Practice | Tools and techniques |
| :--- | :--- |
| Computational geometry | Polygon dissection, tilings, Voronoi tessellation, spatial arrangements |
| Generative systems | Seeded randomness, mathematical rules, gradients and procedural noise |
| Visual expression | SVG, Canvas, CSS, palettes, typography and texture |
| Spatial exploration | R, sf, OpenStreetMap extracts and prepared geographic assets |
| Three-dimensional form | Three.js, materials and GLB |
| Sound | Web Audio, numerical ratios and oscillation |
| Interactive publishing | HTML, JavaScript, browser controls and static hosting |

> [!TIP]
> The most useful experiment may be one that teaches a new technique, even if its final artwork is not particularly successful. Preserve the lesson, not just the polished result.

## Design principles

- Make rules visible through interaction.
- Give the visitor meaningful controls rather than a wall of parameters.
- Preserve reproducible seeds where appropriate.
- Separate the underlying model from its palette, texture and display.
- Keep independent experiments usable without requiring a server where practical.
- Treat open data as evidence with provenance, not merely as visual material.

<details>
<summary><strong>Shared components and developer notes</strong></summary>

- [Colour System v1](shared/colour-system.js) — reusable feature colours and light/dark neutrals.
- [Pentomino Pattern Lab notes](pentomino-lab/README.md)
- [Colour Lab: Generate notes](colour-lab/README.md)
- [Colour Lab: Curate notes](colour-lab-curate/README.md)

Keep shared engines in `experiments/shared/` when reuse is established. Individual experiment interfaces, assets and prepared data belong in their own directories. Avoid abstracting every small experiment prematurely.

</details>

## From experiment to exhibition

```mermaid
flowchart TD
    Q["Question or visual idea"] --> P["Small playable prototype"]
    P --> E["Explore parameters and rules"]
    E --> D{"What did we learn?"}
    D --> X["Refine an exhibit"]
    D --> R["Investigate further"]
    D --> L["Keep the lesson"]
    R -.-> P
    classDef start fill:#f3ead9,stroke:#a28a62,color:#263e3c
    classDef explore fill:#dce7e0,stroke:#839d91,color:#263e3c
    classDef result fill:#dce6ee,stroke:#597e91,color:#263e3c
    class Q,P start
    class E,D explore
    class X,R,L result
```

Research-driven experiments can begin in [research/](../research/README.md). The public gallery need not contain every intermediate calculation or discovery.

<details>
<summary><strong>Working locally — adding an experiment</strong></summary>

- [ ] Establish the question, rule or visual idea.
- [ ] Create a self-contained experiment directory under `experiments/`.
- [ ] Provide sensible defaults, meaningful controls and a short explanation.
- [ ] Inspect mobile layout, keyboard access and performance.
- [ ] Check data provenance and attribution for external assets.
- [ ] Add the exhibit to the [gallery index](index.html) using its collection and accession conventions.
- [ ] Render the public website and inspect the generated output.
- [ ] Commit the intended source files and generated assets.

```bash
# From the repository root
quarto preview
quarto render
```

The root Quarto project's resource rules copy `experiments/` into `docs/experiments/`. Experiments are generally standalone HTML pages; they do not need individual QMD wrappers.

</details>

> [!NOTE]
> Some experiments rely on external browser libraries or locally prepared data during development. Static hosting does not mean that every experiment works entirely offline.

---

*Curiosity has no roadmap. Find your own rabbit hole.*
