# Changelog

All notable changes to DiagramForge are recorded here. The format follows Keep a Changelog;
versions use semantic versioning.

## [Unreleased]

### Changed

- Book look v11 (`bookfigure.LOOK`): mind maps and sequences follow the plain rule in print
  (grey boxes and lines, no branch colours, participants grey), and both draw their text larger
  (`type_text_scale`: sequence messages x1.6, participant titles x1.3; mind map x1.5), so they read
  at the printed size. Book look v12: a step box is 16 px taller, so its number badge clears the title of a narrow box. **Every book's YAML figures get a new manifest hash**: run
  `handbookforge diagrams` at the book's next edition; only mind map and sequence figures change.

### Added

- Book figures get a colour copy for the reading site: the Graphviz style `web` and `--web`
  (`diagramforge.graphviz`) render every `.dot` and `.yaml` figure of a book to
  `assets/diagrams/rendered-web/` with its own manifest, from the same source as the sober print
  figures. Every colour comes from a palette the caller passes from its design tokens
  (`--palette`, keys of `graphviz.WEB_PALETTE`; defaults: DesignForge's handbook theme): nodes the
  note callout, the focal node and key bars the accent, decisions and critical outcomes the
  warning callout, groups the important callout, good outcomes the tip callout, text and lines the
  text and muted colours, caution outcomes the caution (amber) callout.
  Sequence and mind map text is drawn larger in the web copy. The manifest records the palette.
- A `class="titled"` node whose title takes two lines ends the title at an empty line
  (`"Title,\\nwrapped\\n\\ndetail"`); without one the title is still the first line. Golden SVGs
  are unchanged.

## [0.14.0] - 2027-01-01

### Changed

- Relation labels sit beside their arrow, without a white panel (`DG-DEC-017`, `diagramforge.labelplace`): right of a vertical run, above a horizontal one, off a slanted one, only where they overlap no box, label, arrowhead or line. It tries the label's own run first, then the line's other runs, and a second ring a little further out, and always stays nearer its own line than any other. A label with no free place keeps today's place and panel (22 of 1,165 labels in the case sites). A frame's name with no line or border under it loses its white panel too. The placement is deterministic: the same source always draws the same way. **This changes every published diagram with relation labels** (C4, data flow, deployment, sequence, swimlane, ER, state machine, class, context map, module dependencies); the golden SVGs and the PowerPoint/Word shape summary are regenerated. draw.io files keep draw.io's own label placement.

## [0.13.0] - 2027-01-01

### Added

- Cards in the book look (`DG-DEC-015`): `look: book` draws a card as a full page in the sober look of the book figures (slate header, greys, near-white shapes with a thin grey edge, blue only for the Key Takeaway box) through `diagramforge.card_sheet`. New panel kinds `key`, `decisions`, `pitfalls`, `checklist`, `results` and `links`; panels take `entries` (title, text, items, note, link), `half` and `columns`; a card takes up to ten panels. Pyramids, cycles, timelines and figures keep their layout in the book look with the figures' fills; the cycle is smaller. `classic` cards (the default) draw exactly as before, so no golden SVG changes.
- `sitepages.image(source)` (an example drawn as an `<img>`) and `sitepages.draw_examples(markdown,
  render)`: a site chooses how it shows each drawing with its source (`DG-DEC-013`).
- Book figures from DiagramForge types: a book may keep `assets/diagrams/src/<name>.yaml` beside its Graphviz sources. `diagramforge graphviz` (`handbookforge diagrams`) renders it to the same transparent PNG and manifest, and `--check` verifies it without a renderer (`diagramforge.bookfigure`, `DG-DEC-014`).
- In the book look, text is drawn 25% larger and a figure prints at 60% of its canvas with text 30% larger (the PNG's declared resolution now replaces the one pdftocairo writes, so the printed size really changes), so its text and boxes match the Graphviz figures; steps and cycles have smaller boxes and longer arrows (`infographic.STEP_WIDTH`, `STEP_GAP`, `STEP_ROW_GAP`, `CYCLE_WIDTH`, `CYCLE_SPACING`, defaults unchanged); a text may take one more line before it is cut; a pyramid's side texts have no white panel; steps, cycles, bands, pyramids, funnels, timelines, before-after, compare, quadrant, stats and decision trees are drawn plain, as the Graphviz figures (near-white boxes, thin grey border, rounder corners via `svg.ROUND_RADIUS`, plain text, grey arrows), with colour only for decision outcomes and the one key box (`highlight` on an item, `across_highlight` on a bands diagram: new optional fields, drawn in the accent colour); a title over its detail is bold and dark, a title alone regular (`LOOK["titles"]`); boxes of steps, cycles, bands and decision trees fit their text (`FIT_TEXT`, off by default) and titles print at 9 pt; the Graphviz `book` style sets 9 pt text, smaller node minimums (`node_min`) and margins to match, and `class="titled"` on a node sets its first line as a bold title over a muted detail; a drawing's first box no longer loses its fill (only a canvas rectangle is made transparent); Graphviz arrow labels in the `book` style have no white panel and a wider margin, so the text stays off the line (`edge_label_pad`); a book-look label that sat on a line moves beside it; the pyramid is more compact (`infographic.PYRAMID_*`, defaults unchanged) and in the book look its top is cut flat at 16% of the base, as the chapter cards (`infographic.PYRAMID_APEX`, default 0: a real point); a before-after panel's heading is bold on the panel without a frame of its own, with room below it; in the book look no label has a white panel and white boxes take the node panel colour; each step may take its own height (`infographic.STEP_EQUAL_HEIGHT`, default unchanged).
- The `book` house style: one look for the Graphviz and the YAML figures of the books (near-white nodes, slate lines and text, one blue accent, four light tints). `classic` and `transparent` compose exactly what they did, so no book changes until it switches with `--style book`.

### Changed

- `bars`: a row is as tall as its label and text need, so two labels no longer overlap; rows that fitted before are unchanged (no golden SVG changes).
- `responsibility`: the label column and the role columns widen to their longest name, so a row label or a role is no longer cut; matrices that fitted before are unchanged (no golden SVG changes).
- Documentation site (`DG-DEC-013`): every drawing shows the YAML that draws it, in tabs *Diagram*
  and *YAML*, with *Copy* and full screen, which shows both side by side (DesignForge `figure_block`);
  Samples is a gallery that opens each drawing beside its YAML, with previous and next, and so does a
  click on a drawing in the tables of types (DesignForge `viewer_thumb`). *All packs* and *All
  diagram types* are one page, *Packs and types*, whose table of the 45 types has a drawing per row
  and pack filters (`packs/types.html` redirects to it). Type, pack, Reference and Project pages open
  with a *Description* heading; a type's page has Description, Example and Fields and checks. The
  FAQ folds its questions into cards by group, and the Project pages take the platform's look
  (CoreForge `CF-DEC-019`). The command examples are shell blocks with a *Copy* button.
- Pins CoreForge `v0.27.0` (`1bdb39e`) and DesignForge `v0.23.0` (`6253eeb`) everywhere they are
  used.

## [0.12.1] - 2026-12-30

### Fixed

- `units`: the key stands beside the columns, one entry per line, so the chart is about as low as the rows of squares before 0.12.0. Under the chart it made the drawing too tall for a condensed slide panel (DocForge's deck checks), and a wide key shrank the whole chart. In a slide or panel region the stacks take the height the region leaves; the key text is 9 pt.

## [0.12.0] - 2026-12-30

Nineteen new diagram types and two new packs (`DG-DEC-012`): 45 types in 6 packs. Three types
change their look, so their published figures change when a caller repins: `pyramid`, `units` and
the decision branches of `swimlane`.

### Added

- `infrastructure` pack: `deployment` (moved), `network-map` (a hub with its functions, the spokes and their subnets, outside networks on dedicated, VPN or internet links) and `account-hierarchy` (organisation units, accounts and the policies that apply to them).
- `data` pack: `er-diagram` (moved), `lineage` (where a datum comes from, uncovered steps dashed in red with a key) and `star-schema` (a fact table with its measures and grain, its dimensions above and below).
- `generic`: `bars` (a threshold or a target and the gap to it), `durations` (phases on a calendar with dependencies, milestones and lanes by quarter), `responsibility` (RACI or who runs each layer), `fishbone`, `decision-tree` and `pipeline` (stages with gates, side checks under a stage, for data zones and delivery pipelines).
- `infographic`: `funnel`, `bands`, `before-after` (with an optional step in between), `quadrant` (a 2x2 grid), `radar` and `rings`.
- `architecture`: `use-case` (a UML use case diagram: actors, a system boundary, `include`, `extend` with its condition and generalization) and `event-flow` (producers, topics with their fan-out, queues, consumer groups, retry and a dead-letter channel).
- `security`: `iam-access` (how an identity reaches a resource, the policy that decides, what is denied).
- `swimlane`: `density: compact` for a long process on a book page.
- The guide "Which type to use", by the question a figure answers.

### Changed

- `deployment` moved from the `architecture` pack to `infrastructure`, and `er-diagram` to `data`. Their YAML is unchanged; the old documentation addresses redirect to the new pages.
- `pyramid` is drawn as a real triangle cut in levels; a level's name and text stand outside it with a leader, its number inside, so the top level shows its title too.
- `units` draws one column per step, its series stacked (counts beside each segment, the total on top) instead of rows of squares. The YAML is the same; box ids keep their form.
- `swimlane`: in a left-to-right swimlane, a second decision branch towards other lanes takes a free edge (the right one when its target lies ahead, else the other of top and bottom), never the edge a flow enters by; with no free edge the branches share the top or bottom edge, each at its own level with its label beside the run. No branch label covers the diamond's text any more. Of the 14 swimlanes in the published case sites, 2 change.

## [0.11.0] - 2026-12-26

### Added

- Stable ids for a step-by-step reveal of DiagramForge's own diagrams (phase D3 of `DG-DEC-001`; it was in the reveal guide but never drawn): `scene_to_svg(scene, ids="<prefix>")` draws each element, relation and boundary in its own group (`<prefix>node-<id>`, `<prefix>edge-<from>-<to>` with `-2`, `-3` for parallel relations, `<prefix>group-<id>`) with the `data-df-kind`, `data-df-id`, `data-df-source` and `data-df-target` attributes that `diagramforge.reveal` reads. A person's head and an element's icon join its group; labels drawn above every shape keep their place and name their part with `data-df-for`, and `reveal.stage` gives them their part's step. `reveal.diagram_svg(source)` draws a YAML source that way; `diagramforge reveal` takes a diagram (YAML, or a Markdown block with `--block`) and `--prefix`; `diagramforge render --to svg --ids [--prefix P]` draws the ids without staging. Without `ids` the SVG is byte for byte the same, so no published diagram and no golden SVG changes. Replaces the never-merged PR 3.

### Fixed

- `reveal`: a part's box no longer counts the coordinates of a nested picture (an element's icon draws in its own units), and counts lines and circles, so a boundary appears with the right element.

## [0.10.0] - 2026-12-26

### Added

- Drawings to scale (`DG-DEC-011`): `diagramforge.scaled` draws what a program has calculated at its own coordinates. `beam_svg` draws a beam with textbook supports, distributed and point loads, dimensions and its diagrams on one scale, as byte-stable SVG; `beam_rows` and `plot_rows` draw the same beam and its diagrams (braille dots) for a terminal; `plan_rows` draws elements in plan with their tags. `Canvas`, `Axis` and `DotCanvas` are the marks, for a caller's own symbols. Only the standard library is loaded, and the caller gives every text, number and colour. No published diagram changes.

### Changed

- `import diagramforge` loads each public name when it is first used, so it takes a few milliseconds instead of about a quarter of a second. Every name imports as before.

## [0.9.0] - 2026-12-24

### Added

- Cards in Word (`DG-DEC-010`): `diagramforge.card_word.render_card_openxml(card)` writes a card as native WordprocessingML (shaded tables and paragraphs) for a raw `openxml` block, so a Word edition holds the card as text and tables instead of a PNG. Every one of the nine shapes and the process card has its own layout; rows never split across pages, the header repeats when a card runs onto a second page, concept icons are inline vector shapes (each SVG path converted to a DrawingML custom geometry, recoloured) and the section chips are bordered tags; links are left out.
- `width` on a card lays it out on a wider page than its orientation's (480 to 1200 pt), so a tall card (a book's process card) can print at the full text width; a portrait process card widens its phase rail with it.
- Cards in Word as the PDF draws them (`DG-DEC-010`): `diagramforge.card_word.render_card_drawing(card, max_width_pt, max_height_pt)` turns the card's own SVG into one inline Word drawing group of native shapes and one text box per paragraph, at the PDF's layout, scaled to the given box, with every colour opaque (a see-through tint is mixed with the white page, since Word can paint a transparent fill black). Every word stays text.
- Card parts: `render_card_svg(..., parts=True)` wraps the `header`, the `main` block, each `panel-<kind>`, the `sections` chips and the `footer` in named groups (`id="<id_prefix>-<part>"`, `data-part`), so a video can reveal them one by one; the drawing does not change and the output without `parts` is byte for byte the same.

## [0.8.0] - 2026-12-23

### Added

- Cards (`DG-DEC-009`): the `reference-card` and `process` types and `diagramforge card card.yaml [--scheme dark] [--orientation portrait] [--png]`. A reference card is a header, a table with a concept icon per row, side panels and section chips; a process card is phases with numbered step tiles. One SVG, landscape or portrait, light or dark; the PNG goes through WeasyPrint. Short tables and few phases are balanced against the side panels so the page has no empty corner. Instead of its table, a reference card may show a `compare` (options side by side with labelled fields), `steps` (a numbered rail), `levels` (a pyramid), `cycle` (statements round a ring), `timeline` (moments on a line), `stats` (a band of figures), `checklist` (questions with a box to tick) or `case` (a worked example in its parts); a table's columns share the width by their content and its headers wrap; `render_card_svg(..., id_prefix=)` keeps ids unique when several cards share a page; a portrait card is 640 pt wide.
- The `concepts` icon pack: 81 Bootstrap Icons 1.13.1 (MIT), committed unmodified, with concept aliases for `icon: auto`.

### Fixed

- Site: DesignForge `v0.16.2`, so the feature cards on the home take the full width and a code block without a language reads in the dark scheme.
- Site: the favicon is the rendered DesignForge mark (it was the unrendered template, shown black), and drawn examples sit on a transparent panel (in the dark scheme the drawing is inverted with its hues kept, so text and lines turn light, as in the books).

### Changed

- The site builder uses CoreForge `0.25.0`'s `coreforge.sitebuild` (`CF-DEC-018`) for what every forge site builds the same way (link rewriting, Commands page, redirects, link check, post-render step, 404 page); the pages are the same, except that the command summaries keep acronyms (YAML, Mermaid, Markdown) capitalised. CoreForge pinned to `v0.25.0`.
- The documentation site is on the common template of the forge sites (`DG-DEC-008`): Quarto, six
  sections (Get started, Packs, Guides, Examples, Reference, Project), one page per diagram type,
  Samples (every type drawn), Commands read from the command's parser, Project pages generated from
  data, page tools and the left drawer on phones and tablets. Built by `python -m docsite` (new, at
  the repository root) instead of `site.toml`; every old address redirects to its new page.
- The guides moved from `docs/diagrams/` to `docs/` by section; "Embedding and layout" is split
  into Word and PowerPoint, Layout and routing, and Import a diagram; the quality report and the
  notation checks have their own guide. New pages: What is DiagramForge, Install, Quickstart, FAQ,
  Troubleshooting, Look and the host, Book figures, Step-by-step reveal, Python API, Glossary,
  Onboarding, Architecture and Codebase guide.
- `diagramforge.sitepages` keeps only the drawing of examples (`drawing`, `draw_examples`, new
  `example_sources`); `write_pages` and its command went with `site.toml`.
- CoreForge `v0.24.2` (its registry records that DiagramForge uses Quarto; the code tier takes reviewed pip-audit exceptions) and DesignForge `v0.16.1` for the site.
- Code checks leave out Pillow advisory CVE-2026-137940 (no fixed release; DiagramForge never calls `ImageMath`), reviewed by the Owner; remove it once Pillow ships a fix.

### Fixed

- The documentation site draws the six infographic examples: `diagramforge.sitepages` now also draws a
  `diagram` block shown inside a `markdown` fence, not only a `yaml` block (the page had six code
  blocks and no drawing).
- The cloud examples on the architecture pack page show the AWS, Azure, Google Cloud and Kubernetes
  icons: the Pages build syncs the four icon packs (accepting their terms) before drawing, as
  DocForge's site does. Before, all four fell back to the generic style and looked alike.

### Changed

- DesignForge `v0.14.0` (`84a4e68`: poster component and the viewer's section preview), the version the CoreForge registry sets next (`coreforge repin`).
- CoreForge `v0.23.0` and DesignForge `v0.13.2`, the versions the CoreForge registry sets (`coreforge repin`, CoreForge `CF-DEC-016`).

## [0.7.0] - 2026-12-17

### Added

- `diagramforge report FILE [--json] [--baseline SAVED]`: the quality report per diagram
  (smallest text, crossings, bends, line length, pills, white space, phase 16 steps), with its
  JSON Schema in the wheel (`diagramforge.report.REPORT_SCHEMA`) and `report.load_baseline`.
- `diagramforge layout FILE`: the YAML with every computed `at`; `--suggest` adds only the missing
  `at` entries, keeping comments and key order, and `--write` saves them
  (`placement.suggested_text`, also for every block of a Markdown file).
- `diagramforge icons list [PACK] [--search TEXT]` and `diagramforge icons show ID`, on
  `icons.icon_rows` and `icons.icon_details` (`IconLookupError` with a `code`).
- `check`, `report` and `layout` read a Markdown file's fenced `diagram` blocks one by one;
  `check --json` gives each problem its block's `line`.
- 435 tests, the recognition corpus and the 24 design specs of the diagram phases, moved from
  DocForge (`DG-DEC-007`); DocForge keeps the tests that need a document.

### Changed

- The guides name only `diagramforge` commands. DocForge's page on diagrams moves here as the
  guide "Diagrams in documents" (`in-documents.html`); DocForge's old `diagrams/` addresses
  redirect to it. No drawing changes.
- Version 0.7.0.

## [0.6.0] - 2026-12-17

### Added

- `mindmap` diagram type in the `generic` pack (`DG-DEC-005`): one topic in the middle, main
  branches split to both sides in their own colours, every leaf on its own row, automatic layout,
  no key, native Mermaid `mindmap` export. Adds a type; no existing drawing changes.
- `diagramforge mindmap file.md [--depth N] [--title T] [-o map.yaml]` and
  `diagramforge.mindmap.outline_to_mindmap` write the mind map of a Markdown or Quarto file's
  headings, leaving out code blocks and callout titles, with ids from the headings' anchors.
  `--link-base page.html` links each node to its section and every node carries the first sentence
  of its section as a note.
- A box can carry a `link` and a `note` (`SceneBox.link`, `SceneBox.note`); the SVG wraps it in
  `<a class="diagram-node">` with a `<title>` and `data-note`. Only `#fragment`, relative and
  http(s) links are drawn. Drawings without links or notes are byte-identical.
- `infographic` pack (`DG-DEC-006`) with six types sharing one model, a list of `items` (label,
  text, value, link, note) laid out automatically: `steps`, `cycle`, `compare`, `pyramid`,
  `timeline` and `stats` (key figures). No Mermaid export. Adds types; no existing drawing changes.
- Version 0.6.0.

## [0.5.0] - 2026-12-17

### Added

- `diagramforge.reveal` reveals a figure step by step for a video or a slide (`DG-DEC-001`, phase
  D3, serving MediaForge): `parts(svg)` lists the nodes, edges and clusters of a Graphviz SVG (and
  of a DiagramForge SVG drawn with stable ids), `stage(svg, plan)` writes each part's step as
  `data-df-step` (an edge comes with the later of its ends, a cluster with its first node, an
  unnamed node is there from the start; an unknown name lists the parts) and `inline(svg, prefix)`
  readies the SVG for an HTML page. Timing stays with the caller.
- `diagramforge.graphviz.svg(source, style)` and `Book.svg(name)` draw a book's figure as SVG in
  its house style, from the same composed source as the PNG.
- `diagramforge reveal figure.dot|figure.svg [--plan "a | b c"]` lists a figure's parts or writes
  the staged SVG.

### Changed

- DesignForge `v0.9.3` (`896a8ec`, `DF-DEC-006`): the site moves like the Quarto sites (theme change revealed in a circle from the toggle, page transition, scroll reveals, link underline, button lift, CSS reading progress) and a `site-diagram` figure turns to light lines in dark mode.

## [0.4.0] - 2026-12-16

### Added

- Diagram packs (`DG-DEC-004`): every diagram type belongs to exactly one pack, named like
  DocForge's document packs. `generic`: sequence, swimlane, dataflow, units. `architecture`: the
  C4 views, deployment, layered view, capability map, value stream, context map, class,
  entity-relationship, state machine, module dependencies. `security`: the three new types below.
  `diagramforge.packs` holds the list; `diagramforge types [--pack NAME] [--json]` prints it.
  Type names are unchanged and stay unique, so every published diagram still parses.
- The security pack: `attack-tree` (Schneier attack trees: one goal, OR/AND refinements,
  feasibility of each attack step, mitigations under it), `coverage-matrix` (what detections or
  controls cover, column by column, with `full`/`partial`/`none`/`not-applicable` written in the
  cell and counted in the key) and `incident-timeline` (events, response actions and milestones
  of one incident on a time axis, with optional phase bands). Automatic layout, a key by default,
  and every export: SVG, PNG, PDF, draw.io and native PowerPoint and Word shapes (no Mermaid).

### Changed

- The diagram-type guide is split into one page per pack (`docs/diagrams/pack-*.md`);
  `docs/diagrams/types.md` (`types.html` on the site) is now the overview that links them. The
  anchors of the types moved to the pack pages.
- Pins DesignForge `v0.9.1` (`fcd258c`) and CoreForge `v0.20.0` (`9f5438c`) everywhere they are used: the documentation site gets the shared hero, breadcrumbs, cards, search, dark toggle, phone menu, Copy buttons and 404 page.
- Pins CoreForge v0.19.0 (`c4ab4f0`: security tests, blocking architecture and coverage checks, `PLAT-DEC-007`) where used; the generated blocks are refreshed. Releases attach a CycloneDX SBOM and build-provenance attestations; Architecture and Coverage now block.
- CoreForge v0.18.0 and the documentation checks (`PLAT-DEC-008`): the hygiene "Documentation"
  job (report-only for a week), `doc-currency.toml`, generated versions, links and test blocks in
  `CONTRIBUTING.md` and a Documentation line in the pull request template.
- Pins CoreForge v0.17.0 (`5e2e9eb`); the CONTRIBUTING stack table is regenerated. The code tier runs the "Architecture" and "Coverage" jobs of the platform's testing strategy (`PLAT-DEC-007`), report-only; CONTRIBUTING describes them.
- Pins CoreForge v0.16.0 (`238e733`) and DesignForge v0.8.0 (`f9650df`) where used; the CONTRIBUTING stack table is regenerated.
- Pins CoreForge v0.15.0 (`7151176`), DesignForge v0.7.0 (`f375aff`) and DiagramForge v0.3.0 (`541d133`) where used; the CONTRIBUTING stack table is regenerated.

## [0.3.0] - 2026-12-12

### Added

- The `diagramforge` command (`DG-DEC-003`), also `python -m diagramforge`: `render` (SVG with its
  YAML embedded, PNG, PDF, draw.io, Mermaid), `check` (`--json`, exit 1 on an error), `import`
  (Mermaid, D2, draw.io, an exported SVG or PNG, `--recognise`), `compare`, `icons status`,
  `icons sync` and `graphviz` (the book figures).
- `diagramforge.host.packaged_tokens_path()`: the packaged token files, so DocForge reads the key
  palette here instead of keeping a byte-identical copy (one document token model).

### Changed

- Texts, messages and the icon packs' `SOURCE.md` name DiagramForge and its command instead of
  DocForge's. Format identifiers (`urn:docforge:diagram-source`, the PNG keyword, the `docforge_`
  draw.io prefix) are unchanged, so earlier images still import.
- The icon cache is `$DIAGRAMFORGE_ICON_DIR`, else `diagramforge/icons` under the XDG or home
  cache; `$DOCFORGE_ICON_DIR` and an existing `docforge/icons` cache still count. The generic
  pack's title is "DiagramForge generic icons"; the icon download's User-Agent names DiagramForge.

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
