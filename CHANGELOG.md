# Changelog

All notable changes to DiagramForge are recorded here. The format follows Keep a Changelog;
versions use semantic versioning.

## [Unreleased]

### Added

- Stable ids in the SVG for animation (phase D3, `DG-DEC-001`; needed by MediaForge's
  `MF-DEC-002`): `scene_to_svg(scene, ids="<prefix>")` draws each element, relation and boundary
  inside its own `<g>` with a stable `id` (`<prefix>node-<id>`, `<prefix>edge-<source>-<target>`
  with `-2`, `-3` for parallel relations, `<prefix>group-<id>`), classes `df-node`, `df-edge` and
  `df-group`, and `data-df-*` attributes for the model id, kind and relation ends. Labels drawn
  above every shape keep their stacking order and name their owner with `data-df-for`. A person's
  head and an element's icon join their element's group. `edge_ids`, `node_id` and `frame_id`
  give callers the same ids.

### Unchanged

- Without `ids` the SVG is byte for byte what 0.1.0 drew, so no published diagram and no golden
  SVG changes.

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
