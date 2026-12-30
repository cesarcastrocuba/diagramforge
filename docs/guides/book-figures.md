# Book figures (Graphviz)

The handbooks draw their figures with Graphviz, in one house style that DiagramForge keeps, so
every figure of every book looks the same and a change of style is one edit (`DG-DEC-002`).

> [!NOTE]
> This is how the books draw every figure today, so the command and its style stay supported.
> Moving the books' figures to DiagramForge's own diagram types is planned, not decided; until a
> book moves, its Graphviz sources and this command are what draw it.

## Sources and outputs

A book keeps structure-only Graphviz sources in `assets/diagrams/src/*.dot`: nodes, labels, edges,
shapes, clusters and layout hints, with `class="focal"` on at most one node. No colours or fonts:
those live in DiagramForge. `diagramforge graphviz` renders each source to
`assets/diagrams/rendered/<name>.png` and records the hashes and the style in
`assets/diagrams/render-manifest.json`.

```bash
# render every figure (needs Graphviz)
diagramforge graphviz
# render some
diagramforge graphviz NAME...
# verify the manifest; needs no Graphviz
diagramforge graphviz --check
# switch style; renders every figure
diagramforge graphviz --style transparent
# a book elsewhere (default: .)
diagramforge graphviz --root path/to/book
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
