# Status

| Item | State |
| --- | --- |
| Repository | Public, created by the Owner on 2026-12-11 (`DG-DEC-001`) |
| Package | `diagramforge`, moved from DocForge `main` 704bf3e with its history (21 commits); standalone tokens and PDF properties through `diagramforge.host` |
| Tests | The 28 diagram test files with no other DocForge import (over 600 tests). The diagram tests that go through DocForge's CLI, API, renderers or validators stay in DocForge |
| Release | `0.3.0` (the `diagramforge` command, `DG-DEC-003`), after `0.2.0` (`1cbc147`, Graphviz renderer for the books, `DG-DEC-002`) and `0.1.0` (`0b2ab9b`, 2026-12-11) |
| Callers | DocForge (`0.1.0`, through its `diagramforge.host` entry point; its copy is deleted) |
| Documentation site | `pages` workflow: `diagramforge.sitepages` draws the examples, CoreForge `0.8.0` builds the site with the DesignForge `0.4.0` site theme; deploys from `main` to <https://cesarcastrocuba.github.io/diagramforge/> |

## Next actions

1. Phase D3 (`DG-DEC-002`): `diagramforge.graphviz` ships in the next release; HandbookForge
   adds `handbookforge diagrams`, the books drop their `scripts/render_diagrams.py`. MediaForge later.
2. A DiagramForge command line, so the guides no longer point at DocForge's commands.
