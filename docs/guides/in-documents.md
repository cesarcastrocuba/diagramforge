# Diagrams in documents

DocForge, the platform's document product, draws a document's diagrams with DiagramForge: the
YAML goes inside a `diagram` fenced block in the draft, and the same layout is drawn in every
output: inline SVG in PDF and HTML, native shapes with glued connectors in presentations, and
native Word shapes in DOCX. DocForge installs DiagramForge at a released commit and adds what only
a document knows: where a diagram goes in each output, the `docforge diagram` and `docforge icons`
commands, the checks `validate` adds and the icons a release records. This page describes them;
the diagrams themselves are described in the other guides. (Until DiagramForge `0.7.0` this page
was DocForge's `diagrams/` page, which now redirects here.)

## A diagram in a draft

````markdown
```diagram
type: c4-container
title: Online shop payments platform
elements:
  - id: shopper
    kind: person
    label: Online shopper
    description: Buys goods from the online shop
    at: [0, 1]
  - id: api
    kind: container
    label: Payments API
    technology: Java, Spring Boot
    description: Receives order payments and settles them
    at: [1, 1]
  - id: db
    kind: database
    label: Transactions DB
    technology: Azure SQL
    at: [2, 1]
  - id: merchant
    kind: system
    external: true
    label: Merchant systems
    description: Receives the daily invoices
    at: [1, 3]
boundaries:
  - id: platform
    label: Payments platform
    contains: [api, db]
relations:
  - from: shopper
    to: api
    label: Sends order payments to
    technology: HTTPS
  - from: api
    to: db
    label: Reads and writes
    technology: JDBC
  - from: api
    to: merchant
    label: Sends invoices to
    technology: HTTPS/JSON
```
````

The YAML is the same as in a diagram file; see [Writing a diagram](../concepts/writing.md) for every field.

## Where a diagram goes

### In presentations

A `content` slide may hold one diagram block, alone on the slide; the title and
the speaker `Note:` stay. DocForge draws it with native PowerPoint shapes and
connectors glued to the boxes, scaled into the body region and centred; a
relation that shares its pair with another one keeps its offset scene geometry
and is the one case where a connector is not glued, so the pair stays visible as
two lines. The deck check reports `deck_diagram_count` (more than one block),
`deck_diagram_mixed` (a diagram next to text, a table, a chart or an image) and
`deck_diagram_layout` (any layout but `content`), and warns `deck_diagram_small`
when fitting the diagram would print its smallest text below 8 pt.

### In Word

The DOCX draws the same scene as native Word shapes inside one inline group, so the diagram flows
with the text and its caption, a centred italic paragraph, stays under it. The drawing is scaled
down to the section's text width, never up. How the shapes are drawn, and why Word's arrows are
not glued to the boxes, is in DiagramForge's [Word and PowerPoint](office.md#in-word).

### Page orientation

A diagram wider than the three columns a portrait page prints cleanly gets a page
of its own, turned sideways, instead of being scaled down until its text is
unreadable. The heading that introduces it travels with it, so a heading never
stays alone at the bottom of the page before the diagram; a short sentence (or a
line ending in a colon) between the heading and the diagram goes with them, while
a word or two of section body stays where it is. The first `h1` of a document is
its title and never moves. The paper size comes from the template (A4 or Letter), never from a
constant, and the footer with its page numbers continues.

- PDF: the heading and the figure are set on the template's named
  `diagram-landscape` page, whose size is the template's own paper turned
  sideways, with the same margins and page counters; the flow returns to portrait
  after them.
- Word: a next-page section break before the run of wide figures and another after
  it; the middle section is landscape with the page size swapped, and the section
  after returns to the original portrait settings, columns included.
- Presentations: no change, the slide already fits the diagram.

`auto` (the default) chooses landscape only for a diagram the portrait page would
have to shrink past the three-column measure, and only when the landscape page
prints it larger (DiagramForge decides; DocForge turns the page). A diagram that never raised
`diagram_too_wide` stays on a portrait page. Force one or the other per diagram:

```yaml
type: c4-container
orientation: landscape   # auto, portrait or landscape

elements:
  - {id: a, kind: container, label: API, at: [0, 0]}
```

The same field works for every diagram type. `--print-layout` keeps it, so a
frozen layout still renders the way you saw it.

## Commands

`docforge diagram` and `docforge icons` are DiagramForge's commands with the document around
them: every block of a draft, the draft's brand tokens, the slide region of a deck and the paper
of its template. Each takes `--json` and returns the usual `Result`/`Problem` envelope, with a
matching function in `docforge.api` (`diagram`, `icons_sync`, `icons_list`, `icons_status`,
`icons_show`).

```bash
# Render every diagram block in a draft to previews/<draft>-diagram-N.svg
uv run docforge diagram workspace/proposal/acme-cloud/draft.md

# Validate without writing anything; exits 1 on an error, 0 on warnings only
uv run docforge diagram workspace/proposal/acme-cloud/draft.md --check

# Print the YAML with the computed `at` filled in (diagramforge layout)
uv run docforge diagram workspace/proposal/acme-cloud/draft.md --print-layout

# Add only the missing `at` entries to the draft (diagramforge layout --suggest --write)
uv run docforge diagram workspace/proposal/acme-cloud/draft.md --suggest --write

# The quality report of every block, measured on its slide in a deck (diagramforge report)
uv run docforge diagram workspace/presentation/kickoff/draft.md --report --json

# Write imported diagram YAML as a fenced block ready to paste in a draft
uv run docforge diagram import architecture.mmd --fenced

# List indexed icons, explain one id, sync a pack (diagramforge icons)
uv run docforge icons list azure --search kubernetes
uv run docforge icons show azure/aks
```

What each option measures or prints is described in the guides:
[the quality report](quality.md#quality-report), [automatic layout](../concepts/layout.md)
and [icons](icons.md#commands).

## Checks

`validate` and `docforge diagram --check` report every diagram problem
`diagramforge check` finds, with its rule name (`diagram_syntax`, `diagram_overlap`, the notation and icon
checks and the others listed in [Quality report and checks](quality.md#checks-and-notation-warnings)). DocForge
adds what only a document knows:

| Rule | When |
| --- | --- |
| `diagram_too_wide` | still too wide on the landscape page its width earned; the message names the columns that fit |
| `diagram_too_tall` | taller than the template's page prints it |
| `diagram_slide_region` | a deck's slide region for the diagram could not be matched |
| `deck_diagram_count`, `deck_diagram_mixed`, `deck_diagram_layout`, `deck_diagram_small` | the deck rules under [In presentations](#in-presentations) |

Style and language checks ignore the YAML; placeholders inside a diagram are still errors, while
the evidence check reads the diagram's visible labels and technologies.

## Icon provenance

When a release is published, `manifest.json` records every icon it used:

```json
"icons": [{"id": "azure/aks", "pack": "azure", "release": "V25", "sha256": "..."}]
```

`docforge verify` compares each record with the cache and reports an icon whose
release is missing or whose bytes changed, so a diagram can be reproduced with
the exact artwork it was published with.
