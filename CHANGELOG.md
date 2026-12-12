# Changelog

All notable changes to DiagramForge are recorded here. The format follows Keep a Changelog;
versions use semantic versioning.

## [Unreleased]

### Changed

- The `pages` workflow calls CoreForge's `reusable-pages.yml` v0.14.0 (build, deploy from main, then `site-check` of the deployed pages).
- Pins CoreForge v0.14.0 (`52c4c12`) and DesignForge v0.6.0 (`47f8503`) where used; the CONTRIBUTING stack table is regenerated.
- Shared stack: CoreForge 0.13.1 (`8b214ad`, registry with DiagramForge 0.2.0) where pinned; the
  generated stack block in `CONTRIBUTING.md` follows.

### Added

- The documentation site links the Forge Platform home from its header (`[[links]]` in
  `site.toml`, Forge Platform `PLAT-DEC-006`); it shows once the site builds with CoreForge 0.13.0.

## [0.2.0] - 2026-12-11

### Added

- `diagramforge.graphviz` (`DG-DEC-002`, phase D3): the books' Graphviz renderer, replacing the
  three copies of `scripts/render_diagrams.py`. Render, selective render, manifest and `--check`
  without Graphviz, as before. Two house styles:
  - `transparent`, the default for a new book: a PNG with an alpha channel; text only on light,
    opaque shapes (nodes, cluster panels, a box behind each edge label); middle-grey lines.
  - `classic`: byte-identical to the old script, so the existing manifests of the Solutions,
    Software and Enterprise Architecture handbooks stay valid.

### Changed

- Shared stack: CoreForge 0.13.0 and DesignForge 0.5.0 (no CoreForge commit of its own,
  DesignForge `DF-DEC-004`) where used; the generated stack block in `CONTRIBUTING.md` follows.
- Shared stack (CoreForge `CF-DEC-008`, `CF-DEC-009`): Python 3.14, CoreForge 0.12.1 and the
  forge releases of CoreForge's registry; `CONTRIBUTING.md` carries the generated stack block
  (`coreforge stack-docs --write`) that the hygiene check verifies; Dependabot leaves forge pins
  to the alignment pull requests.

### Added

- The documentation site, <https://cesarcastrocuba.github.io/diagramforge/>: `site.toml` and the
  `pages` workflow. They build the site with CoreForge `0.8.0`'s docs-site generator and the
  DesignForge `0.4.0` site theme, with the same header and footer as the other forges' sites.
- `diagramforge.sitepages`: copies the guides and draws every complete YAML example above its
  source, as an SVG data URL.

## [0.1.0] - 2026-12-11

### Added

- The diagram package, moved from DocForge with its Git history (`DG-DEC-001`, phase D2): the
  YAML model and its diagram types, layout and routing, SVG, draw.io, Mermaid and PlantUML
  exports, Word and PowerPoint native shapes, PDF and PNG exports, imports (Mermaid, D2, draw.io,
  SVG, pictures) and the icon packs, as the `diagramforge` package.
- `diagramforge.host`: the one door to the caller (`Host`, `set_host`, `use_host`, or an entry
  point in the `diagramforge.host` group found on first use), with standalone
  answers: packaged tokens (`tokens/builtin.json`, `tokens/platform.json`, a snapshot of
  DocForge's default tokens) and PDF properties written with `pypdf`.
- Extras `docx`, `pptx`, `pdf`, `vision` and `all`; the core needs only Pydantic, PyYAML and lxml.
- The 28 diagram test files that need nothing else from DocForge, their fixtures, and
  `tests/test_host_boundary.py`.
- Repository baseline: CoreForge `hygiene` and `code` callers (v0.6.0, blocking), `ci`
  (`make check`, `make full` with a wheel content check), Dependabot, security policy and the
  `release` workflow.
