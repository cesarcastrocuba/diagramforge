# Codebase guide

Where things are in the repository, and which file to open for a given change.

## Folders

| Path | What is there |
| --- | --- |
| `src/diagramforge/` | The package: model, checks, layout, writers, importers and the `diagramforge` command |
| `src/diagramforge/icons/` | Icon packs: the index of each vendor pack, the cache and `sync` |
| `src/diagramforge/tokens/` | The packaged look: `builtin.json` (key palette) and `platform.json` |
| `src/diagramforge/schemas/` | JSON Schemas other tools read, such as `diagram-report.schema.json` |
| `tests/` | The test suite; `tests/fixtures/` holds the golden SVG files and the diagram corpus |
| `docs/` | This site's pages, by section; `docs/specs/` holds the design specs of each phase, kept off the site |
| `docsite/` | The site's builder (`python -m docsite`), outside the package because it uses CoreForge and DesignForge |
| `scripts/` | Repository checks, such as `check_wheel.py` (every token file and icon pack is in the wheel) |

## Modules by job

| Job | Modules |
| --- | --- |
| Read the YAML | `model.py` (every type's model, `parse_diagram`, `find_diagram_blocks`) |
| Check it | `validate.py`, `guidance.py` (vendor diagram guidance), `crossblock.py` (several blocks of one document), `contrast.py` |
| Place and route | `layout.py` (`build_scene`, the grid), `autolayout.py`, `placement.py`, `routing.py`, `bundles.py`, `economy.py`, `room.py`, `page.py` |
| One type or family | `sequence.py`, `swimlane.py`, `dataflow.py`, `units.py`, `mindmap.py`, `deployment.py`, `layered.py`, `capability.py`, `value_stream.py`, `context_map.py`, `structure.py` (class and ER), `state_machine.py`, `dependencies.py`, `attack_tree.py`, `coverage_matrix.py`, `incident_timeline.py`, `infographic.py`, `infra.py`, `cloud.py` |
| The look | `theme.py`, `legend.py`, `security_style.py`, `host.py` (tokens from the caller) |
| Write a format | `svg.py`, `drawio.py`, `mermaid_export.py`, `pptx.py`, `docx.py`, `preview.py`, `exports.py`, `embed.py` (the YAML inside an image) |
| Import | `importers.py` (Mermaid, D2), `drawio_import.py`, `plantuml.py`, `svg_import.py`, `recognise.py`, `compare.py` |
| Measure | `report.py` |
| Books and videos | `graphviz.py`, `reveal.py` |
| Draw to scale what a program calculated | `scaled/`: `canvas.py` (SVG marks), `beam.py`, `text.py` (terminal), `plan.py`; only the standard library |
| The command | `cli.py`, `__main__.py`; `packs.py` lists the packs |
| This site | `sitepages.py` (draws the examples) |

## Common changes

- **A new field on a type**: its model in `model.py` (or the type's module), its drawing in the
  type's module, a test, and the type's section in `docs/packs/<pack>.md`.
- **A new type**: an Owner decision first (`AGENTS.md`), then its pack in `packs.py`, its model,
  its module, golden SVG tests, a section on its pack page and a row in `docs/packs/types.md`. The
  site gives it its own page from that section.
- **A new check**: `validate.py` with a rule name, a test, and a row in
  `docs/guides/quality.md`.
- **A change of look**: the tokens or `theme.py`; the golden SVG files change, so say so in the pull
  request and in `CHANGELOG.md`.
