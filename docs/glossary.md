# Glossary

**Boundary**
: A frame drawn around elements that belong together, such as a software system around its
containers. Boundaries can nest.

**Diagram block**
: A fenced code block marked `diagram` in a Markdown file. DiagramForge reads each one as a diagram.

**Element**
: One box, person, store or node of a diagram, with an `id`, a `kind` and a `label`.

**Golden SVG**
: A reviewed SVG file in the tests that a drawing must equal byte for byte. A change to one changes
every published diagram of that kind.

**Grid**
: The rows and columns elements sit on, given by `at: [row, column]`, zero-based. Empty rows and
columns are removed before placing.

**Host**
: The program that draws a diagram and gives it its look (design tokens) and PDF properties,
through `diagramforge.host`. Without one, DiagramForge uses its packaged look.

**Icon pack**
: A vendor's set of icons (AWS, Azure, Google Cloud, Kubernetes), downloaded after accepting its
terms and never committed. Not to be confused with a diagram pack.

**Key (legend)**
: The table under a diagram that explains each element style and line kind it uses.

**Pack**
: A group of diagram types of one field: `generic`, `architecture`, `security` and `infographic`.
A diagram's YAML names only its type, never its pack.

**Pill**
: A small rounded label on a line, such as the technology of a relation.

**Relation**
: A line between two elements, with a label and, optionally, a technology.

**Scene**
: A diagram laid out once: boxes, frames, lines, labels and the key, in points. Every output
format draws the same scene.

**Style**
: The look of a diagram: `classic` (filled boxes), `outline` (white shapes with a coloured
outline) or a cloud style with vendor icons.

**Type**
: What a diagram is, such as `c4-container`, `sequence` or `attack-tree`. It decides the fields
the YAML may have and how it is drawn.
