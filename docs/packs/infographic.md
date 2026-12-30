# Infographic pack

The diagram types to read at a glance: a few items laid out as numbered steps, a cycle, options
side by side, a pyramid of levels, a timeline, key figures, a funnel, stacked bands, before and
after, a two by two grid, a radar or concentric rings. Several of them together make a
one-page summary; DocForge's `infographic` document builds them from a book's study data, with no
AI. See [Diagram types](types.md) for every pack. On the documentation site each example is drawn
above its YAML.

The twelve types share one model: a list of `items`, each with a `label`, an optional `text`, an
optional `value` (a figure, for `stats`) and the `link` and `note` every node may carry (a
`#fragment`, a relative path or an `http(s)` address, and up to 600 characters shown on hover).
The layout is automatic and fixed by the order of the items, there is no key, and each item takes
the next colour of the same six tints as the mind map. None of them has a Mermaid export; the
other exports draw the same picture. The examples quote chapter 6 of the *Security Architecture
Handbook*.

## Steps

Use `steps` for an ordered path: the sections of a chapter, the stages of a method. Items are
numbered and run left to right in rows of four (2 to 8 items); with `orientation: landscape` they
run on one row, as a band across a poster (`stats` too, instead of rows of three).

````markdown
```diagram
type: steps
title: Identity architecture in six steps
alt: The six numbered sections of chapter 6 in reading order, from the identity fabric to the worked example.
items:
  - label: The Identity Fabric
    text: "6.1"
    link: "#sec-identity-fabric"
  - label: Authentication Assurance and Phishing-Resistant Methods
    text: "6.2"
    link: "#sec-authentication-assurance"
  - label: Federation Architecture
    text: "6.3"
    link: "#sec-federation-architecture"
  - label: Session and Token Architecture
    text: "6.4"
    link: "#sec-session-token-architecture"
  - label: The Identity Attack Surface
    text: "6.5"
    link: "#sec-identity-attack-surface"
  - label: Worked Example — Consolidating Three Workforce Directories
    text: "6.6"
    link: "#sec-identity-worked-example"
```
````

## Cycles

Use `cycle` for practices that feed each other, such as the clauses of a chapter's key takeaway:
items sit on a circle, each arrow leading to the next and the last back to the first (3 to 8
items).

````markdown
```diagram
type: cycle
title: Identity fabric
alt: The five commitments of chapter 6's key takeaway, each leading to the next.
items:
  - label: Design the fabric
    text: One authoritative source per population.
  - label: Set assurance by risk
    text: Phishing-resistant where it matters.
  - label: Standardize federation
    text: Current OAuth 2.0 and OpenID Connect profiles.
  - label: Keep tokens short
    text: Audience-bound and, where it matters, sender-constrained.
  - label: Defend identity
    text: Identity systems are the crown jewels.
```
````

## Comparisons

Use `compare` for the options of one decision side by side: the `label` names the option, the
`text` says when to choose it and the `note` what follows (2 to 4 items; an option without
`text` is a warning).

````markdown
```diagram
type: compare
title: Choose the target workforce identity topology
alt: Three workforce identity topologies side by side, with when to choose each and what follows.
items:
  - label: One cloud identity provider, legacy directory contained
    text: "Choose when: mostly cloud and software-as-a-service estate."
    note: Modern protocols and one policy point; legacy applications need bridging.
  - label: On-premises directory as primary, federated to the cloud
    text: "Choose when: large legacy estate; strict data residency."
    note: Familiar operations; carries legacy protocols and attack paths forward.
  - label: Broker over several providers
    text: "Choose when: frequent acquisitions; federated business units."
    note: Flexibility and exit options; additional component to secure and run.
```
````

## Pyramids

Use `pyramid` for levels that build on each other, written from the narrow top to the wide base
(2 to 6 items). It is drawn as a real triangle: each level is numbered inside, and its label and
text sit on the right, joined to the level by a line, so a short apex never cuts a name.

````markdown
```diagram
type: pyramid
title: Authenticator assurance levels
alt: AAL3 at the top, AAL2 in the middle and AAL1 at the base.
items:
  - label: AAL3
    text: Phishing-resistant, hardware-bound authenticator.
  - label: AAL2
    text: Multi-factor; a phishing-resistant option offered.
  - label: AAL1
    text: Single-factor authentication.
```
````

## Timelines

Use `timeline` for moments in order, such as the milestones of a worked example: labels
alternate above and below the line (2 to 8 items).

````markdown
```diagram
type: timeline
title: Directory consolidation
alt: Four moments of the directory consolidation, from the start to month 20.
items:
  - label: Start
    text: 3 directories, 2 identity providers, 11 trust and sync relationships.
  - label: Month 9
    text: Both two-way forest trusts removed.
  - label: Month 19
    text: Acquired directory decommissioned after 30 days without authentication traffic.
  - label: Month 20
    text: Programme finished, inside the 24-month integration plan.
```
````

## Key figures

Use `stats` for the few figures a reader should remember: each item's `value` is drawn large over
its `label` (1 to 6 items; every item needs a `value`). Write the figures as the source writes
them.

````markdown
```diagram
type: stats
title: Identity estate after the acquisition
alt: Key figures of the worked example in chapter 6.
items:
  - value: "16,500"
    label: Workforce identities
    text: Across three directories.
  - value: "13,800"
    label: People behind them
  - value: "108"
    label: Applications federated
    text: To the cloud identity provider.
  - value: "24"
    label: Legacy applications
    text: On the retained directory.
  - value: "18"
    label: Applications retired
```
````

## Funnels

Use `funnel` for a population that narrows stage by stage: third parties screened down to the few
that get a technical review, leads down to customers (2 to 6 items, widest first). Each item shows
its `label` and `value` in bold and its `text` below, inside a band that narrows to the bottom.

````markdown
```diagram
type: funnel
title: Third-party tiers
alt: About 2,400 third parties are screened; about 60 critical ones get technical review.
items:
  - {label: All third parties, value: "~2,400", text: "Screening: sanctions, finances, basic posture"}
  - {label: Moderate and low, value: "~2,130", text: "Questionnaire (moderate) or standard terms (low)"}
  - {label: High, value: "210", text: "Independent assurance reports, SSO, SCIM"}
  - {label: Critical, value: "~60", text: "Technical review and testing"}
```
````

## Bands

Use `bands` for layers stacked on each other, top to bottom, such as defence in depth or a
hardening stack (2 to 6 items). `across` adds one tall box on the right for what spans every layer.

````markdown
```diagram
type: bands
title: Hardening in layers
alt: Four hardening layers from admission to base image, with checks in pipelines across all of them.
across: Checks in pipelines, every layer
items:
  - {label: Admission, text: "pod security, signed images"}
  - {label: Cluster settings, text: "API, kubelet, roles"}
  - {label: Host settings, text: "services, kernel, access"}
  - {label: Base image, text: "minimal, patched"}
```
````

## Before and after

Use `before-after` for a current and a target state side by side, each a panel with a heading and
up to six items. `transition` adds a middle panel for the step in between, so AS-IS to TO-BE can
show its intermediate state.

````markdown
```diagram
type: before-after
title: Replacing a provider behind one port
alt: Today every consumer calls the provider SDK; in the target a small domain port and an adapter hide it.
before:
  label: "Today: provider called from every consumer"
  items:
    - {label: Checkout, text: calls the provider SDK}
    - {label: Billing, text: calls the provider SDK}
    - {label: Reporting, text: calls the provider SDK}
after:
  label: "Target: one replaceable boundary"
  items:
    - {label: "Domain port", text: small and stable}
    - {label: "Adapter", text: provider-specific}
    - {label: "Provider", text: or its replacement}
```
````

## Two by two grids

Use `quadrant` for a two by two grid on two axes, such as value against fit or impact against
effort. Give exactly four items, read top-left, top-right, bottom-left, bottom-right, and name the
axes with `x_axis` and `y_axis` (low to high, left to right and bottom to top).

````markdown
```diagram
type: quadrant
title: Application portfolio in four moves
alt: Applications with high value and high fit are invested in; low value and low fit are eliminated.
x_axis: Technical fit
y_axis: Business value
items:
  - {label: Migrate, text: Move to a better platform}
  - {label: Invest, text: Extend and modernize}
  - {label: Eliminate, text: "Retire, move its users"}
  - {label: Tolerate, text: "Keep running, no new spend"}
```
````

## Radars

Use `radar` to compare up to three series on three to eight axes with one `scale`, such as claimed
and evidenced maturity. Each item is an axis; each entry of `series` gives one value per item.

````markdown
```diagram
type: radar
title: Claimed and evidenced maturity
alt: Evidenced maturity is two levels below the claimed one on all four capabilities.
scale: 5
items:
  - {label: Sourcing}
  - {label: Data and knowledge}
  - {label: Evaluation}
  - {label: Monitoring}
series:
  - {label: claimed, values: [4, 4, 3, 3]}
  - {label: evidenced, values: [2, 2, 1, 1]}
```
````

## Rings

Use `rings` for concentric layers, outermost first (2 to 5 items), such as the dependency rule of a
clean architecture. `arrows: inward` or `outward` adds three arrows across the rings, named by
`arrows_label`.

````markdown
```diagram
type: rings
title: The dependency rule as rings
alt: Adapters outside, use cases in the middle and the domain model at the centre; dependencies point inward.
arrows: inward
arrows_label: Dependencies point inward
items:
  - {label: Adapters, text: "web framework, database, provider SDK"}
  - {label: Use cases, text: interfaces declared by policy}
  - {label: Domain model, text: and invariants}
```
````

## Cards

Two more types make a whole page rather than a figure (`DG-DEC-009`). They are drawn by
`diagramforge card`, not inside a document's `diagram` block: a book puts the SVG in its web
pages and its PDF, and the PNG in its Word file.

- `reference-card`: a header (`eyebrow`, `title`, `subtitle`, `icon`), a `table` (`caption`,
  `columns`, `rows` of `cells` with an optional `icon` and `link`), `panels` and `chips`.
  Instead of the table, the main block may be one of eight other shapes, so that a set of cards
  need not all look alike (a card has one main block):
  - `compare`: a `caption` (the question) and two to four `options`, each a `title`, an optional
    `icon` and labelled `fields` (`label`, `text`). Options sit side by side when each gets 170 pt
    and in a grid otherwise (two by two on a book page).
  - `steps`: an optional `caption` and two to ten `items` (`number`, `title`, `text`, `link`) on a
    numbered rail.
  - `levels`: an optional `caption` and two to seven `items` (`label`, `text`, `note`) as a pyramid;
    the first item is the top.
  - `cycle`: an optional `caption`, an optional `centre` label and two to eight `items` (statements)
    around a ring of numbered stops, with the statements numbered beside it.
  - `timeline`: an optional `caption` and two to twelve `items` (`when`, `title`, `text`) on a line
    across the card when each moment gets 120 pt, down a numbered rail otherwise.
  - `stats`: an optional `caption`, an optional `measure` (what every value is) and two to eight
    `items` (`value`, `label`, `note`) as tiles with the value large.
  - `checklist`: an optional `caption` and two to twelve `items` (questions or criteria), each with
    an empty box, in two columns when each gets 280 pt.
  - `case`: an optional `caption` and two to six `items` (`label`, `text`), a worked example told in
    its parts (context, alternatives, outcome...), side by side with arrows when each gets 150 pt
    and down a rail otherwise.
- `process`: the same header, `phases` (each a `label`, `range`, `text` and numbered `steps` with
  `icon` and `link`), `panels` and `chips`.

A panel has a `kind` that sets its colour and bullets: `info` (a paragraph), `takeaways` and
`outcomes` (check marks), `when` and `note` (arrows), `routes` (two-column `rows`, such as a reader
and where to start). `orientation` is `landscape` (1200 pt, panels beside the table) or `portrait`
(640 pt, panels under it); `--scheme dark` draws the dark version. An icon is a name from the
`concepts` pack or `auto`, which matches the row's label against the pack's aliases; a row with no
match gets its number in a coloured dot.

```bash
diagramforge card card.yaml                    # card.svg
diagramforge card card.yaml --scheme dark      # card.dark.svg
diagramforge card card.yaml --orientation portrait --png -o page.svg   # page.svg and page.png
```

`render_card_svg(card, id_prefix="ch3", parts=True)` names each part of the drawing with a group
`<g id="ch3-<part>" data-part="<part>">`: `header`, `main`, one `panel-<kind>` per panel
(`panel-info`, `panel-takeaways`, `panel-when`...), `sections` (the chips) and `footer`. The
drawing is the same; a video or a page can reveal the parts one by one. Without `parts` the SVG
has no groups.

For Word, `diagramforge.card_word.render_card_openxml(card)` writes the same card as native Word
content, not a picture: one table whose rows are the card's parts. The header is a shaded row that
repeats at the top of the next page when the card runs on, so it is never left alone; each shape
is laid out in rows (a pyramid is
one centred band per level, the cycle numbered stops with the loop back to the first, the figures a
row of tiles), panels are tables with a coloured title row and the chips are shaded text. Every
word stays text a reader can select, search and edit; rows never split across pages; the body font
is the document's own. Icons are inline vector shapes converted from the pack's SVG paths and recoloured; the section
chips are bordered tags. Links are left out (a raw block cannot add the relationships they need).

`render_card_drawing(card, max_width_pt, max_height_pt)` draws the card as the PDF prints it:
one inline Word drawing group of native shapes (rounded boxes, circles, lines, the pyramid's
trapezoids, the cycle's arrows, the icons as custom geometry) and one text box per paragraph,
placed where the PDF's picture puts them, in the light scheme and Inter, scaled to fit the box
given. Every word is still text; nothing is a picture. A drawing does not split across pages, so
the caller passes the page's text area.

Every word on a card comes from its YAML; DiagramForge invents none. HandbookForge writes a book's
cards from its manuscript and checks that every text is the book's own.
