# Status

| Item | State |
| --- | --- |
| Repository | Public, created by the Owner on 2026-12-11 (`DG-DEC-001`) |
| Package | `diagramforge`, moved from DocForge `main` 704bf3e with its history (21 commits); standalone tokens and PDF properties through `diagramforge.host` |
| Tests | Every test of the engine: the 28 files moved with the package and, from `0.7.0`, the 435 tests DocForge still ran that needed only DiagramForge (`DG-DEC-007`). The tests that need a document (DocForge's CLI, API, renderers, validators) stay in DocForge |
| Release | `0.14.0` released 2027-01-01 (relation labels beside their arrow, without a panel, `DG-DEC-017`); `0.13.0` released 2027-01-01 (book figures from DiagramForge types and the `book` house style, `DG-DEC-014`); `0.12.1` released 2026-12-30 (units key beside the chart, for slide panels); `0.12.0` released 2026-12-30: 45 types in 6 packs, the `infrastructure` and `data` packs, new looks for `pyramid`, `units` and swimlane decisions (`DG-DEC-012`); `0.11.0` released 2026-12-26 (stable ids, so DiagramForge's own diagrams can be revealed step by step); `0.10.0` released 2026-12-26 (drawings to scale, `diagramforge.scaled`, `DG-DEC-011`); `0.9.0` released 2026-12-24 (cards in Word as native shapes and text boxes, named parts for videos, a wider page for tall cards, `DG-DEC-010`), after `0.8.0` (reference and process cards, `diagramforge card`, the `concepts` icon pack, `DG-DEC-009`), after `0.7.0` (`diagramforge report`, `layout`, `icons list`/`show`; DocForge's diagram tests, corpus and specs moved here, `DG-DEC-007`), after `0.6.0` (the `mindmap` type and `diagramforge mindmap`, `DG-DEC-005`; the `infographic` pack, `DG-DEC-006`), after `0.5.0` (`diagramforge.reveal`: a figure revealed step by step, for MediaForge's chapter videos), after `0.4.0` (diagram packs generic, architecture, security and the security types attack-tree, coverage-matrix, incident-timeline, `DG-DEC-004`), after `0.3.0` (the `diagramforge` command, `DG-DEC-003`), after `0.2.0` (`1cbc147`, Graphviz renderer for the books, `DG-DEC-002`) and `0.1.0` (`0b2ab9b`, 2026-12-11) |
| Callers | DocForge (documents, through its `diagramforge.host` entry point; `docforge diagram` wraps the `diagramforge` command; pinned at `v0.3.0` from DocForge `0.8.0`), HandbookForge (`handbookforge diagrams` on `diagramforge.graphviz`, `v0.3.0` from HandbookForge `0.34.0`), Forge Platform (its architecture diagram) |
| Documentation site | `pages` workflow: `python -m docsite` writes the Quarto project on the common template of the forge sites (CoreForge `v0.24.0`, DesignForge `v0.16.1`, `DG-DEC-008`), CoreForge's `reusable-pages.yml` renders it, deploys from `main` to <https://cesarcastrocuba.github.io/diagramforge/> and checks it; rebuilt every six hours for the Project pages |

## Next actions

1. Done in `0.2.0` (`DG-DEC-002`): `diagramforge.graphviz` and HandbookForge's
   `handbookforge diagrams`; the books dropped their `scripts/render_diagrams.py`. MediaForge later.
2. Done in `0.3.0` (`DG-DEC-003`): the `diagramforge` command (`render`, `check`, `import`,
   `compare`, `icons status|sync`, `graphviz`). The guides use it for a lone diagram file and keep
   DocForge's commands for what works on a whole document.
3. Done in `0.4.0` (`DG-DEC-004`): diagram packs with DocForge's pack names and the security
   pack (`attack-tree`, `coverage-matrix`, `incident-timeline`). DocForge's `security` document
   pack and the security cases use them.
4. Done in `0.5.0`: `diagramforge.reveal` and `diagramforge.graphviz.svg`, so MediaForge reveals
   the books' Graphviz figures as the narration names their parts.
5. Done in `0.6.0` (`DG-DEC-005`, `DG-DEC-006`): the `mindmap` type, the `infographic` pack and `diagramforge mindmap`, so HandbookForge draws
   each chapter's map from its headings (study products, step 2).
6. Done in `0.7.0` (`DG-DEC-007`): `diagramforge report`, `layout`,
   `icons list`/`show`; DocForge's diagram-only tests, recognition corpus and specs moved here.
   Then DocForge pins it, calls these functions and deletes its copies.
7. `DG-DEC-008`: the site on the common template of the forge sites (phase F3 of the site plan).
8. Done in `0.8.0` (`DG-DEC-009`): the `reference-card` and `process` cards, `diagramforge card` and the
   `concepts` icon pack, so HandbookForge draws a card for each book and each chapter.
9. Done in `0.12.0` (`DG-DEC-012`): 45 types in 6 packs. Next, DocForge lists the `infrastructure` and `data` packs for its architecture family, the Forge
   Platform site and CoreForge's registry name the new packs, and the books move their figures.
