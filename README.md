# DiagramForge

Architecture diagrams written as YAML, laid out once and drawn the same way everywhere: SVG for
HTML and PDF, PNG, draw.io, Mermaid and PlantUML, and native shapes with glued connectors in
PowerPoint and Word. DocForge, the Handbook library and MediaForge use it (`DG-DEC-001`).

## Diagram types

Every diagram type belongs to one pack (`DG-DEC-004`, `DG-DEC-012`); most are named like DocForge's
document packs:

| Pack | Types |
| --- | --- |
| `generic` | sequence, swimlane, dataflow (with trust boundaries), units, mind map, bars, durations, responsibility, fishbone, decision tree, pipeline |
| `architecture` | C4 context, container and component, layered view, capability map, value stream, context map, class, state machine, module dependencies, use case, event flow |
| `infrastructure` | deployment (with cloud styles), network map, account hierarchy |
| `data` | entity relationship, lineage, star schema |
| `security` | attack tree, coverage matrix, incident timeline, IAM access map |
| `infographic` | steps, cycle, compare, pyramid, timeline, stats, funnel, bands, before and after, quadrant, radar, rings |

`diagramforge types` lists them; [All diagram types](docs/packs/types.md) links one
page per pack and one per type, each type with when to use it and a complete example.

## Using it

```python
from pathlib import Path

from diagramforge.exports import write_export
from diagramforge.layout import build_scene
from diagramforge.model import parse_diagram

diagram = parse_diagram(Path("payments.yaml").read_text(encoding="utf-8"))
scene = build_scene(diagram)
write_export(scene, diagram, Path("payments.svg"), "svg")   # or pdf, png, drawio, mermaid
```

Or from the command line, with nothing but the YAML (the built-in look, or the host's when a forge
such as DocForge is installed):

```text
diagramforge render payments.yaml --to svg|png|pdf|drawio|mermaid   # -o OUT, --width, --no-source
diagramforge check payments.yaml notes.md ...                       # --json; exit 1 on an error
diagramforge report payments.yaml                                   # quality metrics; --json, --baseline SAVED
diagramforge layout payments.yaml                                   # every computed at; --suggest [--write]
diagramforge import picture.svg|flow.mmd|flow.d2|page.drawio        # back to YAML; --recognise for a bare picture
diagramforge compare payments.yaml original.png                     # the redraw beside the original
diagramforge types                                                  # the types, pack by pack; --pack NAME, --json
diagramforge icons status | diagramforge icons sync aws --accept-terms
diagramforge icons list azure --search kubernetes | diagramforge icons show azure/aks
diagramforge graphviz --check                                       # book figures, below
```

A Markdown file stands for its fenced `diagram` blocks, read one by one.
`python -m diagramforge` is the same command. The icon cache is `$DIAGRAMFORGE_ICON_DIR`, else
`$XDG_CACHE_HOME/diagramforge/icons` or `~/.cache/diagramforge/icons`; a cache synced earlier under
the DocForge name still counts.

Install it from Git at a released commit, with the extras you need:

```text
diagramforge[docx,pptx,pdf] @ git+https://github.com/cesarcastrocuba/diagramforge@<40-hex commit> # vX.Y.Z
```

| Extra | Adds |
| --- | --- |
| (none) | YAML model, validation, layout, routing, SVG, draw.io, Mermaid and PlantUML |
| `docx`, `pptx` | Native Word and PowerPoint shapes |
| `pdf` | PDF and PNG exports and previews (WeasyPrint, pypdf; needs Pango and Cairo) |
| `vision` | Redrawing a diagram from a picture (OpenCV) |

## Book figures (Graphviz)

The handbooks keep structure-only Graphviz sources in `assets/diagrams/src/*.dot` (nodes, labels,
edges, clusters, `class="focal"` on one node; no colours or fonts). `diagramforge.graphviz`
renders them in one house style to `assets/diagrams/rendered/*.png` and records hashes in
`assets/diagrams/render-manifest.json`:

```text
diagramforge graphviz            # render every figure (needs Graphviz)
diagramforge graphviz NAME...    # render some
diagramforge graphviz --check    # verify the manifest; needs no Graphviz
diagramforge graphviz --style transparent   # switch style; renders every figure
```

`transparent` (default for a new book) has no background, so the figure takes the page colour of
every edition and web theme; `classic` is the white style the architecture trilogy shipped
(`DG-DEC-002`). Books run it through HandbookForge: `handbookforge diagrams`.

### Revealing a figure step by step

A video shows a figure a part at a time, as the narration names each part. `diagramforge.reveal`
reads the parts of the SVG (a Graphviz figure, or a DiagramForge diagram drawn with stable ids)
and writes each part's step as `data-df-step`; the caller decides when each step shows:

```text
diagramforge reveal assets/diagrams/src/ch03-add-loop.dot                  # list the parts
diagramforge reveal assets/diagrams/src/ch03-add-loop.dot --plan "d | s | i | v adr" -o staged.svg
diagramforge reveal payments.yaml --plan "shopper | api | db merchant" -o staged.svg
```

A DiagramForge diagram (YAML or a Markdown block) is drawn with stable ids first: each element,
relation (`from->to`) and boundary is its own group, and its labels come with it. An edge comes with the later of its two ends, a cluster with the first node inside it, and a node
the plan does not name is there from the start. MediaForge uses it for its chapter videos.

## Drawings to scale

`diagramforge.scaled` draws what a program has calculated, where it is: a beam as in a textbook
(supports, loads, dimensions and its diagrams on one scale) as SVG or as text for a terminal, and
elements in plan. It is a Python API on the standard library alone; the caller writes every number
and chooses the colours ([guide](docs/guides/scaled-drawings.md), `DG-DEC-011`).

## The host

DiagramForge imports no forge. The look (colours, fonts, per-type styles) and the PDF properties
come from its caller through `diagramforge.host`:

```python
from diagramforge import host

host.set_host(host.Host(current_tokens=..., load_tokens=..., builtin_data=...,
                        platform_data=..., finalize_pdf=...))
```

A forge can also declare its host once in its packaging, and DiagramForge finds it on first use,
before any diagram module reads a token:

```toml
[project.entry-points."diagramforge.host"]
docforge = "docforge.design.diagram_host:host"   # a function that returns a Host
```

Without a host it uses its packaged tokens, the look DocForge documents had when the package moved
here. `with host.use_host(...)` scopes a host to one block, such as one document's brand.

## Documentation

Documentation site: <https://cesarcastrocuba.github.io/diagramforge/>, with every example drawn
above its YAML. Its pages are under [`docs/`](docs/get-started/quickstart.md): Get started (install,
quickstart, how a diagram is written and laid out), one page per pack and per type, guides
([Diagrams in documents](docs/guides/in-documents.md), Word and PowerPoint, import, icons, quality,
book figures, step-by-step reveal, drawings to scale), reference and the Project pages. Design specs of each phase,
written while the engine lived in DocForge, stay off the site in [`docs/specs/`](docs/specs/README.md).

The site follows the common template of the forge sites (CoreForge `coreforge.quartosite`,
DesignForge `designforge.quartosite`): `python -m docsite build` writes the Quarto project in
`_docsite/` (type pages, samples, commands and Project pages generated from the package and its
data) and the `pages` workflow renders and deploys it (`DG-DEC-008`).

## Working here

Read [`AGENTS.md`](AGENTS.md) and [`CONTRIBUTING.md`](CONTRIBUTING.md). Status lives in
[`STATUS.md`](STATUS.md) and decisions in [`docs/decisions.md`](docs/decisions.md).

## License

MIT. Vendor icon packs are not committed; see [`NOTICE.md`](NOTICE.md).
