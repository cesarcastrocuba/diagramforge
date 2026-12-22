# Layout and routing

How DiagramForge places the elements when the YAML gives no positions, how it routes the lines
between them, and how a relation that goes both ways is drawn.

## Two-way relations

The C4 convention is one arrow per relationship, labelled from the side that
starts it. A two-headed arrow is only for a symmetric relationship where neither
side is the caller, such as replication, synchronisation or a peer exchange:

```yaml
relations:
  - {from: primary, to: replica, label: Replicates to, bidirectional: true}
```

It draws one line with an arrowhead at each end and one label, in all three
outputs. `bidirectional` is available in `c4-context`, `c4-container`,
`c4-component` and `deployment`. In a sequence diagram it is an error (draw the
reply as its own message), in a data flow and in a swimlane too (draw the return
as a second named flow). A two-way relation plus a second relation in the
opposite direction is `diagram_syntax`, because the pair would be drawn twice.
Mermaid `BiRel` and D2 `<->` import as one two-way relation.

## Automatic layout

`at` is optional. When no element has `at`, the diagram uses `layout: auto` and
DiagramForge places every element with a deterministic layered layout: longest-path
ranks over the relations (a cycle is broken at the relation that closes it, in
YAML order), persons pinned to the first rank, four barycenter sweeps with ties
in YAML order, boundary members kept contiguous inside each rank, external
elements on the far side of the boundary block (right in `TB`, bottom in `LR`),
and empty cells inserted where a straight line would pass through an element of
a middle rank. `direction: TB` (default) or `direction: LR` chooses the flow
axis; it only applies to `auto`.

A bounded repair pass then moves elements involved in a line crossing or a
boundary problem to free cells while that lowers
`1000 * crossings + 1000 * boundary problems + Manhattan relation length in
cells`, so an ordinary C4 diagram comes out without crossings.

`layout: grid` is the default when every element has `at`. Mixing placed and
unplaced elements, `layout: auto` with an `at`, or `layout: grid` without one is
the error `diagram_layout_mixed`.

```yaml
type: c4-container
layout: auto
direction: LR
elements:
  - id: api
    kind: container
    label: Payments API
    technology: Java
    description: Receives order payments
  - id: db
    kind: database
    label: Transactions DB
    technology: Azure SQL
relations:
  - from: api
    to: db
    label: Reads and writes
    technology: JDBC
```

An automatic diagram then goes through the same grid layout and the same
validation as a hand-placed one. If a line still crosses an element or two frames
overlap, the problem tells you to set `at` by hand for those elements. Freeze the
computed coordinates to adjust them:

```bash
# Print the same YAML with the computed at filled in and layout removed
diagramforge layout diagrams/payments.yaml
```

## Flow arrangement

`arrange: layers` (the default) keeps the layered placement described above.
`arrange: flow` applies the reading convention instead: **inputs on the left (or
at the top), the main components to their right, and whatever they connect to
underneath.** The inputs (external systems and people that only send) take the
first column; the main line follows the flow out of each input, left to right
with `direction: LR` and top to bottom with `direction: TB`; a component that
only serves one main-line element hangs on the next row under it, and a chain
such as a handler followed by its external services stacks in order. In a
deployment diagram the same rule orders the root nodes and, inside each node,
its blocks: the node that holds the inputs goes left, the node with the most
elements beside it, and a node or external reached through one block goes under
that block's column. The placement is deterministic; the tests score it against
the layered placement on the same diagram and reject a result that is worse than
a small margin.

```yaml
type: c4-container
layout: auto
direction: LR
arrange: flow
elements:
  - {id: shops, kind: system, external: true, label: Shops, size: small}
  - {id: source, kind: container, label: Shop source, technology: Kafka, size: small}
  - {id: events, kind: queue, label: Scan events, technology: Kafka, size: small}
  - {id: service, kind: container, label: Event Normaliser, technology: Kotlin, size: wide}
relations:
  - {from: shops, to: source, label: Sends scan events to, technology: Kafka}
  - {from: source, to: events, label: Publishes scan events to, technology: Kafka}
  - {from: events, to: service, label: Consumes scan events from, technology: Kafka}
```

The parcel-tracking fixtures in `tests/fixtures/diagrams/phase13/` show both
arrangements with the same content: `application-grid.yaml` and
`infrastructure-grid.yaml` place every element by hand, and
`application-flow.yaml` and `infrastructure-flow.yaml` ask for `arrange: flow`
with no `at`. `span` needs a grid, so the flow copies keep `size` and leave
`span` to the grid copies.
