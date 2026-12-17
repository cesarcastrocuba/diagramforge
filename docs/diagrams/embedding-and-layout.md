# Embedding and layout

How a diagram is drawn in Word and PowerPoint, how it fits a page, and how DiagramForge places the
elements when the YAML gives no positions. Where a diagram goes inside a document (slides,
captions, landscape pages) is the host forge's job: DocForge's is in
[Diagrams in documents](in-documents.md).

## In presentations

`diagramforge.pptx` draws the scene with native PowerPoint shapes and connectors glued to the
boxes, scaled into the region the host gives it and centred. A relation that shares its pair
with another one keeps its offset scene geometry and is the one case where a connector is not
glued, so the pair stays visible as two lines. Given a slide region, the layout reports the
smallest text it would print there (`scene_slide_font_size`, the `smallest_text` of
`diagramforge report`).

## In Word

`diagramforge.docx` draws the same scene as native DrawingML shapes inside one inline group,
so the diagram flows with the text instead of floating over it and its caption
cannot drift away from it. Boxes are rounded rectangles, a database is a `can`,
a person's head is an ellipse, boundaries are dashed frames, and every relation
carries its label on a white text box. The drawing is scaled down to the section's
text width (page width minus margins), never up, keeping its aspect ratio; the
layout has already wrapped the lines, so Word does not re-wrap them.

Word only glues connectors inside a drawing canvas, so the arrows are not glued to
the boxes: they point at the right places, but they do not follow a box moved in
Word. The caption is a centred, italic paragraph under the drawing.

## Page orientation

A diagram wider than the three columns a portrait page prints cleanly is better on a page of its
own, turned sideways, than scaled down until its text is unreadable. `diagramforge.page` decides:
`auto` (the default) chooses landscape only for a diagram the portrait page would have to shrink
past the three-column measure, and only when the landscape page prints it larger. A diagram that
never raised `diagram_too_wide` stays on a portrait page. Force one or the other per diagram:

```yaml
type: c4-container
orientation: landscape   # auto, portrait or landscape

elements:
  - {id: a, kind: container, label: API, at: [0, 0]}
```

The same field works for every diagram type. `diagramforge layout` keeps it, so a frozen layout
still renders the way you saw it. The host turns the page: DocForge sets the heading and the
figure on a landscape page in PDF and in Word.

## Two-way relations

The C4 convention is one arrow per relationship, labelled from the side that
starts it. A two-headed arrow is only for a symmetric relationship where neither
side is the caller, such as replication, synchronisation or a peer exchange:

```yaml
relations:
  - {from: primary, to: replica, label: Replicates to, bidirectional: true}
```

It draws one line with an arrowhead at each end and one label, in all three
outputs. `bidirectional` is available in `c4-context`, `c4-container`,
`c4-component` and `deployment`. In a sequence diagram it is an error (draw the
reply as its own message), in a data flow and in a swimlane too (draw the return
as a second named flow). A two-way relation plus a second relation in the
opposite direction is `diagram_syntax`, because the pair would be drawn twice.
Mermaid `BiRel` and D2 `<->` import as one two-way relation.

## Automatic layout

`at` is optional. When no element has `at`, the diagram uses `layout: auto` and
DiagramForge places every element with a deterministic layered layout: longest-path
ranks over the relations (a cycle is broken at the relation that closes it, in
YAML order), persons pinned to the first rank, four barycenter sweeps with ties
in YAML order, boundary members kept contiguous inside each rank, external
elements on the far side of the boundary block (right in `TB`, bottom in `LR`),
and empty cells inserted where a straight line would pass through an element of
a middle rank. `direction: TB` (default) or `direction: LR` chooses the flow
axis; it only applies to `auto`.

A bounded repair pass then moves elements involved in a line crossing or a
boundary problem to free cells while that lowers
`1000 * crossings + 1000 * boundary problems + Manhattan relation length in
cells`, so an ordinary C4 diagram comes out without crossings.

`layout: grid` is the default when every element has `at`. Mixing placed and
unplaced elements, `layout: auto` with an `at`, or `layout: grid` without one is
the error `diagram_layout_mixed`.

```yaml
type: c4-container
layout: auto
direction: LR
elements:
  - id: api
    kind: container
    label: Payments API
    technology: Java
    description: Receives order payments
  - id: db
    kind: database
    label: Transactions DB
    technology: Azure SQL
relations:
  - from: api
    to: db
    label: Reads and writes
    technology: JDBC
```

An automatic diagram then goes through the same grid layout and the same
validation as a hand-placed one. If a line still crosses an element or two frames
overlap, the problem tells you to set `at` by hand for those elements. Freeze the
computed coordinates to adjust them:

```bash
# Print the same YAML with the computed at filled in and layout removed
diagramforge layout diagrams/payments.yaml
```

## Flow arrangement

`arrange: layers` (the default) keeps the layered placement described above.
`arrange: flow` applies the reading convention instead: **inputs on the left (or
at the top), the main components to their right, and whatever they connect to
underneath.** The inputs (external systems and people that only send) take the
first column; the main line follows the flow out of each input, left to right
with `direction: LR` and top to bottom with `direction: TB`; a component that
only serves one main-line element hangs on the next row under it, and a chain
such as a handler followed by its external services stacks in order. In a
deployment diagram the same rule orders the root nodes and, inside each node,
its blocks: the node that holds the inputs goes left, the node with the most
elements beside it, and a node or external reached through one block goes under
that block's column. The placement is deterministic; the tests score it against
the layered placement on the same diagram and reject a result that is worse than
a small margin.

```yaml
type: c4-container
layout: auto
direction: LR
arrange: flow
elements:
  - {id: shops, kind: system, external: true, label: Shops, size: small}
  - {id: source, kind: container, label: Shop source, technology: Kafka, size: small}
  - {id: events, kind: queue, label: Scan events, technology: Kafka, size: small}
  - {id: service, kind: container, label: Event Normaliser, technology: Kotlin, size: wide}
relations:
  - {from: shops, to: source, label: Sends scan events to, technology: Kafka}
  - {from: source, to: events, label: Publishes scan events to, technology: Kafka}
  - {from: events, to: service, label: Consumes scan events from, technology: Kafka}
```

The parcel-tracking fixtures in `tests/fixtures/diagrams/phase13/` show both
arrangements with the same content: `application-grid.yaml` and
`infrastructure-grid.yaml` place every element by hand, and
`application-flow.yaml` and `infrastructure-flow.yaml` ask for `arrange: flow`
with no `at`. `span` needs a grid, so the flow copies keep `size` and leave
`span` to the grid copies.

## Import from Mermaid or D2

```bash
# Write diagram YAML (layout: auto, no at) ready to paste in a draft
diagramforge import architecture.mmd -o diagrams/payments.yaml
diagramforge import architecture.d2 -o diagrams/architecture.yaml
```

Mermaid C4 (`C4Context`, `C4Container`, `C4Component`) maps `Person`, `System`,
`Container`, `Component` and their `Db`, `Queue` and `_Ext` variants to the
element kinds, boundaries to
`System_Boundary`/`Container_Boundary`/`Enterprise_Boundary`/`Boundary`, and
`Rel*`/`BiRel` to relations (`BiRel` becomes one two-way relation). `C4Deployment` maps
`Deployment_Node(id, "label", "technology") { ... }` blocks, nested as written,
to deployment `nodes`. Mermaid `sequenceDiagram` maps `participant`/`actor`,
`->>` to `sync`, `-)` to `async`, `-->>` to `reply`, and
`loop`/`alt`/`opt`/`par`/`critical` ... `end` to fragments. Mermaid flowcharts
(`flowchart TD|LR`, `graph TD|LR`) map node shapes to kinds (`[(...)]` is a
database, `((...))` a person, everything else a container), edges to relations,
and `subgraph id [Label]` to a boundary. D2 supports `id: Label`,
`id.shape: person|cylinder|queue|rectangle`, `a -> b: label`, `a <- b`,
`a <-> b`, `a -- b`, containers such as `platform: Label { api; db }` with
`platform.api` references, and `direction: right|down`.

The type comes from the Mermaid C4 header or the sequence header; flowcharts and
D2 default to `c4-container` and `--type` overrides it. An edge without a label
becomes the relation label `uses`, because a relation always needs one.
Styling-only statements (`UpdateElementStyle`, `UpdateRelStyle`,
`UpdateLayoutConfig`, D2 `tooltip`) are ignored with a note on stderr. Any other
statement stops the import with `line N: <what is not supported>` and exit code
1, so nothing is silently dropped.

A Mermaid flowchart can also become a swimlane: each `subgraph id [Label]` is a
lane, `((...))` nodes are start or end circles (no incoming flow makes a start,
no outgoing makes an end, both makes an event), `{...}` is a decision and every
other node is a task. Every step must be declared inside a subgraph.

```bash
diagramforge import order.mmd --type swimlane -o diagrams/order.yaml
```

## Import from draw.io, PlantUML or an image

```bash
diagramforge import retouched.drawio -o diagrams/harbour.yaml
diagramforge import context.puml -o diagrams/context.yaml
diagramforge import figure.svg -o diagrams/figure.yaml
```

- **draw.io** (`.drawio`, plain or compressed pages; the first page is read). A
  file written by `diagramforge render --to drawio` keeps each element's,
  frame's and relation's fields as `docforge_*` cell data (the format ids keep that name, so
  older files still read) (draw.io shows them
  under *Edit Data*), so it comes back with the same elements, frames,
  relations and `at` cells after any amount of moving and recolouring in
  draw.io. Any other draw.io file is read from what it draws: containers
  become deployment nodes (or C4 boundaries with `--type`), a
  `[Kind: technology]` line names the kind, a cylinder is a database, an actor
  a person, a dashed shape external, an Azure or AWS shape from draw.io's
  sidebars becomes `icon:`, and shape centres snap to `at:` cells. Unknown
  shapes become containers with a note.
- **PlantUML** (`.puml`, `.plantuml`). C4-PlantUML macros are read like their
  Mermaid C4 twins; `!include`, `LAYOUT_*`, `SHOW_LEGEND()`, tags and other
  styling calls are skipped with a note, and aliases such as `orderApi` become
  ids such as `order-api`. A sequence diagram maps `participant`, `actor` and
  `database` (`participant "Name" as alias`, or `Name as alias`), `->` to
  `sync`, `->>` to `async`, `-->` to `reply`, `B <- A` to A's message to B, and
  `alt`/`opt`/`loop`/`par`/`group` ... `end` to fragments; `else`, notes and
  activation are left out with a note. Other PlantUML diagrams are refused.
- **Images.** Every SVG `diagramforge render` writes carries its YAML in a
  `<metadata>` element, and every PNG in an `iTXt` chunk, so importing them
  gives the YAML back byte for byte. `--no-source` leaves it out, for figures
  that must not carry their source. An SVG or PNG exported by draw.io with its
  diagram included is read through the draw.io import. Any other SVG, or a
  vector PDF, is read **approximately**: boxes, ellipses and cylinders with
  text become elements, boxes holding them frames, lines between two of them
  relations (a pill or text on the line is the label, an arrowhead sets the
  direction), and named icons `icon:`. The result is `layout: grid` and lists
  every shape it could not map as `import_unmapped`; review it.
- A **raster image** without a source is not converted by default. Use it as
  it is (`![...](figure.png)`), redraw it as YAML by hand or with an assistant,
  or read it as a **draft** with `--recognise`. Then check the result against
  the original side by side:

```bash
uv sync --extra vision            # OpenCV; also: apt install tesseract-ocr
diagramforge import whiteboard.png --recognise -o diagrams/figure.yaml
diagramforge compare diagrams/figure.yaml whiteboard.png -o compare.png
```

  Recognition reads boxes, cylinders, people, lines with their arrowheads and
  labels (in a pill or written on the line), dashed frames and the C4 key under
  the figure (which it leaves out). It is meant for clean figures drawn with
  boxes, such as C4 diagrams, not photos of whiteboards. Over the test
  fixtures (`tests/recognition_corpus.py`), box figures exported at 1600 px
  give 100 % of the elements, 98 % of the labels and 91 % of the relations;
  the same figures as small JPEGs drop to about 80 %, 60 % and 40 %. Figures
  drawn with icons and no boxes (most deployment diagrams) find about a third
  of their elements and few relations: redraw those by hand. Each
  element and relation gets a `# confidence:` comment. Text read below 80 % is
  reported as `import_low_confidence`, a line with no clear arrowhead as
  `import_no_arrowhead`, and an icon that cannot be named becomes `icon: none`
  with `import_icon_unknown`. The notes name the Tesseract and OpenCV versions:
  the same image and versions give the same YAML. `tests/recognition_corpus.py`
  measures the accuracy over the test fixtures.
