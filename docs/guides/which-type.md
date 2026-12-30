# Which type to use

Several types can draw things that look alike. Pick by the question the figure answers, not by
the boxes it holds. A new type exists only when no other type has its shape (`DG-DEC-012`).

## Things that move

| Question | Type | Pack |
| --- | --- | --- |
| How does data move between processes, stores and trust boundaries? (a threat model, CDC, observability) | [`dataflow`](../packs/generic.md#data-flow) | generic |
| Where does this datum come from, step by step, and which steps are not covered? | [`lineage`](../packs/data.md#lineage) | data |
| Which stages does it pass through, and what control stops a bad hand-off? (data zones, CI/CD, GitOps) | [`pipeline`](../packs/generic.md#pipelines) | generic |
| Who publishes, who consumes, and what happens when a message fails? | [`event-flow`](../packs/architecture.md#event-flows) | architecture |
| In which order do parties exchange messages? (OAuth, OIDC, a C4 dynamic view) | [`sequence`](../packs/generic.md#sequence) | generic |
| Who does which step of a process, and where are the decisions? | [`swimlane`](../packs/generic.md#swimlanes) | generic |
| How does an identity reach a resource, and what decides? | [`iam-access`](../packs/security.md#iam-access-maps) | security |

## Grids and matrices

| Question | Type | Pack |
| --- | --- | --- |
| Where do a few items fall on two axes, in four moves? | [`quadrant`](../packs/infographic.md#two-by-two-grids) | infographic |
| Who is responsible, accountable, consulted or informed? Who runs each layer? | [`responsibility`](../packs/generic.md#responsibility-matrices) | generic |
| Which controls or detections cover which threats or techniques? | [`coverage-matrix`](../packs/security.md#coverage-matrices) | security |
| Options side by side, with when to use each | [`compare`](../packs/infographic.md#comparisons) | infographic |

## Amounts and time

| Question | Type | Pack |
| --- | --- | --- |
| Which values pass a threshold, or how far is each from its target? | [`bars`](../packs/generic.md#bar-charts) | generic |
| How many of what at each step of a handover? | [`units`](../packs/generic.md#unit-charts) | generic |
| How long does each phase take, what depends on what, which milestones? (Gantt, roadmap by quarter) | [`durations`](../packs/generic.md#durations) | generic |
| Dated events in order | [`timeline`](../packs/infographic.md#timelines), or [`incident-timeline`](../packs/security.md#incident-timelines) for an incident | infographic, security |
| How does a population narrow stage by stage? | [`funnel`](../packs/infographic.md#funnels) | infographic |
| How do several series compare on the same axes? | [`radar`](../packs/infographic.md#radars) | infographic |

## Structure

| Question | Type | Pack |
| --- | --- | --- |
| How is a cloud estate organised in accounts, and which policies apply? | [`account-hierarchy`](../packs/infrastructure.md#account-hierarchies) | infrastructure |
| How do a hub, its spokes and outside networks connect? | [`network-map`](../packs/infrastructure.md#network-maps) | infrastructure |
| Where does the software run, now and after a migration? (Kubernetes, HA and DR) | [`deployment`](../packs/infrastructure.md#deployment) | infrastructure |
| Which tables and keys, and how are they related? | [`er-diagram`](../packs/data.md#entity-relationship-diagrams) | data |
| Which measures, and around them which context? | [`star-schema`](../packs/data.md#star-schemas) | data |
| Which choice follows from which answers? | [`decision-tree`](../packs/generic.md#decision-trees) | generic |
| How can an attacker reach a goal? | [`attack-tree`](../packs/security.md#attack-trees) | security |
| What causes one effect? | [`fishbone`](../packs/generic.md#fishbones) | generic |
| Layers that depend inward, or levels that build on each other | [`rings`](../packs/infographic.md#rings), [`pyramid`](../packs/infographic.md#pyramids), [`bands`](../packs/infographic.md#bands) | infographic |
| Who uses the system for what? | [`use-case`](../packs/architecture.md#use-case-diagrams) | architecture |

## Drawn with existing types

Some diagrams need no type of their own: trust boundaries, change data capture and observability
are a `dataflow`; OAuth, OIDC and a C4 dynamic view are a `sequence`; Kubernetes topology and
high availability are a `deployment`; a data lifecycle is a `state-machine` or a `cycle`; a
NoSQL model is an `er-diagram` or a `class-diagram`. The five views of Kruchten's 4+1 model are
listed on the [architecture pack](../packs/architecture.md#the-41-view-model) page.
