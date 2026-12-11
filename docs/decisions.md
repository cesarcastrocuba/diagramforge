# Decisions

Owner decisions for DiagramForge, numbered `DG-DEC-NNN`.

| ID | Status | Decision | Rationale |
| --- | --- | --- | --- |
| DG-DEC-001 | Approved | Owner decision 2026-12-11 (in phases: a boundary first, then a repository): diagrams are their own product. Phase D1 gave DocForge's diagram package one door into DocForge (`host.py`, DocForge PR 52). Phase D2 moves the package here with its Git history: an SVG core (YAML model, layout, routing, SVG, draw.io, Mermaid and PlantUML exports) with the Word and PowerPoint native shapes, PDF/PNG and picture recognition as optional extras. DiagramForge imports no forge: a caller such as DocForge installs its tokens and PDF properties through `diagramforge.host` (`set_host`, `use_host`); standalone, the packaged tokens are the look DocForge documents had when the package moved. DocForge then depends on a released DiagramForge and deletes its copy. Phase D3 unifies the books' Graphviz renderer and serves MediaForge. | Diagrams serve documents, books, sites and videos, not only DocForge; one product keeps one layout engine and one YAML language for all of them. |
| DG-DEC-002 | Approved | Owner request 2026-12-11 (diagrams with a transparent background in the Security Architecture Handbook before it is published; phase D3 of `DG-DEC-001`): the books' Graphviz figures are rendered by one module, `diagramforge.graphviz`, which replaces the three copies of `scripts/render_diagrams.py` (Solutions, Software and Enterprise Architecture). Sources stay structure-only `.dot` files in `assets/diagrams/src/`; the house styles live in the module. `transparent` is the default for a new book (PNG with alpha; text only on light, opaque shapes; lines a middle grey readable on both web themes); `classic` is the white style the trilogy shipped, byte-identical to the old script, so the three books switch without new figures. HandbookForge runs it (`handbookforge diagrams`, and `--check` inside `handbookforge check`). | A fourth copy for the new book was the alternative; the copies had already drifted (357 against 229 lines). Text never lies on the transparent background, so the figures read on any page colour, on the cream print canvas and through the web theme's dark-mode filter (checked by rendering both themes with DesignForge's `handbook.css`). |

## Recording a decision

1. Add the proposal in a pull request with context, alternatives and consequences.
2. Keep the status **Proposed** until the Owner confirms it.
3. Do not rewrite an approved decision; supersede it with a new row that references the old ID.
