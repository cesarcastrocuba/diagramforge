# Generic pack

The diagram types of any field: who talks to whom and in which order, who does what in a process, how data moves, how many of something there are, values against a threshold, durations on a time axis, who is responsible, the causes of an effect and decisions. See [Diagram types](types.md) for every pack. On the documentation site each example is drawn above its YAML.

## Sequence

A `sequence` diagram describes the process and scenario views. Participants sit
in one row, each lifeline drops from its box centre, and messages get one row
each (`MESSAGE_GAP = 34` pt). `sync` is a filled arrow, `async` an open arrow and
`reply` a dashed open arrow; `from == to` draws a self message as a small loop
30 pt to the right. Fragments (`loop`, `alt`, `opt`, `par`, `critical`) span the
lifelines of their messages; each draws the UML operator tag (`loop`) in a white
box at the frame's top-left and its guard (`[every order]`) next to it. They nest
but may not partially overlap. A message label sits above its arrow in the
adjacent lifeline gap nearest the sender, so it never breaks an intermediate
lifeline; a self message's label sits to the right of its loop.

```yaml
type: sequence
title: Pricing a order payment
participants:
  - {id: shopper, kind: person, label: Online shopper}
  - {id: api, kind: container, label: Payments API}
  - {id: db, kind: database, label: Transactions DB}
  - {id: merchant, kind: system, label: Merchant, external: true}
messages:
  - {from: shopper, to: api, label: Pays at checkout}
  - {from: api, to: db, label: Store event, technology: JDBC}
  - {from: db, to: api, label: Event id, kind: reply}
  - {from: api, to: api, label: Settle the order}
  - {from: api, to: merchant, label: Send invoice, kind: async}
fragments:
  - {kind: loop, label: every order, first: 2, last: 4}
```

At least two participants and one message are required. An unknown participant
is `diagram_unknown_reference`, a duplicated id `diagram_duplicate_id`, a
message label that wraps to more than two lines `diagram_text_overflow`, and a
fragment index outside `1..messages` or a partial overlap `diagram_fragment`.
`at` is not allowed in a sequence diagram. When more than eight messages are
drawn, the participant boxes repeat at the bottom in the UML style. In
PowerPoint the arrows are **not** glued to the boxes: lifelines are not shapes,
so the connectors keep their scene geometry.

## Swimlanes

A `swimlane` shows a process across the roles that own it. Each lane is a band
with a header column; steps sit in columns that follow the flows.

````markdown
```diagram
type: swimlane
title: Payment dispute handling
lanes:
  - {id: customer, label: Customer}
  - {id: support, label: Support}
  - {id: billing, label: Billing}
steps:
  - {id: s, lane: customer, kind: start}
  - {id: open, lane: customer, kind: task, label: Opens a dispute}
  - {id: check, lane: support, kind: task, label: Checks the order payment}
  - {id: valid, lane: support, kind: decision, label: "Valid claim?"}
  - {id: refund, lane: billing, kind: task, label: Issues a refund}
  - {id: close, lane: support, kind: task, label: Closes the case}
  - {id: e, lane: support, kind: end}
flows:
  - {from: s, to: open}
  - {from: open, to: check}
  - {from: check, to: valid}
  - {from: valid, to: refund, label: "yes"}
  - {from: valid, to: close, label: "no"}
  - {from: refund, to: close}
  - {from: close, to: e}
```
````

Kinds are `start` (circle), `end` (circle with a bold border), `task` (rounded
box), `decision` (diamond) and `event` (circle with its label below). A `task`,
`decision` or `event` needs a label. Lanes are horizontal bands in YAML order;
`direction: TB` turns each lane into a vertical band. Columns come from the
longest path over the flows (a cycle is broken at the flow that closes it, in
YAML order); an optional `at: N` on a step pins its column. Two steps in the same
lane and column are `diagram_overlap`. A flow inside one lane is a straight line;
a flow that changes lane is an elbow through the gap between columns. A flow into
a `start` or out of an `end` is `diagram_flow_direction`, and a decision with
fewer than two outgoing flows is `diagram_decision`.

`validate` also reports `diagram_line_crosses_element` when an elbow would pass
through another step, and `diagram_text_overflow` when a lane or step label does
not fit. `--print-layout` fills the computed column into every step.

`density: compact` draws smaller steps, lower lanes and narrower gaps for a book
page, with the same text a point smaller. When several branches of a decision go
to other lanes, they leave the same top or bottom edge of the diamond side by
side, run straight out to their own level and then across, with each label beside
its run outside the diamond, so no label sits on the decision's text.

## Data flow

A `dataflow` uses Yourdon/DeMarco notation: externals are rectangles with a grey
border, processes are blue ellipses that fill the cell height, and stores are open
on the right. Both are sized to their text and centred in the cell, so a store's
edges never run into a boundary label. Dashed red frames are trust boundaries.

````markdown
```diagram
type: dataflow
title: Order payment processing (level 1)
elements:
  - {id: merchant, kind: external, label: Merchant, at: [0, 2]}
  - {id: p1, kind: process, label: 1. Capture event, at: [0, 1]}
  - {id: p2, kind: process, label: 2. Price trip, at: [1, 1]}
  - {id: d1, kind: store, label: D1 Order payments, at: [1, 0]}
boundaries:
  - {id: trust, label: Company network, contains: [p1, p2, d1]}
relations:
  - {from: merchant, to: p1, label: settlement file}
  - {from: p1, to: d1, label: event}
  - {from: d1, to: p2, label: event}
  - {from: p2, to: merchant, label: invoice}
```
````

Elements use the same `at: [row, column]` grid and the same automatic layout as
C4, and every relation needs a label because it carries the data. A flow between
two stores or two externals is `diagram_dataflow_rule`: data must pass through a
process. A process with no input or no output is the same rule. The other checks
(`diagram_overlap`, `diagram_boundary_overlap`, `diagram_line_crosses_element`,
`diagram_text_overflow`) are the C4 ones.

## Unit charts

A `units` chart answers "how many of what at each step" with one block per
unit: one column per step, the series stacked in it (the first at the bottom),
the count of each series beside its blocks in its colour and the step's total on
top. It suits small integer counts where the handover between two series is the
point, such as pods moving from one cloud to another during a cutover.

````markdown
```diagram
type: units
id: pod-shift
title: "Pods per cloud at each cutover step"
unit: "one pod"
note: "illustrative"
steps: ["0 start", "1 canary", "2 half", "3 most", "4 done"]
series:
  - {label: "Azure", counts: [4, 3, 2, 1, 0]}
  - {label: "GCP", counts: [0, 1, 2, 3, 4]}
```
````

Every block takes the same size, chosen from the tallest column. The key beside
the chart has one swatch per series and an outlined block for `unit`, what a
block stands for, with `note` as a caveat (`= one pod (illustrative)`); `legend:
none` hides it. Up to 8 steps, 4 series and 12 units per cell, with the counts of
a series matching the steps one for one. Series take the categorical roles of
the diagram tokens in order (`series1` to `series4`), and `tone: <role>` picks
another named role (`accent`, `positive`, `warning`, `critical`, `muted`). The
layout is automatic, there are no `at` coordinates, and the chart works in
documents, full slides and condensed panels. Until DiagramForge 0.12.0 the chart
was a grid of loose squares, one row per series; the YAML did not change.

## Mind maps

A `mindmap` shows one topic and its parts at a glance: a chapter and its
sections, a course and its modules, a decision and the questions under it. The
topic sits in the middle; its children are the main branches, each in its own
colour, and their children branch further out in the same colour.

````markdown
```diagram
type: mindmap
title: "Identity architecture"
alt: "A mind map of identity architecture, its four parts and their topics."
nodes:
  - {id: identity, label: "Identity architecture"}
  - {id: fabric, label: "The identity fabric", parent: identity}
  - {id: sources, label: "Sources of truth", parent: fabric}
  - {id: brokers, label: "Directories and brokers", parent: fabric}
  - {id: assurance, label: "Authentication assurance", parent: identity}
  - {id: passkeys, label: "Passkeys", parent: assurance}
  - {id: federation, label: "Federation", parent: identity}
  - {id: oidc, label: "OpenID Connect", parent: federation}
  - {id: attacks, label: "The identity attack surface", parent: identity}
```
````

Exactly one node has no `parent`: the topic. Main branches go to the right and
to the left, split so both sides hold about as many leaves, and each side reads
top to bottom in the order the nodes are written. `side: left|right` on a main
branch places it by hand; `layout: right` puts every branch on the right, like
an outline. Every leaf has its own row and every level its own column, so the
map keeps the order of its source. The layout is automatic (no `at`), there is
no key, and labels wrap to three lines. The check warns beyond four levels,
sixty nodes or a label longer than three lines. The Mermaid export is a native
Mermaid `mindmap`; the other exports draw the same picture.

A node may carry a `link` (a `#fragment`, a relative path or an `http(s)`
address) and a `note` of up to 600 characters. In an SVG the node becomes a
link, the note shows on hover (`<title>`), and both are on the node as
`data-note` and `data-node`, so a page can show the note beside the map, as the
book sites do. Any other link is an error and is never drawn.

### A map from headings

`diagramforge mindmap chapter.md --depth 2 -o chapter-map.yaml` writes the map of
a Markdown or Quarto file's headings, so a chapter's map comes from its outline
and needs no drawing by hand (`diagramforge.mindmap.outline_to_mindmap` from
Python). A single top-level heading is the topic; with several, `--title` names
the topic and they become the main branches. `--depth` is how many heading
levels under the topic the map keeps. `--link-base ch06.html` links each node to
`ch06.html#<anchor>` (a heading without an anchor links to the closest anchored
heading above it). Each node's note is the first sentence of its section's first
paragraph, word for word, without a leading bold label such as **Definition.**;
`--no-notes` leaves notes out. Headings in code blocks and in fenced divs
(a callout's title) are left out; a node's id is the heading's anchor
(`{#sec-...}`) when it has one, else its words without the heading's number.

## Bar charts

Use `bars` for a few values on one scale, read against a threshold: losses of each option against
a tolerance, coverage against a target. Bars run horizontally; `markers` draw lines across the plot
(`tone: accent` for a second kind of mark), `highlight` marks the chosen bar and `unit` follows each
value.

````markdown
```diagram
type: bars
title: Store ransomware options against the board's tolerance
alt: Only option C brings the P90 loss, 5 M€, under the 8 M€ tolerance.
unit: M€
markers:
  - {at: 8, label: Board tolerance 8 M€}
bars:
  - {label: Baseline, text: no change, value: 21}
  - {label: A, text: "EDR + managed 24x7, cost 1.6 M€", value: 14}
  - {label: B, text: "Immutable store backups, cost 1.2 M€", value: 11}
  - {label: C (approved), text: "B + zero trust supplier access, cost 2.3 M€", value: 5, highlight: true}
```
````

When every bar has a `target`, the chart becomes a gap chart: a dot for the `value`, a ring for the
`target` and the gap between them, named by `value_label` and `target_label`.

````markdown
```diagram
type: bars
title: Claimed and evidenced maturity per capability
alt: Evidence sits two levels below the claim on every capability.
scale: 5
value_label: evidenced
target_label: claimed
bars:
  - {label: Sourcing, value: 2, target: 4}
  - {label: Data and knowledge, value: 2, target: 4}
  - {label: Evaluation, value: 1, target: 3}
  - {label: Monitoring, value: 1, target: 3}
```
````

## Durations

Use `durations` for phases on a time axis from `start` to `end`: a recovery sequence, a plan.
`after` draws the dependency arrows, `milestone: true` a diamond at `start`, `lane` groups tasks in
bands (a roadmap by quarter), and `markers` the objectives.

````markdown
```diagram
type: durations
title: Recovering the minimum viable company
alt: Identity, PKI, platforms and applications recover in sequence in 22 hours, within the 24-hour objective.
unit: h
start: 0
end: 24
note: "Before the vault: about 5 days (120 h), off this scale"
markers:
  - {at: 20, label: Online orders resume (h 20), tone: accent}
  - {at: 24, label: Objective 24 h}
tasks:
  - {id: identity, label: Identity, start: 0, end: 6}
  - {id: pki, label: PKI and secrets, start: 6, end: 9, after: [identity]}
  - {id: platforms, label: Platforms and data, start: 9, end: 16, after: [pki]}
  - {id: apps, label: Applications, start: 16, end: 22, after: [platforms]}
```
````

````markdown
```diagram
type: durations
title: Roadmap by quarter (illustrative)
alt: Two lanes of work across four quarters with one milestone.
unit: Q
start: 0
end: 4
tasks:
  - {id: lz, label: Landing zone, start: 0, end: 1, lane: Platform}
  - {id: net, label: Network hub, start: 0.5, end: 2, lane: Platform, after: [lz]}
  - {id: wave1, label: Migration wave 1, start: 2, end: 3, lane: Applications, after: [net]}
  - {id: go, label: First workloads live, start: 3, milestone: true, lane: Applications, after: [wave1]}
```
````

## Responsibility matrices

Use `responsibility` for who does what: one row per activity, one column per role. Cells holding
`R`, `A`, `C` and `I` are tinted as a RACI matrix and a key is added; any other short word (up to
16 characters) is shown as written, with `key` explaining it, as in a customer and provider split.
`group` heads a run of rows. `validate` warns when a row has more than one `A`.

````markdown
```diagram
type: responsibility
title: Who runs each layer per service model
alt: The customer always owns data and access; the provider takes more layers from IaaS to SaaS.
roles: [IaaS, PaaS, SaaS]
key: {Customer: runs it, Provider: runs it}
rows:
  - {label: Data and access, cells: [Customer, Customer, Customer]}
  - {label: Application, cells: [Customer, Customer, Provider]}
  - {label: Runtime and middleware, cells: [Customer, Provider, Provider]}
  - {label: Operating system, cells: [Customer, Provider, Provider]}
  - {label: Virtualization, cells: [Provider, Provider, Provider]}
  - {label: Physical hosts and network, cells: [Provider, Provider, Provider]}
```
````

````markdown
```diagram
type: responsibility
title: Exception approval (illustrative)
alt: A RACI matrix for three activities.
roles: [Requester, Security architect, Business director, Board]
rows:
  - {label: Request with compensating controls, cells: [R, C, I, ""], group: Request}
  - {label: Assess within 2 working days, cells: [I, R, C, ""], group: Assess}
  - {label: Accept up to 12 months, cells: [I, C, A, I], group: Assess}
```
````

## Fishbones

Use `fishbone` for the causes of one effect (an Ishikawa diagram): the `effect` at the head, one
`bones` entry per category, each with its causes.

````markdown
```diagram
type: fishbone
title: Root causes of the retailer's costliest data issues
alt: Three causes behind the 50 costliest of 340 issues; fixing them closed 31.
note: Causes from the example in Section 7.4 of the Data Governance book.
effect: {label: 50 costliest of 340 issues, text: "3 causes fixed: 31 closed"}
bones:
  - {label: Process, causes: [Manual stock adjustment in stores]}
  - {label: System, causes: ["Mapping error, warehouse interface"]}
  - {label: Supplier, causes: [Product data without validation]}
  - {label: Rule, causes: []}
```
````

## Decision trees

Use `decision-tree` for a choice made by questions: `kind: question` nodes branch, each child names
the `answer` that leads to it, and outcomes end the branches (`tone` colours them `critical`,
`caution`, `good` or `neutral`). Nodes list their `parent`; the layout is automatic, top-down.
A question needs at least two answers.

````markdown
```diagram
type: decision-tree
title: Which review a change gets
alt: A change intake leads to a risk tier question; high goes to tier 1, medium to tier 2, low to tier 3.
nodes:
  - {id: intake, label: Change intake, text: short security brief}
  - {id: tier, label: "Risk tier?", kind: question, parent: intake}
  - {id: t1, label: Tier 1, text: "full threat model, design authority review", parent: tier, answer: high, tone: critical}
  - {id: t2, label: Tier 2, text: "review, template threat model", parent: tier, answer: medium, tone: caution}
  - {id: t3, label: Tier 3, text: self-service checklist, parent: tier, answer: low, tone: good}
```
````

## Pipelines

Use `pipeline` for stages a thing passes through in order, each with controls: the zones of a
data lake, the stages of a delivery pipeline (build, test, staging, production). An optional
`source` box leads in; each stage is a column with its heading, its `text` and up to six
`items`; a stage's `gate` is written on the arrow into it (the check a hand-off must pass).
`side` boxes sit under a stage (`under`), dashed when temporary, with an optional arrow from
the stage (`arrow: age`).

````markdown
```diagram
type: pipeline
title: Zones of the lake
alt: Sources land in the raw zone, are cleaned and conformed, then modeled into curated data sets with owners; a sandbox expires and old data ages into the archive.
source: {label: Sources, text: "apps, files, events"}
stages:
  - id: raw
    label: Raw zone
    text: as delivered, immutable
    items: [orders_2026_12.json]
  - id: cleaned
    label: Cleaned zone
    text: typed, deduplicated, conformed
    items: [orders]
    gate: schema checked
  - id: curated
    label: Curated zone
    text: modeled data sets with owners
    items: [sales by store and day]
side:
  - {label: "Sandbox: exploration, expires", under: raw, dashed: true}
  - {label: "Archive: cold tier", under: curated, arrow: age}
```
````
