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
```

The file is a Graphviz source (`.dot`, drawn in the book's house style, `--style` to choose) or an
SVG. A plan is a list of steps separated by `|`, each a list of part names separated by spaces;
the first step is 1.

## Which parts a drawing has

- **Graphviz SVG** (the books' figures): every node, edge and cluster, named by its title: the
  node's name, `a->b` (or `a--b`) for an edge, `cluster_x` for a cluster.
- **DiagramForge SVG** drawn with stable ids: every group that carries `data-df-id` and
  `data-df-kind` (`node`, `edge` or `group`).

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
```
