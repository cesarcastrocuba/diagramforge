# Step-by-step reveal

A video or a slide shows a figure a part at a time, as the narration names each part.
`diagramforge.reveal` knows the structure of the drawing; the caller knows the time. It reads the
parts of an SVG, gives each one a step from a short plan and writes the step on the part as
`data-df-step`. Nothing here animates, so the same staged SVG serves a video, a slide or a web
page. MediaForge uses it for its chapter videos.

## The command

```text
diagramforge reveal assets/diagrams/src/ch03-add-loop.dot                  # list the parts
diagramforge reveal assets/diagrams/src/ch03-add-loop.dot --plan "d | s | i | v adr" -o staged.svg
diagramforge reveal payments.yaml --plan "shopper | api | db merchant" -o staged.svg
diagramforge reveal case.md --block 2                                       # a Markdown file's 2nd diagram
```

The file is one of:

- a Graphviz source (`.dot`), drawn in the book's house style (`--style` to choose);
- a DiagramForge diagram (`.yaml`, or a fenced `diagram` block of a Markdown file, chosen with
  `--block` when there are several), drawn with stable ids (`--style` as the YAML's own `style`,
  `--prefix` to start every id, so two drawings on one page stay apart);
- an SVG, read as it is.

A plan is a list of steps separated by `|`, each a list of part names separated by spaces; the
first step is 1.

To draw a diagram with stable ids without staging it, for a page that reveals it itself:

```text
diagramforge render payments.yaml --to svg --ids --prefix pay-
```

Without `--ids` the SVG is byte for byte what it was, so a published diagram does not change.

## Which parts a drawing has

- **Graphviz SVG** (the books' figures): every node, edge and cluster, named by its title: the
  node's name, `a->b` (or `a--b`) for an edge, `cluster_x` for a cluster.
- **DiagramForge diagram** drawn with stable ids: every element, named by its `id`; every
  relation, named `from->to` (parallel relations share the name and appear together; a sequence
  message without ends is `line-<n>`); every boundary, named by its `id` (listed as `cluster`).

In the SVG each part is a group: `<g id="<prefix>node-<id>" class="df-node" data-df-kind="node"
data-df-id="<id>" data-df-type="<kind>">`, `df-edge` with `data-df-source` and `data-df-target`,
and `df-group`. A person's head and an element's icon are inside the element's group. Labels drawn
above every shape (a relation's label, pill or marker, a boundary's title, a fragment's operator
tag) keep their place in the drawing and name their part with `data-df-for`; the staged SVG gives
them their part's step, so a label never shows before what it labels. The legend, the key and the
caption are not parts: they are there from the start.

## Parts the plan does not name

- an edge appears with the later of its two ends, so a line never points at nothing;
- a cluster or group appears with the first node drawn inside it;
- any other part is there from the start (step 0).

An unknown name is an error that lists the names the drawing has.

## From Python

```python
from diagramforge import reveal

found = reveal.parts(svg)                       # the parts and their names
staged = reveal.stage(svg, [["d"], ["s"], ["i"], ["v", "adr"]])

svg = reveal.diagram_svg(yaml_source, prefix="pay-")   # a DiagramForge diagram with stable ids
staged = reveal.stage(svg, [["shopper"], ["api"], ["db", "merchant"]])
```

`diagram_svg` is `scene_to_svg(build_scene(parse_diagram(source)), ids=prefix)`; a caller that
already has a scene passes `ids` itself.
