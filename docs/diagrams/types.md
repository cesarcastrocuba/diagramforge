# Diagram types

Every diagram type DiagramForge draws belongs to one **pack**: the types of one field, on one page,
each with when to use it and one complete example. The packs mostly have the same names as DocForge's
document packs, so a document and its diagrams come from the pack of the same name; the
`infographic` pack serves DocForge's `learning` documents (`DG-DEC-006`). A diagram's
YAML names only its `type`, never its pack, and type names are unique across packs.

`diagramforge types` lists the types pack by pack (`--pack <name>` for one pack, `--json` for tools).
Icon packs are a different thing: they hold vendor icons for cloud styles ([Icons](icons.md)).

| Pack | What it is for | Types |
| --- | --- | --- |
| [Generic](pack-generic.md) | Diagrams of any field: interactions, processes, data flows, unit charts and mind maps. | [`sequence`](pack-generic.md#sequence), [`swimlane`](pack-generic.md#swimlanes), [`dataflow`](pack-generic.md#data-flow), [`units`](pack-generic.md#unit-charts), [`mindmap`](pack-generic.md#mind-maps) |
| [Architecture](pack-architecture.md) | Software, solution and enterprise architecture: C4, deployment, layers, capabilities, value streams, domains, structure, states and dependencies. | [`c4-context`](pack-architecture.md#c4-context), [`c4-container`](pack-architecture.md#c4-container), [`c4-component`](pack-architecture.md#c4-component), [`deployment`](pack-architecture.md#deployment), [`layered-view`](pack-architecture.md#layered-views), [`capability-map`](pack-architecture.md#capability-maps), [`value-stream`](pack-architecture.md#value-streams), [`context-map`](pack-architecture.md#context-maps), [`class-diagram`](pack-architecture.md#class-diagrams), [`er-diagram`](pack-architecture.md#entity-relationship-diagrams), [`state-machine`](pack-architecture.md#state-machines), [`module-dependencies`](pack-architecture.md#module-dependencies) |
| [Security](pack-security.md) | Security architecture, delivery and operations: attack trees, coverage of controls or detections, and incident timelines. | [`attack-tree`](pack-security.md#attack-trees), [`coverage-matrix`](pack-security.md#coverage-matrices), [`incident-timeline`](pack-security.md#incident-timelines) |
| [Infographic](pack-infographic.md) | A few items to read at a glance: steps, a cycle, options side by side, a pyramid of levels, a timeline and key figures. | [`steps`](pack-infographic.md#steps), [`cycle`](pack-infographic.md#cycles), [`compare`](pack-infographic.md#comparisons), [`pyramid`](pack-infographic.md#pyramids), [`timeline`](pack-infographic.md#timelines), [`stats`](pack-infographic.md#key-figures) |
