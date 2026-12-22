# Diagram types

Every diagram type DiagramForge draws belongs to one **pack**: the types of one field, on one page,
each with when to use it and one complete example. The packs mostly have the same names as DocForge's
document packs, so a document and its diagrams come from the pack of the same name; the
`infographic` pack serves DocForge's `learning` documents (`DG-DEC-006`). A diagram's
YAML names only its `type`, never its pack, and type names are unique across packs.

`diagramforge types` lists the types pack by pack (`--pack <name>` for one pack, `--json` for tools).
Icon packs are a different thing: they hold vendor icons for cloud styles ([Icons](../guides/icons.md)).

| Pack | What it is for | Types |
| --- | --- | --- |
| [Generic](generic.md) | Diagrams of any field: interactions, processes, data flows, unit charts and mind maps. | [`sequence`](generic.md#sequence), [`swimlane`](generic.md#swimlanes), [`dataflow`](generic.md#data-flow), [`units`](generic.md#unit-charts), [`mindmap`](generic.md#mind-maps) |
| [Architecture](architecture.md) | Software, solution and enterprise architecture: C4, deployment, layers, capabilities, value streams, domains, structure, states and dependencies. | [`c4-context`](architecture.md#c4-context), [`c4-container`](architecture.md#c4-container), [`c4-component`](architecture.md#c4-component), [`deployment`](architecture.md#deployment), [`layered-view`](architecture.md#layered-views), [`capability-map`](architecture.md#capability-maps), [`value-stream`](architecture.md#value-streams), [`context-map`](architecture.md#context-maps), [`class-diagram`](architecture.md#class-diagrams), [`er-diagram`](architecture.md#entity-relationship-diagrams), [`state-machine`](architecture.md#state-machines), [`module-dependencies`](architecture.md#module-dependencies) |
| [Security](security.md) | Security architecture, delivery and operations: attack trees, coverage of controls or detections, and incident timelines. | [`attack-tree`](security.md#attack-trees), [`coverage-matrix`](security.md#coverage-matrices), [`incident-timeline`](security.md#incident-timelines) |
| [Infographic](infographic.md) | A few items to read at a glance: steps, a cycle, options side by side, a pyramid of levels, a timeline and key figures. | [`steps`](infographic.md#steps), [`cycle`](infographic.md#cycles), [`compare`](infographic.md#comparisons), [`pyramid`](infographic.md#pyramids), [`timeline`](infographic.md#timelines), [`stats`](infographic.md#key-figures) |
