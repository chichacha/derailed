# DERAILED.

**One thing led to another.**

*An independent studio of curiosity · 好奇心の研究室*

DERAILED is a personal research and creative practice at the intersection of data, mathematics, geography, nature and design. It is a place to investigate ordinary things, make hidden patterns visible, and follow questions beyond their original destinations.

Sometimes the result is an interactive story. Sometimes it is a piece of generative art, a map, a research notebook, or simply a better question.

There is no fixed destination.

[Visit DERAILED](https://chichacha.github.io/derailed/) · [Explore the experiments](https://chichacha.github.io/derailed/experiments/index.html)

## The studio

| Space | What happens there |
| --- | --- |
| **[Stories](https://chichacha.github.io/derailed/#stories)** | Visual essays, interactive explainers, observations and personal discoveries. |
| **[Experiments](https://chichacha.github.io/derailed/experiments/index.html)** | Small interactive laboratories for exploring mathematical ideas, creative coding and visual systems. |
| **[Research](research/)** | Reproducible investigations, open-data exploration and working notebooks. Not everything in the laboratory becomes a public exhibit. |

### Recurring fascinations

- **Mathematics & form** — numbers, tilings, tessellations, spatial relationships and the hidden order of things.
- **Colour & matter** — palettes, textures, procedural materials and visual composition.
- **Motion, sound & forces** — flow fields, oscillation, movement and the geometry of invisible phenomena.
- **Place & pattern** — urban morphology, cartography, open geographic data and the distinctive signatures of places.
- **Everyday curiosity** — nature, photography, ordinary objects and the unexpectedly interesting details of daily life.

These are threads to follow, not categories to be confined by.

## How things are made

Some projects begin with a visual idea and become investigations into the rules that produce it. Others begin with evidence and reveal patterns worth turning into stories or artwork.

Both approaches are welcome.

> A question doesn't need to be important to be worth exploring.

The studio values experimentation before premature abstraction, evidence before interpretation, and interaction as a way to discover rather than merely decorate. A research result can stand on its own; it does not need to become an exhibition.

### The research laboratory

The [research directory](research/) is a separate Quarto project. It is where data preparation, analytical reasoning, reproducible notebooks and visual studies can develop independently of the public website.

[KONBINI / コンビニ](research/konbini/) is an example of this research-first approach: an investigation into the geography of convenience stores in Tokyo, from administrative composition and spatial concentration to nearest-neighbour distances and Voronoi territories. Its [data preparation notes](scripts/README-konbini-kanto.md) document the source data and workflow.

Research uses explicit definitions, source provenance and validation where appropriate. Exploratory results are not automatically claims about the real world.

## Behind the scenes

The studio is built with Quarto, R, JavaScript, HTML, CSS/SCSS, SVG and a growing collection of creative-coding and visualization tools. Open data and computational methods provide the raw material for many of its investigations.

```text
derailed/
├── index.qmd        # Public homepage
├── stories/         # Editorial pieces and interactive stories
├── experiments/     # Interactive creative laboratories
├── research/        # Independent Quarto research project
│   └── _output/     # Local rendered research (gitignored)
├── scripts/         # Data preparation and exploration
├── data/raw/        # Local raw data and caches (gitignored)
├── docs/            # Generated public site, tracked for GitHub Pages
└── _quarto.yml      # Public website configuration
```

### Preview and build the gallery

Run from the repository root:

```bash
quarto preview
quarto render
```

The public site renders to `docs/` and is served through GitHub Pages. Commit the intended source changes and generated website output when publishing.

Standalone HTML stories and experiments are copied through the resource rules in the root `_quarto.yml`. They do not need to be converted to QMD files.

### Work in the laboratory

Run from the repository root to render the independent research project:

```bash
cd research
quarto render
```

Or render one notebook at a time:

```bash
quarto render konbini/04_voronoi_territories.qmd
```

Research outputs go to `research/_output/`. The top-level website render explicitly excludes `research/**`, so publishing the gallery does not rerun the research notebooks.

The research source is version-controlled; raw data, local caches and rendered research outputs are not generally committed. Some notebooks require locally prepared data and R packages before they can render.

---

**DERAILED.** — One thing led to another.

*No fixed destination.*
