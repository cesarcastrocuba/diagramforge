# Architecture

How DiagramForge turns a YAML diagram into a drawing. One idea holds it together: a diagram is
laid out **once**, into a `Scene`, and every output format draws that same scene. A box is in the
same place in the SVG, the PDF, the draw.io file and the PowerPoint slide.

## The pipeline

```diagram
type: c4-component
title: DiagramForge from YAML to every format
alt: A caller gives YAML to the model, the layout builds a scene, the writers draw it in each format; the host gives the look.
elements:
  - id: caller
    kind: person
    label: Caller
    description: A forge, a book build or the diagramforge command
    at: [0, 0]
  - id: model
    kind: component
    label: Model
    technology: model.py, Pydantic
    description: Parses and validates the YAML
    at: [0, 1]
  - id: layout
    kind: component
    label: Layout
    technology: layout.py, autolayout.py, routing.py
    description: Places, routes and builds one Scene in points
    at: [0, 2]
  - id: writers
    kind: component
    label: Writers
    technology: svg, drawio, mermaid, pptx, docx, preview
    description: Draw the scene in each format
    at: [0, 3]
  - id: host
    kind: component
    label: Host
    technology: host.py
    description: The caller's tokens and PDF properties
    at: [1, 2]
relations:
  - {from: caller, to: model, label: Gives the YAML to}
  - {from: model, to: layout, label: Passes the diagram to}
  - {from: layout, to: writers, label: Hands the scene to}
  - {from: layout, to: host, label: Reads colours and fonts from}
```

1. **Model** (`model.py`): `parse_diagram` reads one YAML body into a Pydantic model of its type,
   so an unknown field fails with a "did you mean" hint. `find_diagram_blocks` finds the fenced
   `diagram` blocks of a Markdown file.
2. **Checks** (`validate.py`, `guidance.py`, `crossblock.py`): the rules a valid diagram can still
   break (overlaps, lines through boxes, vague labels, icon terms), each with its rule name and
   severity.
3. **Layout** (`layout.py` and the type modules): `build_scene` places the elements on the grid
   (`at`), or first computes the grid (`autolayout.py`, `placement.py`), routes the lines
   (`routing.py`), sizes the text (`economy.py`, `room.py`) and draws the key (`legend.py`). The
   result is a `Scene`: boxes, frames, lines, labels, pills, icons and the legend, in points.
4. **Writers**: `svg.py`, `drawio.py`, `mermaid_export.py`, `pptx.py`, `docx.py` and `preview.py`
   (PDF and PNG through WeasyPrint) each draw the scene. `exports.write_export` picks one.
5. **Import** goes the other way: `importers.py`, `drawio_import.py`, `plantuml.py`,
   `svg_import.py` and `recognise.py` turn other notations, and pictures, back into YAML.

## Boundaries

- **No forge imports.** DiagramForge never imports DocForge, HandbookForge, DesignForge, CoreForge
  or MediaForge. Everything it needs from its caller goes through `diagramforge.host`
  (`tests/test_host_boundary.py`). This site's builder uses CoreForge and DesignForge, so it lives
  outside the package, in `docsite/`.
- **Types stay together by pack.** `packs.py` is the one list of packs and types; the YAML names
  only its `type`.
- **Drawings to scale skip the pipeline.** `scaled/` draws a caller's own positions and values, so
  there is no YAML, layout or `Scene`. It imports nothing but the standard library, and the package
  loads its public names when they are first used, so it starts at once (`DG-DEC-011`).
- **Deterministic.** The same YAML gives the same bytes: golden SVG files in `tests/fixtures`
  hold every kind of diagram, and a change to one is a change to every published diagram of that
  kind.
- **Vendor icons are never committed.** Each icon pack is downloaded after accepting its terms;
  `icons/packs/*/SOURCE.md` says where from.

The decisions behind this shape are in the [Decisions](project/decisions.qmd) register, starting with
`DG-DEC-001` (diagrams as their own product) and `DG-DEC-004` (packs).
