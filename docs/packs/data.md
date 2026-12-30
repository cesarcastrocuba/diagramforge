# Data pack

The diagram types of data architecture, engineering and governance. `er-diagram` was in the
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
