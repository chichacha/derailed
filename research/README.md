# Research · 研究室

**The laboratory behind DERAILED.**

[← DERAILED](../README.md) · [Visit the gallery](https://chichacha.github.io/derailed/)

Not everything begins with an artwork. Sometimes a question comes first, and the process of investigating it reveals something worth making. This is where those questions are explored through data, mathematics, computation and visual investigation.

> A factory produces things reliably. A discovery factory produces understanding.

## The research collection

| Collection | Research question | Methods | Stage |
| :--- | :--- | :--- | :--- |
| [KONBINI / コンビニ](konbini/README.md) | What hidden spatial patterns emerge from the geography of convenience stores in Tokyo? | Spatial analysis, location quotients, sampling lattices, nearest neighbours, Voronoi tessellation | Research foundation |

The collection is intentionally open-ended. New investigations can begin without a commitment to make a public exhibit.

## From curiosity to understanding

```mermaid
flowchart LR
    Q["Curiosity<br/>Observe and ask"] --> M["Market<br/>Find evidence"]
    M --> P["Pantry<br/>Prepare reusable inputs"]
    P --> K["Test kitchen<br/>Investigate and validate"]
    K --> D{"What emerged?"}
    D --> R["Research findings"]
    D --> S["Interactive story"]
    D --> A["Artwork or experiment"]
    K -. "Better questions" .-> Q
    classDef entry fill:#f3ead9,stroke:#a28a62,color:#263e3c
    classDef process fill:#dce7e0,stroke:#839d91,color:#263e3c
    classDef outcome fill:#dce6ee,stroke:#597e91,color:#263e3c
    class Q,M entry
    class P,K,D process
    class R,S,A outcome
```

The market, pantry and test kitchen are a working metaphor, not a mandatory technical architecture. The public gallery is one possible destination.

> [!TIP]
> The point of a notebook is not just to show the answer. It should preserve enough of the investigative process that a future reader can understand how the answer was reached, inspect the evidence and ask a new question.

## Working principles

| Principle | Practice |
| :--- | :--- |
| **Evidence first** | Preserve original observations and document their provenance before interpreting them. |
| **Define the grain** | State what a row, feature, site or unit of analysis actually represents. |
| **Explore before abstracting** | Work in small, inspectable steps; extract shared preparation once recurring patterns emerge. |
| **Make assumptions visible** | Record boundaries, classifications, denominators, units and missing observations. |
| **Validate the mechanics** | Use assertions and reconciliation checks alongside visual inspection. |
| **Interaction with purpose** | Use static figures to communicate, interactive figures to investigate, and both when teaching. |
| **Leave room for surprise** | Distinguish an observation from a hypothesis; allow a new question to redirect the investigation. |

## Gallery and laboratory

```mermaid
flowchart TB
    subgraph Gallery["Public gallery"]
        W["Root Quarto project"] --> H["docs/"]
        H --> G["GitHub Pages"]
    end
    subgraph Laboratory["Independent research project"]
        D["Local source data and caches"] --> N["R + Quarto notebooks"]
        N --> O["research/_output/"]
    end
    N -. "Deliberately selected and prepared assets" .-> W
    classDef gallery fill:#f3ead9,stroke:#a28a62,color:#263e3c
    classDef lab fill:#dce7e0,stroke:#839d91,color:#263e3c
    class W,H,G gallery
    class D,N,O lab
```

The root [website configuration](../_quarto.yml) explicitly excludes `research/**` from its render targets. The laboratory has its own [Quarto configuration](_quarto.yml), with output directed to `_output/`.

> [!IMPORTANT]
> Publishing the gallery does not require rerunning computationally expensive research. Notebook source is version-controlled and visible in the public GitHub repository; raw data and rendered research outputs are local and gitignored. This is a separate publishing workflow, not a privacy boundary.

## A small research toolkit

| Layer | Tools | Purpose |
| :--- | :--- | :--- |
| Investigation | R, tidyverse, sf | Inspect, transform, model and analyse data |
| Communication | ggplot2, gt | Compose static figures and analytical tables |
| Exploration | Leaflet | Inspect geographic features interactively |
| Publication | Quarto, Markdown, SCSS | Combine evidence, explanation, code and design |
| Reproducibility | Git, input fingerprints, session information | Record source versions and computational context |

<details>
<summary><strong>Working locally — render commands</strong></summary>

From the repository root:

```bash
# Public gallery only
quarto render

# Enter the laboratory
cd research

# Render all research notebooks
quarto render

# Or render just one investigation
quarto render konbini/04_voronoi_territories.qmd
```

Research output is written to `research/_output/`. Individual collections may require specific R packages, local data or font setup; see their own READMEs before rendering.

</details>

<details>
<summary><strong>Starting a new research collection — suggested checklist</strong></summary>

- [ ] Describe the research question and scope.
- [ ] Inventory the source observations, provenance and grain.
- [ ] Record data preparation steps and local prerequisites.
- [ ] Establish shared definitions, units and validation checks.
- [ ] Explore in notebooks, recording surprises and limitations.
- [ ] Decide which results, if any, belong in a public story or experiment.
- [ ] Document how another reader can reproduce or continue the work.

This is a guide, not an admission test. Small questions are welcome.

</details>

---

*Some detours lead to discoveries. Some discoveries lead to more detours.*
