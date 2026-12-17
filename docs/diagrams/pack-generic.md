# Generic pack

The diagram types of any field: who talks to whom and in which order, who does what in a process, how data moves, and how many of something there are. See [Diagram types](types.md) for every pack. On the documentation site each example is drawn above its YAML.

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

A `units` chart answers "how many of what at each step" with one small square
per unit: one column per step, one row per series. It suits small integer counts
where the handover between two series is the point, such as pods moving from one
cloud to another during a cutover.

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

One row per series, one column per step, and one square per unit in the series
colour. `unit` names what a square stands for and `note` is a caveat; both are
shown in the key under the grid (`= one pod (illustrative)`), which `legend:
none` hides. Up to 8 steps, 4 series and 12 units per cell, with the counts of a
series matching the steps one for one; a cell wraps to at most two rows and every
square takes the same size, chosen from the widest cell. Series take the
categorical roles of the diagram tokens in order (`series1` to `series4`), and
`tone: <role>` picks another named role (`accent`, `positive`, `warning`,
`critical`, `muted`). The layout is automatic, there are no `at` coordinates,
and the chart works in documents, full slides and condensed panels.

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

