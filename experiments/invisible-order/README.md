# Invisible Order · 見えない秩序

**One square. Many worlds.**

*A computational geometry exhibition inspired by the playful geometry of wooden building blocks.*

[← Experiments](../README.md) · [Enter Invisible Order](https://chichacha.github.io/derailed/experiments/invisible-order/) · [DERAILED](../../README.md)

> What looks like chaos may be a collection of tiny, perfectly obedient decisions.

Start with a square. Divide it, colour it, pull it apart and put it back together. Change the rules and an entirely different world appears — without adding or removing any of the original space.

Invisible Order is a little geometry school disguised as an art studio. No mathematical background is required. Curiosity is sufficient.

## 01 / Three ways to divide a square

| World | Starting point | Hidden rule | Visual character |
| :--- | :--- | :--- | :--- |
| **The Dissection · 分割** | One square | Recursively divide regions, then make straight, curved or circular cuts | Wooden blocks, playful puzzles |
| **The Neighbours · 縄張り** | Scattered points | Give every location to its nearest point | Cell-like territories, organic mosaics |
| **The Fragments · 接続** | A regular grid | Jitter its vertices, then split every grid cell into two triangles | Angular mosaics, stained glass |

```mermaid
flowchart TD
    S["One square · 600 × 600"] --> A["01 / Dissection"]
    S --> B["02 / Neighbours"]
    S --> C["03 / Fragments"]
    A --> A1["Recursive cuts"]
    B --> B1["Nearest-site boundaries"]
    C --> C1["Jittered grid + diagonals"]
    A1 --> W["Different worlds · same total area"]
    B1 --> W
    C1 --> W
    classDef base fill:#f3ead9,stroke:#a28a62,color:#263e3c
    classDef cut fill:#e8c9b9,stroke:#b77f70,color:#263e3c
    classDef cells fill:#dce7e0,stroke:#839d91,color:#263e3c
    classDef tri fill:#dce6ee,stroke:#597e91,color:#263e3c
    class S,W base
    class A,A1 cut
    class B,B1 cells
    class C,C1 tri
```

### World 01 — The Dissection

Imagine a carpenter with one square of wood and a very curious saw.

The algorithm begins with a rectangle representing the whole square. It repeatedly chooses the largest remaining rectangular region and splits it along a horizontal or vertical line. Each final rectangle may remain intact or receive a diagonal, curved or circular cut.

The interesting part is not the cut itself, but the **complement**: the two pieces must share the same boundary. A circle removed from a rectangle becomes an insert; its surrounding rectangle retains the hole.

```mermaid
flowchart TD
    A["Original square"] --> B["Left region"]
    A --> C["Right region"]
    B --> D["Piece 1"]
    B --> E["Piece 2"]
    C --> F["Piece 3 · surrounding region"]
    C --> G["Piece 4 · circular insert"]
    classDef tree fill:#e8c9b9,stroke:#b77f70,color:#263e3c
    classDef leaf fill:#f3ead9,stroke:#a28a62,color:#263e3c
    class A,B,C tree
    class D,E,F,G leaf
```

This is an illustrative splitting tree, not a particular generated seed. The actual algorithm uses region dimensions, seeded choices and complementary shapes.

> [!TIP]
> Try Beech & walnut with Wood-like grain. Then move **Reveal the pieces** to 100%. Can you identify which pieces once shared a cut?

### World 02 — The Neighbours

Suppose several imaginary little shops open inside the square. Every location is assigned to its closest shop. Where two shops are equally close, a boundary may form.

That is a **Voronoi diagram**. The points are called *sites*; the regions they generate are called *cells*.

For two sites, the line equidistant from both is the perpendicular bisector of the segment joining them. With many sites, only portions of those bisectors become actual cell boundaries.

<details>
<summary><strong>Geometry school — why the boundary is straight</strong></summary>

For a point $x$ and two sites $s_i$ and $s_j$, site $i$ is at least as close as site $j$ when

$$
\lVert x-s_i\rVert^2 \leq \lVert x-s_j\rVert^2
$$

Expanding both squared distances cancels the squared terms in $x$:

$$
2(s_j-s_i)\cdot x \leq \lVert s_j\rVert^2-\lVert s_i\rVert^2
$$

This is a linear inequality, defining one half-plane. The cell for a site is the intersection of its nearest-site half-planes with the original square.

Invisible Order implements this by starting each cell with the square and clipping it against every other site's bisector. No Voronoi library is required.

</details>

> [!TIP]
> Switch on **Show construction lines**. Locate the generating sites. Find two neighbouring cells, then imagine the line connecting their dots. The shared edge should be perpendicular to that connecting line.

A real-world detour: [KONBINI — The Territories](../../research/konbini/04_voronoi_territories.qmd) applies the same nearest-site principle to mapped convenience-store locations in Tokyo, using a different implementation in R and sf. The artwork here uses imaginary seeded sites; the research uses observed geographic coordinates.

### World 03 — The Fragments

Start with graph paper. Move the grid vertices slightly, keeping the perimeter on the square. Then choose one of the two diagonals in each quadrilateral.

The result is a triangular mosaic: angular, irregular and yet governed by a simple underlying grid.

For $k$ subdivisions along each axis, there are $k^2$ grid cells and two triangles per cell:

$$
N_{\text{triangles}}=2k^2
$$

In this exhibit, $k=\max(2,\operatorname{round}(n/2))$, where $n$ is the Complexity setting (using JavaScript rounding).

| Complexity | Grid | Triangles |
| :---: | :---: | :---: |
| 3 | 2 × 2 | 8 |
| 7 | 4 × 4 | 32 |
| 12 | 6 × 6 | 72 |

> [!NOTE]
> This is **grid-based triangulation**, not Delaunay triangulation. The diagonals are selected by the seeded generator rather than by a Delaunay criterion. Both create triangles, but they answer different geometric questions.

## 02 / Randomness has a grammar

The seed chooses the variations. The algorithm defines the rules.

| Control | What changes? |
| :--- | :--- |
| Seed | The reproducible pseudo-random choices |
| Complexity | Number of recursive splits, Voronoi sites or grid subdivisions, depending on the world |
| Colour collection | Pigments, not geometry |
| Surface | Flat pigment, paper grain or wood-like grain |
| Reveal the pieces | Display translations, not the original piece geometry |
| Show construction lines | Boundaries and, where applicable, construction points |
| Another world | A new random seed |
| Reset | Today's seed and original studio settings |
| Export SVG | The current vector artwork, including its visible display settings |

The default seed is derived from the visitor's **local calendar date** in MMDDYYYY form. For example, December 5, 2026 becomes `12052026`. The next visit on another day starts with another world. A numeric seed and the same mode and complexity reproduce the geometry; the remaining display settings determine the appearance.

```mermaid
flowchart LR
    S["Seed"] --> G["Seeded geometry engine"]
    M["World + complexity"] --> G
    G --> P["Piece paths + areas"]
    S --> C["Seeded colour choices"]
    K["Colour collection"] --> C
    P --> V["SVG artwork"]
    C --> V
    T["Surface + reveal + guides"] --> V
    P --> I["Piece inspector"]
    V --> E["SVG export"]
    classDef geometry fill:#dce7e0,stroke:#839d91,color:#263e3c
    classDef style fill:#f3ead9,stroke:#a28a62,color:#263e3c
    classDef output fill:#dce6ee,stroke:#597e91,color:#263e3c
    class S,M,G,P geometry
    class C,K,T style
    class V,I,E output
```

## 03 / Nothing added. Nothing lost.

The original square is 600 × 600 SVG units, so its area is

$$
A_{\text{square}} = 600^2 = 360{,}000
$$

The studio reports the sum of its calculated piece areas as a percentage of the original square. The intended partition satisfies

$$
\sum_{i=1}^{N} A_i = 360{,}000
$$

A complementary cut preserves the original area, however irregular the two resulting shapes look. Voronoi cells partition the square by nearest site; the grid-based triangles partition its quadrilateral cells.

<details>
<summary><strong>For the mathematically curious — how are the pieces measured?</strong></summary>

| Shape | Method used by the exhibit |
| :--- | :--- |
| Polygon or triangle | Shoelace formula |
| Rectangle | Width × height |
| Circle | $\pi r^2$ |
| Rectangle with circular hole | Rectangle area minus circle area |
| Complementary curved pieces | Integrate the quadratic boundary; subtract the first area from the rectangle area |

The shoelace formula finds the area of a simple polygon from its ordered vertices:

$$
A=\frac{1}{2}\left|\sum_{i=1}^{m}(x_i y_{i+1}-x_{i+1}y_i)\right|
$$

The next vertex after the last is the first vertex. Imagine walking around a polygon's edges and accumulating signed contributions.

</details>

> [!IMPORTANT]
> The area percentage is a useful reconciliation check, not a complete geometric proof. Overlap and gaps could cancel numerically. Floating-point arithmetic and the displayed rounding also limit precision. The reveal slider intentionally separates the rendered shapes; the area statistic still describes the underlying pieces.

## 04 / The anatomy of a piece

Open **Look closer** and hover, tap or use the keyboard to inspect a piece. Click or press Enter to pin it.

| Measurement | Meaning |
| :--- | :--- |
| Area | Calculated area of the original piece in SVG units² |
| Area weight | Percentage of the original square |
| Perimeter | Approximate SVG path length, including hole boundaries where present |
| Width / height | Dimensions of its bounding box, not necessarily its actual edges |
| Colour | Hex pigment assigned to the piece |

### Imagine it as a physical object

The inspector can translate the geometry into hypothetical physical dimensions, volume and mass.

For a square of physical side length $L$ cm, piece area $A$ in SVG units², uniform thickness $t$ cm, and density $\rho$ g/cm³:

$$
A_{\text{physical}} = A\left(\frac{L}{600}\right)^2
$$

$$
V = A_{\text{physical}}t
\qquad
m = V\rho
$$

**A little puzzle:** imagine a piece occupying 25% of a 20 cm square. It is 1 cm thick, with density 0.65 g/cm³. What is its mass?

<details>
<summary>Reveal the answer</summary>

The whole square is 400 cm². A quarter is 100 cm². The volume is 100 cm³, and the mass is **65 g**.

Double the square's side length while keeping thickness and density constant: the area and mass become four times larger, not twice as large.

</details>

> [!WARNING]
> This is an idealized estimate for a solid, uniformly thick piece. The displayed wood-like grain is a procedural SVG texture, not a measured material. Exported artwork is not automatically a fabrication-ready cutting plan; allowances for tool width, tolerances and manufacturing constraints would need separate consideration.

## 05 / A small curriculum in curiosity

Try these little investigations in the [studio](https://chichacha.github.io/derailed/experiments/invisible-order/). There is no score.

- [ ] **The conservation game:** explore all three worlds with one seed and compare their reported total area.
- [ ] **A change of mood:** pin a piece, then switch colour collections and surfaces without changing geometry. Does its area change?
- [ ] **Good fences:** reveal Voronoi construction points and find an unusually large or small territory.
- [ ] **Count the fragments:** predict the triangular piece count before changing Complexity.
- [ ] **The imaginary woodshop:** inspect a piece and change the physical side length, thickness and density. Which settings scale mass linearly?
- [ ] **The daily collection:** save an SVG from today's seed and return on another day. Same rules, another world.
- [ ] **The curator's challenge:** find a configuration that looks like chaos, then explain the simple rules that generated it.

## 06 / Behind the curtain

<details>
<summary><strong>Implementation notes — read the source</strong></summary>

The exhibit lives in a single [index.html](index.html), with inline CSS, SVG and vanilla JavaScript. Geometry is generated in the browser, not downloaded from a data service.

| Function or component | Responsibility |
| :--- | :--- |
| `dailySeed()`, `rng()` | Calendar seed and deterministic pseudo-random sequence |
| `dissections()` | Recursive rectangle partitioning and complementary cuts |
| `clip()`, `voronoi()` | Half-plane clipping and nearest-site cells |
| `triangles()` | Perturbed grid and seeded diagonals |
| `area()`, `poly()` | Polygon area and SVG path representation |
| `render()` | Palette assignment, SVG paths, procedural grain and reveal translations |
| `inspect()`, `physicalMetrics()` | Piece measurements and hypothetical physical conversion |
| SVG export handler | Serialize the current artwork and save it as an SVG |

Surface grain uses SVG `feTurbulence` and related filter primitives. The inspector uses browser SVG geometry methods for path length and bounds. Colour choices use a separate seeded random stream, so palette changes do not alter the geometry.

To work locally, open the HTML file in a modern browser or run `quarto preview` from the DERAILED repository root. The root resource rule copies the experiment to `docs/experiments/invisible-order/` during a website render.

</details>

## Further detours

| If you enjoy… | Wander into… |
| :--- | :--- |
| Geometric territories in the real world | [KONBINI — The Territories](../../research/konbini/README.md) |
| Wooden shapes and combinatorics | [Pentomino Pattern Lab](../pentomino-lab/index.html) |
| Bringing shapes into three dimensions | [Pentomino GLB Studio](../pentomino-glb-lab/index.html) |
| Colour, paper, wood and other imaginary surfaces | [Material Lab](../material-lab/index.html) |
| Numbers becoming organic forms | [The Garden of Numbers](../full-circle-garden/index.html) |

---

**Different rules. The same whole.**

*Nothing added. Nothing lost.*
