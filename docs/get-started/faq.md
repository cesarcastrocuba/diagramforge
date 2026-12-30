# FAQ

Short answers about DiagramForge, each with the page that has the long one.

## Starting out

### Do I need DocForge to draw a diagram?

No. The `diagramforge` command draws and checks a YAML file on its own, with its packaged look.
DocForge adds what only a document knows: where the figure goes, its caption, landscape pages and
the slide rules ([Diagrams in documents](../guides/in-documents.md)).

### Which type should I use?

[Packs](../packs/index.qmd) lists the 45 types by pack, each with what it is for, and
[Which type to use](../guides/which-type.md) settles the close calls by the question a figure answers. Each
type's page has a complete example; [Samples](../examples/samples.qmd) shows every type drawn.

### Where do I set the position of each box?

With `at: [row, column]` on each element, or not at all: without `at` DiagramForge places the
elements itself. `diagramforge layout` prints the YAML with every computed `at`, and
`--suggest --write` adds only the missing ones to your file ([Layout and routing](../concepts/layout.md)).

## Bringing diagrams in

### Can I bring a diagram from Mermaid, D2, draw.io or PlantUML?

Yes: `diagramforge import` writes it as YAML ready to review. A picture without a source can be
read as a draft with `--recognise` ([Import a diagram](../guides/import.md)).

### Why do the cloud examples show generic boxes?

The AWS, Azure, Google Cloud and Kubernetes icons are not shipped: each pack is downloaded once,
after accepting the vendor's terms, with `diagramforge icons sync <pack> --accept-terms`. Until
then the diagram draws with the generic style ([Icons](../guides/icons.md)).

## Releases

### Does a published diagram change when DiagramForge changes?

A diagram is redrawn from its YAML, so a new release can change how it looks. A change to a golden
SVG changes every published diagram of that kind and is named in the
[Changelog](../project/changelog.qmd). Callers pin a released commit and choose when to move.
