# Decisions

Owner decisions for DiagramForge, numbered `DG-DEC-NNN`.

| ID | Status | Decision | Rationale |
| --- | --- | --- | --- |
| DG-DEC-001 | Approved | Owner decision 2026-12-11 (in phases: a boundary first, then a repository): diagrams are their own product. Phase D1 gave DocForge's diagram package one door into DocForge (`host.py`, DocForge PR 52). Phase D2 moves the package here with its Git history: an SVG core (YAML model, layout, routing, SVG, draw.io, Mermaid and PlantUML exports) with the Word and PowerPoint native shapes, PDF/PNG and picture recognition as optional extras. DiagramForge imports no forge: a caller such as DocForge installs its tokens and PDF properties through `diagramforge.host` (`set_host`, `use_host`); standalone, the packaged tokens are the look DocForge documents had when the package moved. DocForge then depends on a released DiagramForge and deletes its copy. Phase D3 unifies the books' Graphviz renderer and serves MediaForge. | Diagrams serve documents, books, sites and videos, not only DocForge; one product keeps one layout engine and one YAML language for all of them. |

## Recording a decision

1. Add the proposal in a pull request with context, alternatives and consequences.
2. Keep the status **Proposed** until the Owner confirms it.
3. Do not rewrite an approved decision; supersede it with a new row that references the old ID.
