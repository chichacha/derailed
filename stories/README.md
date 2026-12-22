# Stories · 物語

**The Journal — observe something, ask a question, see where it leads.**

[← DERAILED](../README.md) · [Read the stories](https://chichacha.github.io/derailed/#stories) · [Visit the experiments](../experiments/README.md)

The journal is a collection of visual essays, interactive explainers and field notes that begin with ordinary moments of curiosity. A conversation, an encounter with wildlife, a familiar object or a small observation can turn into an investigation of something unexpectedly interesting.

Some stories are playful. Some are analytical. Some are simply a way of paying closer attention.

## The journal collection

| Story | Detour | Format |
| :--- | :--- | :--- |
| [The Donut Diaries](https://chichacha.github.io/derailed/stories/donut-diaries/) | Diner nostalgia, procedural geometry and the anatomy of an ordinary pastry | Illustrated story series |
| [Full Circle — My First Wreath](https://chichacha.github.io/derailed/stories/full-circle-wreath/) | Botany, geometry and the art of arranging greenery | Interactive story and composer |
| [How did Vancouver move one hour away from Seattle?](https://chichacha.github.io/derailed/stories/vancouver-seattle/) | Clocks, coordinates and the geography of time | Interactive explainer |
| [Who is leading the sardines?](https://chichacha.github.io/derailed/stories/sardine-lab/) | Collective behaviour and emergent movement | Interactive simulation |
| [Find the Monkey](https://chichacha.github.io/derailed/stories/find-the-monkey/) | Curiosity, learning and testing the hard part first | Interactive lesson |
| [Five Ways to Make a Circle](https://chichacha.github.io/derailed/stories/kitchen-series/five-ways-to-make-a-circle/) | Batter, dough and the boundaries of culinary categories | Interactive field guide |
| [What makes a flat white different from a latte?](https://chichacha.github.io/derailed/stories/coffee-lab/) | Coffee recipes, composition and relationships | Interactive laboratory |
| [The Great Elk Identity Crisis](https://chichacha.github.io/derailed/stories/elk-identity-crisis/) | Wildlife, language and the ambiguity of names | Illustrated field note |

The [homepage source](../index.qmd) is the authoritative editorial index. This table is a guide to the collection, not a ranking of favourite stories.

## How a story takes shape

```mermaid
flowchart LR
    O["An ordinary observation"] --> Q["An unexpected question"]
    Q --> I["Investigation"]
    I --> F["Find the meaning"]
    F --> S["Tell the story"]
    I -. "Another rabbit hole" .-> Q
    classDef observe fill:#f3ead9,stroke:#a28a62,color:#263e3c
    classDef explore fill:#dce7e0,stroke:#839d91,color:#263e3c
    classDef tell fill:#dce6ee,stroke:#597e91,color:#263e3c
    class O,Q observe
    class I,F explore
    class S tell
```

This is a creative process, not a required sequence. A story may remain a personal observation; a larger investigation may move into the [research laboratory](../research/README.md).

## Editorial principles

| Principle | In practice |
| :--- | :--- |
| **Start with a genuine question** | Let curiosity lead rather than forcing an important-sounding premise. |
| **Make the invisible visible** | Use illustration, data, diagrams and interaction to reveal relationships or mechanisms. |
| **Give interaction a purpose** | Let the reader manipulate, compare, discover or understand something. |
| **Keep evidence and interpretation distinct** | Attribute sources and avoid turning a playful analogy into an unsupported factual claim. |
| **Respect the reader** | Use clear language, useful controls and a readable mobile layout. |
| **Leave room for personality** | Humour, ordinary observations and unanswered questions belong here too. |

> [!TIP]
> A story is not a dashboard with a decorative title. It has a question, a sequence of discoveries and a reason for the reader to keep exploring.

## Two ways to publish

| Approach | Examples | How it reaches the gallery |
| :--- | :--- | :--- |
| Quarto article | [Vancouver–Seattle](vancouver-seattle/index.qmd), [Sardine Lab](sardine-lab/index.qmd), [Find the Monkey](find-the-monkey/index.qmd) | The root Quarto project renders the QMD to HTML. |
| Standalone HTML | Coffee Lab, Kitchen Series, Elk Identity Crisis, Full Circle Wreath | The root project's explicit resource rules copy the story directory to the website output. |

Both approaches can use local CSS, JavaScript, data and visual assets. Choose the format that suits the story; a self-contained interactive page does not need to become a QMD.

```mermaid
flowchart TD
    Q["Story QMD"] --> R["Quarto render"]
    H["Standalone HTML + assets"] --> C["Resource copy"]
    R --> D["docs/stories/"]
    C --> D
    I["index.qmd · Journal entry"] --> R
    D --> G["GitHub Pages"]
    classDef source fill:#f3ead9,stroke:#a28a62,color:#263e3c
    classDef publish fill:#dce7e0,stroke:#839d91,color:#263e3c
    class Q,H,I source
    class R,C,D,G publish
```

<details>
<summary><strong>Working locally — story publishing checklist</strong></summary>

- [ ] Give the story a clear question, title and directory.
- [ ] Choose QMD or standalone HTML; keep story-specific assets with the story.
- [ ] Record sources, acknowledgements and limitations where relevant.
- [ ] For new standalone HTML directories, verify the resource rule in the [root Quarto configuration](../_quarto.yml).
- [ ] Add or update the journal entry in [index.qmd](../index.qmd).
- [ ] Run the website build from the repository root.
- [ ] Inspect the story, links, interactions and mobile layout.
- [ ] Commit the intended source files and generated website output.

```bash
# From the DERAILED repository root
quarto preview
quarto render
```

The public output is written to `docs/`. The independent research project is excluded from this render.

</details>

> [!NOTE]
> A published story can draw on the research laboratory without publishing every notebook or raw dataset. Select and prepare the evidence deliberately, and retain relevant source attribution.

---

*A question doesn't need to be important to be worth exploring.*
