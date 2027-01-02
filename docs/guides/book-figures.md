# Book figures

The handbooks draw their figures with Graphviz and, since 0.13.0, with any DiagramForge type, in
one house style that DiagramForge keeps, so every figure of every book looks the same and a change
of style is one edit (`DG-DEC-002`, `DG-DEC-014`).

## Sources and outputs

A book keeps structure-only Graphviz sources in `assets/diagrams/src/*.dot`: nodes, labels, edges,
shapes, clusters and layout hints, with `class="focal"` on at most one node. No colours or fonts:
those live in DiagramForge. `diagramforge graphviz` renders each source to
`assets/diagrams/rendered/<name>.png` and records the hashes and the style in
`assets/diagrams/render-manifest.json`.

A figure whose shape a DiagramForge type draws better (a timeline, a swimlane, a pyramid, a
funnel, bars against a threshold, a sequence) is a DiagramForge source instead:
`assets/diagrams/src/<name>.yaml`, written as for any document ([Diagram types](../types.md)), with
no colours. It is rendered to the same PNG path, at the same resolution and width rules, without a
background, and recorded in the same manifest. Two sources may not share a name. Drawing a YAML
figure needs WeasyPrint (`pip install 'diagramforge[pdf]'`) and Poppler's `pdftocairo`; `--check`
needs neither. The book's caption stays in the manuscript, so the YAML `title` is not drawn.

```bash
# render every figure (needs Graphviz)
diagramforge graphviz
# render some
diagramforge graphviz NAME...
# verify the manifest; needs no Graphviz
diagramforge graphviz --check
# switch style; renders every figure
diagramforge graphviz --style transparent
# colour copies for the reading site, in assets/diagrams/rendered-web
diagramforge graphviz --web
# a book elsewhere (default: .)
diagramforge graphviz --root path/to/book
```

`--check` lets CI prove the committed figures match their sources without installing Graphviz or
fonts. Books run it through HandbookForge: `handbookforge diagrams`, and `--check` inside
`handbookforge check`.

## Styles

| Style | What it looks like |
| --- | --- |
| `book` | The look of the books from 0.13.0, shared by the Graphviz and the YAML figures (`diagramforge.bookfigure.LOOK`): no background, near-white nodes, slate lines and text, one blue accent for the focal node and four light tints for the types that colour their parts. A change of the look renders every YAML figure again. |
| `transparent` | The default for a new book. No background: the PNG has an alpha channel, so a figure sits on the page colour of any edition and on both web themes. Everything that carries text is opaque and light, and lines are a middle grey with at least 3:1 contrast on white and on the dark theme. |
| `web` | The colour copy of a `book` figure for the reading site, rendered with `--web` to `assets/diagrams/rendered-web/` and its own `render-manifest-web.json`: light blue nodes with dark blue titles, a teal focal node, orange decisions, violet groups; YAML figures keep the book geometry and take DiagramForge's default colours. The print figures stay in `rendered/`; HandbookForge shows the colour copy only on the reading site. |
| `classic` | The white-background style the architecture trilogy shipped with, identical to the books' former `scripts/render_diagrams.py`, so their manifests stay valid without a new render. |

A book keeps the style its manifest records; `--style` switches it and renders every figure again.

In a node marked `class="titled"` the first line is a bold title and the rest a lighter detail.
When the title itself takes two lines, end it with an empty line:
`label="Supporting assets in scope,\nyear one: 412\n\ntraced in the enterprise repository"`.

## As SVG

`diagramforge.graphviz.svg(source, style)` returns a figure as SVG in the house style, and
`Book.svg(name)` a book's figure, `.dot` or `.yaml`. MediaForge
uses it to reveal a figure step by step ([Step-by-step reveal](reveal.md)).
