# Status

| Item | State |
| --- | --- |
| Repository | Public, created by the Owner on 2026-12-11 (`DG-DEC-001`) |
| Package | `diagramforge`, moved from DocForge `main` 704bf3e with its history (21 commits); standalone tokens and PDF properties through `diagramforge.host` |
| Tests | The 28 diagram test files with no other DocForge import (over 600 tests). The diagram tests that go through DocForge's CLI, API, renderers or validators stay in DocForge |
| Release | Not released yet |
| Callers | None yet. DocForge still has its own copy until it adopts a release |

## Next actions

1. The Owner runs `sdlc/repo-settings.sh diagramforge` from CoreForge after this first pull
   request merges, then releases `0.1.0` (Owner approval).
2. DocForge depends on DiagramForge `0.1.0`, installs its tokens and PDF properties with
   `diagramforge.host.set_host`, imports `diagramforge` instead of `docforge.diagrams` and deletes
   its copy; its CLI keeps the `docforge diagram` and `docforge icons` commands.
3. Documentation site with CoreForge's docs-site generator and the DesignForge site theme.
4. Phase D3: the books' Graphviz renderer and MediaForge.
