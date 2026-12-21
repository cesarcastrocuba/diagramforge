# Book figures (Graphviz)

The handbooks draw their figures with Graphviz, in one house style that DiagramForge keeps, so
every figure of every book looks the same and a change of style is one edit (`DG-DEC-002`).

## Sources and outputs

A book keeps structure-only Graphviz sources in `assets/diagrams/src/*.dot`: nodes, labels, edges,
shapes, clusters and layout hints, with `class="focal"` on at most one node. No colours or fonts:
those live in DiagramForge. `diagramforge graphviz` renders each source to
`assets/diagrams/rendered/<name>.png` and records the hashes and the style in
`assets/diagrams/render-manifest.json`.

```text
diagramforge graphviz                         # render every figure (needs Graphviz)
diagramforge graphviz NAME...                 # render some
diagramforge graphviz --check                 # verify the manifest; needs no Graphviz
diagramforge graphviz --style transparent     # switch style; renders every figure
diagramforge graphviz --root path/to/book     # a book elsewhere (default: .)
```

`--check` lets CI prove the committed figures match their sources without installing Graphviz or
fonts. Books run it through HandbookForge: `handbookforge diagrams`, and `--check` inside
`handbookforge check`.

## Styles

| Style | What it looks like |
| --- | --- |
| `transparent` | The default for a new book. No background: the PNG has an alpha channel, so a figure sits on the page colour of any edition and on both web themes. Everything that carries text is opaque and light, and lines are a middle grey with at least 3:1 contrast on white and on the dark theme. |
| `classic` | The white-background style the architecture trilogy shipped with, identical to the books' former `scripts/render_diagrams.py`, so their manifests stay valid without a new render. |

A book keeps the style its manifest records; `--style` switches it and renders every figure again.

## As SVG

`diagramforge.graphviz.svg(source, style)` returns a figure as SVG in the house style. MediaForge
uses it to reveal a figure step by step ([Step-by-step reveal](reveal.md)).
