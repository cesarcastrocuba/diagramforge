# Diagram types

Every diagram type DiagramForge draws belongs to one **pack**: the types of one field, on one page,
each with when to use it and one complete example. The packs mostly have the same names as DocForge's
document packs, so a document and its diagrams come from the pack of the same name; the
`infographic` pack serves DocForge's `learning` documents (`DG-DEC-006`), and `infrastructure` and
`data` serve the cloud and data books and cases (`DG-DEC-012`). `deployment` and `er-diagram` moved
from `architecture` to those packs; their YAML is unchanged. A diagram's
YAML names only its `type`, never its pack, and type names are unique across packs.

`diagramforge types` lists the types pack by pack (`--pack <name>` for one pack, `--json` for tools).
Icon packs are a different thing: they hold vendor icons for cloud styles ([Icons](../guides/icons.md)).

| Pack | What it is for | Types |
| --- | --- | --- |
| [Generic](generic.md) | Diagrams of any field: interactions, processes, data flows, unit charts, mind maps, bars against a threshold, durations on a time axis, who does what, the causes of an effect, decisions and pipelines of stages. | [`sequence`](generic.md#sequence), [`swimlane`](generic.md#swimlanes), [`dataflow`](generic.md#data-flow), [`units`](generic.md#unit-charts), [`mindmap`](generic.md#mind-maps), [`bars`](generic.md#bar-charts), [`durations`](generic.md#durations), [`responsibility`](generic.md#responsibility-matrices), [`fishbone`](generic.md#fishbones), [`decision-tree`](generic.md#decision-trees), [`pipeline`](generic.md#pipelines) |
| [Architecture](architecture.md) | Software, solution and enterprise architecture: C4, layers, capabilities, value streams, domains, structure, states, dependencies, use cases and event flows. | [`c4-context`](architecture.md#c4-context), [`c4-container`](architecture.md#c4-container), [`c4-component`](architecture.md#c4-component), [`layered-view`](architecture.md#layered-views), [`capability-map`](architecture.md#capability-maps), [`value-stream`](architecture.md#value-streams), [`context-map`](architecture.md#context-maps), [`class-diagram`](architecture.md#class-diagrams), [`state-machine`](architecture.md#state-machines), [`module-dependencies`](architecture.md#module-dependencies), [`use-case`](architecture.md#use-case-diagrams), [`event-flow`](architecture.md#event-flows) |
| [Infrastructure](infrastructure.md) | Cloud, network and infrastructure: where software runs (with vendor icons and a current to target view), how networks connect and how accounts are organised. | [`deployment`](infrastructure.md#deployment), [`network-map`](infrastructure.md#network-maps), [`account-hierarchy`](infrastructure.md#account-hierarchies) |
| [Data](data.md) | Data architecture, engineering and governance: entities and their relationships, where a datum comes from, and a fact with its dimensions. | [`er-diagram`](data.md#entity-relationship-diagrams), [`lineage`](data.md#lineage), [`star-schema`](data.md#star-schemas) |
| [Security](security.md) | Security architecture, delivery and operations: attack trees, coverage of controls or detections, incident timelines and how an identity reaches a resource. | [`attack-tree`](security.md#attack-trees), [`coverage-matrix`](security.md#coverage-matrices), [`incident-timeline`](security.md#incident-timelines), [`iam-access`](security.md#iam-access-maps) |
| [Infographic](infographic.md) | A few items to read at a glance: steps, a cycle, options side by side, a pyramid of levels, a timeline, key figures, a funnel, stacked bands, before and after, a two by two grid, a radar and concentric rings. | [`steps`](infographic.md#steps), [`cycle`](infographic.md#cycles), [`compare`](infographic.md#comparisons), [`pyramid`](infographic.md#pyramids), [`timeline`](infographic.md#timelines), [`stats`](infographic.md#key-figures), [`funnel`](infographic.md#funnels), [`bands`](infographic.md#bands), [`before-after`](infographic.md#before-and-after), [`quadrant`](infographic.md#two-by-two-grids), [`radar`](infographic.md#radars), [`rings`](infographic.md#rings) |
