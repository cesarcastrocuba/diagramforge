# Data pack

The diagram types of data architecture, engineering and governance: entities and their relationships, where a datum comes from, and a fact with its dimensions. `er-diagram` was in the
[architecture pack](architecture.md) until this pack existed; its YAML is unchanged. Data moving
between processes and trust boundaries is drawn with [`dataflow`](generic.md#data-flow), in the
generic pack. See [Diagram types](types.md) for every pack. On the documentation site each example
is drawn above its YAML.

## Entity-relationship diagrams

An `er-diagram` uses the Information Engineering (crow's foot) notation of James
Martin and Clive Finkelstein. Each entity lists its attributes; prefix a key with
`PK` or `FK`. At each end of a relationship, the outer symbol is the minimum (a
circle for zero, a bar for one) and the inner symbol the maximum (a bar for one,
a crow's foot for many): `one`, `zero-or-one`, `one-or-many`, `zero-or-many` or
`many` (or `1`, `0..1`, `1..*`, `0..*`). `identifying: false` draws a
non-identifying relationship dashed.

````markdown
```diagram
type: er-diagram
title: "Ordering schema"
entities:
  - {id: customer, name: customer, attributes: ["PK customer_id", "email"]}
  - {id: order, name: order, attributes: ["PK order_id", "FK customer_id", "status"]}
  - {id: line, name: order_line, attributes: ["PK order_id", "PK line_no", "sku", "quantity"]}
relations:
  - {from: customer, to: order, from_cardinality: one, to_cardinality: zero-or-many, label: places}
  - {from: order, to: line, from_cardinality: one, to_cardinality: one-or-many, label: contains}
```
````

An entity lists attributes only. `validate` warns when an entity has no primary
key (`diagram_er_rule`).

## Lineage

Use `lineage` for where a datum comes from: `nodes` (files, data sets, reports, steps) and the
`edges` that feed them, read left to right from origin to use. `gap: true` on a node or an edge
marks a step automated lineage does not cover, drawn red and dashed and explained in the key
(`covered_label`, `gap_label`). Data moving between processes and trust boundaries is a
[`dataflow`](generic.md#data-flow); stages with controls are a [`pipeline`](generic.md#pipelines).

````markdown
```diagram
type: lineage
title: Where the margin error came from
alt: The billing provider's file feeds a spreadsheet that subtracts franchisee rebates, outside automated lineage, and the spreadsheet feeds the board pack together with the sales data product and the ledger.
nodes:
  - {id: billing, label: "Billing provider's file", text: "monthly → quarterly settlement"}
  - {id: sheet, label: Spreadsheet, text: subtracts franchisee rebates, gap: true}
  - {id: sales, label: Sales data product}
  - {id: ledger, label: Ledger}
  - {id: board, label: Board pack, text: franchise margin too high}
edges:
  - {from: billing, to: sheet}
  - {from: sheet, to: board, gap: true}
  - {from: sales, to: board}
  - {from: ledger, to: board}
```
````

## Star schemas

Use `star-schema` for a dimensional model: one `fact` with its `measures` and its `grain` (what
one row is) in the centre, and up to eight `dimensions` around it, each with optional
`attributes`. A schema with many tables and keys is an [`er-diagram`](#entity-relationship-diagrams).

````markdown
```diagram
type: star-schema
title: Measures in the centre, context around them
alt: A sales line fact with quantity, amount and margin, one row per line sold, joined to date, product, store, customer and promotion dimensions.
fact:
  label: sales line
  measures: [quantity, amount, margin]
  grain: one row per line sold
dimensions:
  - {label: Date}
  - {label: Product}
  - {label: Promotion}
  - {label: Store}
  - {label: Customer}
```
````
