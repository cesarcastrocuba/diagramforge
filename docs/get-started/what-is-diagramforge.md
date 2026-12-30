# What is DiagramForge

DiagramForge draws architecture diagrams that are written as YAML. A diagram names its `type`
(a C4 container view, a sequence, an attack tree, a timeline), its elements and the relations
between them; DiagramForge checks it, lays it out once and draws that same layout in every format.

## What it does

- **One layout, every format.** The same scene is drawn as SVG for HTML and PDF, as PNG, as
  draw.io, Mermaid and PlantUML, and as native shapes with glued connectors in PowerPoint and Word.
- **Checked before it is drawn.** Unknown fields come back with a "did you mean" hint; overlaps,
  lines through boxes, vague labels and missing descriptions are reported with their rule name.
- **45 types in 6 packs.** Every type belongs to one pack: `generic`, `architecture`,
  `infrastructure`, `data`, `security` and `infographic`. Most pack names are DocForge's document
  pack names.
- **The look of its caller.** Colours and fonts come from the program that draws the diagram,
  so a document's brand reaches its diagrams. On its own it uses its packaged look.
- **Book figures and videos.** It also renders the books' Graphviz figures in one house style and
  reveals a figure part by part for MediaForge's videos.

## Who uses it

| Caller | How |
| --- | --- |
| DocForge | A `diagram` block in a draft becomes a figure in Word, PDF and slides ([Diagrams in documents](../guides/in-documents.md)) |
| HandbookForge and the books | `handbookforge diagrams` renders each book's Graphviz figures ([Book figures](../guides/book-figures.md)) |
| MediaForge | `diagramforge.reveal` shows a figure step by step as the narration names its parts ([Step-by-step reveal](../guides/reveal.md)) |
| Anyone | The `diagramforge` command draws and checks a YAML file with no forge installed |

## Tech stack

| Part | What it is |
| --- | --- |
| Language | Python (the stack's version is on [Dependencies and versions](../reference/dependencies.qmd)) |
| Model | YAML read with PyYAML and validated with Pydantic |
| Drawing | Its own grid layout and orthogonal routing, written to SVG and draw.io XML |
| Word and PowerPoint | `python-docx`, `python-pptx` and lxml (extras `docx`, `pptx`) |
| PDF and PNG | WeasyPrint and pypdf, with Pango and Cairo; `pdftoppm` (Poppler) for PNG (extra `pdf`) |
| Pictures | OpenCV for redrawing a diagram from a picture (extra `vision`) |
| Book figures | Graphviz `dot` |
| This site | Quarto, with the look of DesignForge and the template of CoreForge |
