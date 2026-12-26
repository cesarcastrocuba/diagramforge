# Python API

The functions a program calls to draw and check diagrams. They are what the `diagramforge`
command itself uses; everything else in the package may change between releases.

## Draw a diagram

```python
from pathlib import Path

from diagramforge.exports import write_export
from diagramforge.layout import build_scene
from diagramforge.model import parse_diagram

diagram = parse_diagram(Path("payments.yaml").read_text(encoding="utf-8"))
scene = build_scene(diagram)
write_export(scene, diagram, Path("payments.svg"), "svg")   # or png, pdf, drawio, mermaid
```

| Function | What it does |
| --- | --- |
| `diagramforge.model.parse_diagram(source)` | Parse and validate one YAML body; raises `DiagramError` with the field and a "did you mean" hint |
| `diagramforge.layout.build_scene(diagram)` | Lay the diagram out once: a `Scene` in points (1/72 inch) that every format draws |
| `diagramforge.exports.write_export(scene, diagram, path, target, width=..., date=None)` | Write one format: `svg`, `png`, `pdf`, `drawio` or `mermaid` (`exports.FORMATS`); `width` is the PNG width in pixels |
| `diagramforge.svg.scene_to_svg(scene, ids=None)` | The scene as a standalone, byte-stable SVG string; with `ids` (a prefix) one group per element, relation and boundary, for a reveal |
| `diagramforge.drawio.scene_to_drawio(scene, diagram)` | The scene as a draw.io file |
| `diagramforge.model.diagram_to_yaml(diagram, include_layout=True)` | The diagram back as YAML |

## Word and PowerPoint

| Function | What it does |
| --- | --- |
| `diagramforge.pptx.draw_scene_on_slide(slide, scene, region)` | Native shapes and glued connectors on a `python-pptx` slide, scaled into `region` and centred |
| `diagramforge.docx.add_scene_paragraph(doc, paragraph, scene, max_width_pt, max_height_pt=None)` | One inline drawing canvas in a `python-docx` paragraph, scaled down, never up |

See [Word and PowerPoint](../guides/office.md) for what each draws.

## Check and measure

| Function | What it does |
| --- | --- |
| `diagramforge.validate.check_diagram_source(source, region=None)` | Every problem of one YAML body as `DiagramProblem` (`rule`, `message`, `severity`, `ids`); a syntax error is a problem, not an exception |
| `diagramforge.report.measure(source, region=None)` | The quality report of one diagram ([Quality report and checks](../guides/quality.md)) |
| `diagramforge.model.find_diagram_blocks(markdown)` | The fenced `diagram` blocks of a Markdown text, each with `index`, `source` and `line` |

## Import

| Function | What it does |
| --- | --- |
| `diagramforge.importers.import_file(path, diagram_type=None, recognise=False)` | Read a Mermaid, D2, draw.io, PlantUML or image file as an `ImportedDiagram` (`diagram`, `notes` on what was ignored) |

## Packs, reveal and figures

| Name | What it is |
| --- | --- |
| `diagramforge.packs.PACKS` | Every pack and its types in reading order (`name`, `title`, `description`, `types`) |
| `diagramforge.reveal.parts(svg)`, `stage(svg, plan)` | The parts of a drawing, and the drawing staged step by step ([Step-by-step reveal](../guides/reveal.md)) |
| `diagramforge.reveal.diagram_svg(source, prefix="")` | A diagram's YAML drawn with stable ids, ready to stage |
| `diagramforge.graphviz.svg(source, style)` | A book's Graphviz figure as SVG in the house style ([Book figures](../guides/book-figures.md)) |

## Drawings to scale

`diagramforge.scaled` draws what a program has calculated, at its own coordinates, with only the
standard library ([Drawings to scale](../guides/scaled-drawings.md)).

| Name | What it does |
| --- | --- |
| `scaled.beam_svg(beam, look=...)` | A `Beam` with its supports, loads, dimensions and diagrams as a standalone, byte-stable SVG |
| `scaled.beam_rows(beam, width, look=...)`, `plot_rows(plot, width, height, look=...)` | The same beam, and one of its diagrams, as rows of `(text, style)` runs for a terminal |
| `scaled.plan_rows(marks, low, high, width, height)` | Elements in plan, each a `PlanMark`, as rows for a terminal |
| `scaled.leading(plot)` | The curve with the largest value of a diagram, and the index of that value |
| `scaled.Canvas`, `Axis`, `svg_document`, `DotCanvas` | The marks the drawings are made of, for a caller's own symbols |

## The host

`diagramforge.host` gives DiagramForge its caller's look: `set_host`, `use_host` and the
`diagramforge.host` entry point ([Look and the host](../concepts/look-and-host.md)).
