# Import a diagram

Turn a diagram written elsewhere (Mermaid, D2, draw.io, PlantUML or a picture) into DiagramForge
YAML, then check the redraw beside the original.

## From Mermaid or D2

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

## From draw.io, PlantUML or an image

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
