# Architecture pack

The diagram types of software, solution and enterprise architecture: C4, layers, capabilities, value streams, domains, classes, states, module dependencies, use cases and event flows. Two types moved to packs of their own field, with their YAML unchanged: `deployment` and the cloud styles to the [infrastructure pack](infrastructure.md#deployment), `er-diagram` to the [data pack](data.md#entity-relationship-diagrams). See [Diagram types](types.md) for every pack. On the documentation site each example is drawn above its YAML.

## C4 context

Use a `c4-context` diagram to show a software system in its environment: the
people who use it and the external systems it exchanges data with. It leaves out
internal containers and implementation details, so stakeholders can agree on
scope and system boundaries before design begins.

```yaml
type: c4-context
title: "Library loans"
alt: "Members borrow through the loans system, which sends reminders through an email service."
elements:
  - {id: member, kind: person, label: "Member", description: "Borrows books", at: [0, 0]}
  - {id: loans, kind: system, label: "Loans system", description: "Records loans and returns", at: [0, 1]}
  - {id: mail, kind: system, external: true, label: "Email service", description: "Sends reminders", at: [0, 2]}
relations:
  - {from: member, to: loans, label: "Borrows and returns", technology: "HTTPS"}
  - {from: loans, to: mail, label: "Sends reminders", technology: "SMTP"}
```

## C4 container

Use a `c4-container` diagram to zoom into one software system and show its
separately runnable or deployable units: web applications, APIs, workers,
databases, and message queues. It shows how responsibilities are split across
processes and which protocols connect them.

```yaml
type: c4-container
title: "Loans system containers"
alt: "Inside the loans system, the web app calls the loans API, which stores loans in a database."
boundaries:
  - {id: loans, label: "Loans system", contains: [web, api, db]}
elements:
  - {id: member, kind: person, label: "Member", description: "Borrows books", at: [0, 0]}
  - {id: web, kind: container, label: "Web app", technology: "TypeScript", description: "Search and loans", at: [0, 1]}
  - {id: api, kind: container, label: "Loans API", technology: "Python", description: "Loan rules", at: [0, 2]}
  - {id: db, kind: database, label: "Loans database", technology: "PostgreSQL", description: "Loans and copies", at: [0, 3]}
relations:
  - {from: member, to: web, label: "Borrows", technology: "HTTPS"}
  - {from: web, to: api, label: "Sends loan requests", technology: "JSON"}
  - {from: api, to: db, label: "Reads and writes", technology: "SQL"}
```

## C4 component

`c4-component` uses the same syntax as `c4-container` and adds the `component`
kind. A component is drawn in a lighter blue (`#85BBF0`) with dark text and a
`[Component: <technology>]` type line. The boundary is usually the container
being decomposed. Grid and automatic layout both work.

```yaml
type: c4-component
title: Components of the payments API
elements:
  - {id: gateway, kind: component, label: HTTP gateway, technology: Spring MVC, description: Routes each request, at: [0, 0]}
  - {id: pricing, kind: component, label: Pricing engine, technology: Java, description: Prices every order payment, at: [0, 1]}
  - {id: db, kind: database, label: Transactions DB, technology: Azure SQL, at: [1, 1]}
boundaries:
  - {id: api, label: Payments API, contains: [gateway, pricing, db]}
relations:
  - {from: gateway, to: pricing, label: Passes each event to, technology: in-process}
  - {from: pricing, to: db, label: Reads and writes, technology: JDBC}
```

## The 4+1 view model

Kruchten's five views are all drawn with existing types; the physical view moves with
`deployment` to the [infrastructure pack](infrastructure.md).

| 4+1 view | Diagram types |
| --- | --- |
| Logical | `class-diagram`, `c4-component` (and `c4-container`) |
| Development | `module-dependencies`, `c4-container`, `c4-component` |
| Process | `sequence`, `state-machine`, `swimlane` |
| Physical | [`deployment`](infrastructure.md#deployment) |
| Scenarios (+1) | [`use-case`](#use-case-diagrams), `sequence` |

`sequence` and `swimlane` are in the [generic pack](generic.md#sequence).

## Layered views

A `layered-view` draws enterprise architecture elements in horizontal bands, one
per ArchiMate core layer, top to bottom: `strategy`, `business`, `application`,
`technology` and `physical` (*ArchiMate 3.2 Specification*, The Open Group,
chapter 3 and the layered viewpoint). Each element names its ArchiMate element
type in `kind`, which is written above its label. Each relation uses one of the
eleven ArchiMate relationships: `composition`, `aggregation`, `assignment`,
`realization`, `serving`, `access`, `influence`, `triggering`, `flow`,
`specialization` and `association`.

````markdown
```diagram
type: layered-view
title: "Order to delivery"
elements:
  - {id: proc, layer: business, kind: Business process, label: Fulfil order}
  - {id: oms, layer: application, kind: Application component, label: Order service}
  - {id: erp, layer: application, kind: Application component, label: Legacy ERP}
  - {id: k8s, layer: technology, kind: Node, label: Container platform}
relations:
  - {from: oms, to: proc, kind: serving}
  - {from: erp, to: proc, kind: serving}
  - {from: oms, to: erp, kind: flow, label: Orders}
  - {from: k8s, to: oms, kind: serving}
```
````

The layers use the usual ArchiMate tool colours (yellow business, blue
application, green technology); the specification itself fixes none. Realization,
access, influence and flow are dashed, and the key under the view names the
relationships used. Boxes are rectangles: the ArchiMate icons are not drawn, so
the element type is written instead. The layout is automatic: each lower layer is
ordered under the elements it serves, and lines meeting one box edge are spread
along it. `validate` reports an unknown element, an element related to itself
and a layer with more than six elements (`diagram_layered_rule`).

## Capability maps

A `capability-map` draws business capabilities as nested boxes, following the
BIZBOK Guide and TOGAF levels L1 to L3 and the ArchiMate nesting convention.
Level 1 capabilities are columns, level 2 capabilities are boxes inside a
column, and level 3 capabilities sit inside a level 2 box. Every capability
takes one colour of a five-step heat scale (CMMI maturity, strategic importance
or investment) and the key under the map shows the scale.

````markdown
```diagram
type: capability-map
title: "Northwind Retail Group"
heat_scale: maturity
capabilities:
  - {id: customer, name: Customer experience, level: 1, heat: 3}
  - {id: onboarding, name: Customer onboarding, level: 2, parent: customer, heat: 2}
  - {id: identity, name: Identity verification, level: 3, parent: onboarding, heat: 4}
```
````

The layout is automatic and deterministic; there are no `at` coordinates.
`heat` on each capability is 1 to 5, and `heat_scale` is `maturity`,
`importance` or `investment`. A child is exactly one level below its parent.
A capability that cannot be reached from a level 1 root is drawn in its own
column, and `validate` reports the reason. The `capability-map` document type
generates the diagram from `data.capabilities` at `<!-- capability-map -->` and
a definitions table at `<!-- capability-definitions -->`; see
[DocForge's capability-map type](https://github.com/cesarcastrocuba/docforge/blob/main/docs/packs/architecture/types/capability-map.md).

## Value streams

A `value-stream` draws the stages that create value for a stakeholder, left to
right, as the TOGAF Series Guide *Value Streams* and the BIZBOK Guide describe
them: the triggering stakeholder, the stages in order and the value item at the
end. The business capabilities that enable each stage hang below it, which is the
value stream to capability cross-mapping.

````markdown
```diagram
type: value-stream
title: "Acquire Product"
trigger: Customer
value_item: Product obtained as promised
stages:
  - {id: order, label: Place Order, stakeholder: Customer, capabilities: [Order Management, Payment Management]}
  - {id: fulfil, label: Fulfil Order, stakeholder: Store associate, capabilities: [Inventory Management]}
  - {id: deliver, label: Deliver Product, stakeholder: Carrier, capabilities: [Shipment Management]}
```
````

BIZBOK draws stages as chevrons; here a stage is a box and arrows give the order.
`trigger_heading` and `value_heading` translate the two end labels. `validate`
warns when the trigger or the value item is missing and when a stream has more
than eight stages (`diagram_value_stream_rule`). The `value-stream` document type
generates the diagram from its data at `<!-- value-stream-diagram -->`; see
[DocForge's value-stream type](https://github.com/cesarcastrocuba/docforge/blob/main/docs/packs/architecture/types/value-stream.md).

## Context maps

A `context-map` draws the bounded contexts of a domain and how their models
relate, in the notation of Domain-Driven Design (Eric Evans, *Domain-Driven
Design*, 2003, chapter 14). Each context is a box coloured by its subdomain type:
core, supporting or generic (Vaughn Vernon, *Implementing Domain-Driven Design*,
2013). Each relationship is a line from the upstream context to the downstream
one, labelled with the context-mapping pattern on each side.

````markdown
```diagram
type: context-map
title: "Checkout context map"
contexts:
  - {id: ordering, name: Ordering, kind: core, team: Checkout team}
  - {id: payments, name: Payments, kind: supporting, team: Payments team}
  - {id: identity, name: Identity, kind: generic}
relationships:
  - {upstream: payments, downstream: ordering, patterns: [open-host-service, published-language, anticorruption-layer]}
  - {upstream: identity, downstream: ordering, patterns: [conformist]}
```
````

`patterns` takes Evans's patterns or their abbreviations: `partnership` (P),
`shared-kernel` (SK), `customer-supplier` (C/S), `conformist` (CF),
`anticorruption-layer` (ACL), `open-host-service` (OHS), `published-language` (PL),
`separate-ways` (SW) and `big-ball-of-mud`. The line label puts the upstream tags
after `U:` (OHS, PL, Supplier) and the downstream tags after `D:` (ACL, CF,
Customer), such as `U: OHS, PL / D: ACL`; `label` replaces it. Partnership, shared
kernel and separate ways are symmetric and are drawn without an arrow.
`legacy: true` on a context dashes its lines. The layout is the C4 one: automatic,
or a grid with `layout: grid` and `at` on each context. `validate` reports an
unknown context, a context related to itself, a pair related twice and a
relationship that is both conformist and an anticorruption layer
(`diagram_context_map_rule`). The `domain-model` document type generates the
diagram from its data at `<!-- context-map -->`; see
[DocForge's domain-model type](https://github.com/cesarcastrocuba/docforge/blob/main/docs/packs/architecture/types/domain-model.md).

## Class diagrams

A `class-diagram` follows the UML 2.5.1 class notation (OMG, *Unified Modeling
Language* 2.5.1, clauses 9 and 11). Each class has a name compartment with an
optional «stereotype», an attribute compartment and an operation compartment;
write members as UML does, with their visibility (`+`, `-`, `#`, `~`). Each
relation has one `kind`: `association`, `directed-association` (open arrow),
`aggregation` (hollow diamond at the whole), `composition` (filled diamond at the
whole), `generalization` (hollow triangle at the parent), `realization` (dashed,
hollow triangle at the interface) or `dependency` (dashed, open arrow).
`from_multiplicity` and `to_multiplicity` are written at each end.

````markdown
```diagram
type: class-diagram
title: "Ordering module"
classes:
  - {id: order, name: Order, stereotype: aggregate root, attributes: ["- id: OrderId", "- status: OrderStatus"], operations: ["+ place(): void", "+ cancel(reason: String): void"], at: [0, 0]}
  - {id: line, name: OrderLine, attributes: ["- sku: Sku", "- quantity: int"], at: [0, 1]}
  - {id: repo, name: OrderRepository, stereotype: interface, operations: ["+ save(order: Order): void"], at: [1, 0]}
  - {id: sql, name: SqlOrderRepository, operations: ["+ save(order: Order): void"], at: [1, 1]}
relations:
  - {from: order, to: line, kind: composition, from_multiplicity: "1", to_multiplicity: "1..*", label: lines}
  - {from: sql, to: repo, kind: realization}
  - {from: repo, to: order, kind: dependency}
```
````

`inheritance`, `extends`, `implements` and `uses` are accepted as aliases. The
layout is a grid, automatic or placed with `at: [row, column]` on every class.
`validate` reports an unknown class, a class related to itself, a generalization
cycle and a multiplicity on a generalization or realization
(`diagram_class_rule`). Lines are straight, so it also warns when one passes
through a third box (`diagram_line_crosses_element`); place the boxes with `at`
to clear it.

## State machines

A `state-machine` follows the UML 2.5.1 behavior state machine notation (clause
14). A state is a rounded box with its name and its `entry`, `do` and `exit`
behaviours. `kind: initial` is a filled circle, `kind: final` a bull's eye and
`kind: choice` a diamond. A transition is labelled `trigger [guard] / effect` from
its `trigger`, `guard` and `effect`; a transition from a state to itself is drawn
as a loop on its top-right corner.

````markdown
```diagram
type: state-machine
title: "Order lifecycle"
states:
  - {id: start, kind: initial, at: [0, 0]}
  - {id: placed, label: Placed, entry: reserve stock, at: [0, 1]}
  - {id: pending, label: PAYMENT_PENDING, entry: request authorisation, at: [0, 2]}
  - {id: cancelled, label: Cancelled, entry: release stock, at: [1, 1]}
  - {id: check, kind: choice, at: [1, 2]}
  - {id: done, kind: final, at: [2, 1]}
  - {id: paid, label: Paid, at: [2, 2]}
transitions:
  - {from: start, to: placed}
  - {from: placed, to: pending, trigger: checkout}
  - {from: pending, to: pending, trigger: timeout, guard: retries < 3}
  - {from: pending, to: check, trigger: provider reply}
  - {from: check, to: paid, guard: authorised}
  - {from: check, to: cancelled, guard: else}
  - {from: placed, to: cancelled, trigger: cancel}
  - {from: paid, to: done}
  - {from: cancelled, to: done}
```
````

Composite states, regions, history and fork or join pseudostates are not drawn;
show a composite state's inside as a second diagram. `validate` reports more than
one initial pseudostate, a transition into an initial or out of a final state, a
trigger or guard on the initial transition and a choice with fewer than two ways
out (`diagram_state_machine_rule`). It warns about unguarded choice branches,
transitions that make a state non-deterministic, states that cannot be reached and
states with no way out. The grid and automatic layout are the C4 ones; place the
states with `at` when the automatic layout grows too tall.

## Module dependencies

A `module-dependencies` diagram shows which modules of one system use which
others: the uses relation of David Parnas and the module uses style of
*Documenting Software Architectures* (Clements et al., 2nd ed., 2010). An arrow
goes from the module that depends to the module it depends on; `weight` (for
example the number of imports) is written on it. Dependencies in a cycle are red.

````markdown
```diagram
type: module-dependencies
title: "Order service modules"
layers: [API, Domain, Infrastructure]
modules:
  - {id: api, label: HTTP API, layer: API}
  - {id: ordering, label: Ordering, layer: Domain}
  - {id: payment, label: Payment, layer: Domain}
  - {id: store, label: Persistence, layer: Infrastructure}
dependencies:
  - {from: api, to: ordering, weight: 6}
  - {from: ordering, to: payment, weight: 5}
  - {from: payment, to: ordering, weight: 2}
  - {from: ordering, to: store, weight: 7}
  - {from: payment, to: store, weight: 2}
```
````

`view: dsm` draws the same data as a dependency structure matrix (Sangal et al.,
OOPSLA 2005): modules are numbered in rows and columns in the same order, and a
mark in row A, column B means that A depends on B, with its weight when given.
`dsm_heading` translates the note above the matrix.

````markdown
```diagram
type: module-dependencies
view: dsm
title: "Order service modules, matrix"
modules:
  - {id: api, label: HTTP API}
  - {id: ordering, label: Ordering}
  - {id: payment, label: Payment}
  - {id: store, label: Persistence}
dependencies:
  - {from: api, to: ordering, weight: 6}
  - {from: ordering, to: payment, weight: 5}
  - {from: payment, to: ordering, weight: 2}
  - {from: ordering, to: store, weight: 7}
  - {from: payment, to: store, weight: 2}
```
````

`validate` reports an unknown module and a module that depends on itself, and
warns about each cycle, a repeated dependency and, when `layers` lists the layers
from top to bottom, a dependency from a lower layer to a higher one
(`diagram_dependency_rule`).

## Use case diagrams

Use a `use-case` diagram for who uses a system for what, the classic view of the scenarios (+1)
of the 4+1 model. It follows UML 2.5.1, clause 18: the `system` is a rectangle, each of its
`cases` an ellipse inside it, each of its `actors` a stick figure outside it (`side: left`, the
default, or `right`), and each entry of `links` joins an actor to a use case it takes part in.
`relations` between use cases are `include` (a dashed arrow from the base to the included case),
`extend` (from the extension to the base, with an optional `condition`) and `generalization` (a
hollow triangle at the parent); an actor's `parent` draws a generalization between actors. The
layout is automatic: use cases in the order written, in one column (two from seven on).

````markdown
```diagram
type: use-case
title: Who uses the order platform for what
alt: A shopper places, tracks and cancels orders; placing an order includes authorizing the payment, done with the payment provider.
system: Order platform
actors:
  - {id: shopper, label: Shopper}
  - {id: member, label: Loyalty member, parent: shopper}
  - {id: psp, label: Payment provider, side: right}
cases:
  - {id: place, label: Place order}
  - {id: track, label: Track order}
  - {id: cancel, label: Cancel order}
  - {id: points, label: Redeem points}
  - {id: pay, label: Authorize payment}
links:
  - {actor: shopper, case: place}
  - {actor: shopper, case: track}
  - {actor: shopper, case: cancel}
  - {actor: member, case: points}
  - {actor: psp, case: pay}
relations:
  - {from: place, to: pay, kind: include}
  - {from: points, to: place, kind: extend, condition: member pays with points}
```
````

`validate` reports an unknown actor or use case, a relation of a use case to itself, a condition
on anything but an extend, a cycle of generalizations and, as a warning, a use case with no actor
and no relation.

## Event flows

Use `event-flow` for who publishes and who consumes, and what happens when a message fails.
Each mark has its own meaning: a `topic` (publish-subscribe) shows the number of its
subscribers on its fan-out; a `queue` (point-to-point) is a square box with three bars;
consumers that share a `group` (competing consumers) sit in a dashed frame; a channel's `retry`
is a dotted orange path back to it, with its rule; its `dead_letter` is a red dashed box reached
by a red `failed` arrow (`when` renames it). Producers sit left, channels in the middle and
consumers right. Message order between two parties is a [`sequence`](generic.md#sequence).

````markdown
```diagram
type: event-flow
title: Topics, queues, retries and a dead-letter channel
alt: The order service publishes to a topic read by loyalty and analytics, and to a settlement queue read by two competing consumers that retry until retries are exhausted, then send the message to a dead-letter channel.
producers:
  - {id: orders, label: Producer, text: order service}
channels:
  - id: events
    label: "Topic: order events"
    kind: topic
    publishers: [orders]
    publish_label: publish
  - id: settlement
    label: "Queue: settlement"
    kind: queue
    publishers: [orders]
    retry: retry until retries are exhausted
    dead_letter: {label: Dead-letter channel, text: owner reviews}
consumers:
  - {id: loyalty, label: "Subscriber A: loyalty", channel: events}
  - {id: analytics, label: "Subscriber B: analytics", channel: events}
  - {id: c1, label: Competing consumer 1, channel: settlement, group: settlement}
  - {id: c2, label: Competing consumer 2, channel: settlement, group: settlement}
```
````
