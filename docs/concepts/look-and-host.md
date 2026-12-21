# Look and the host

A diagram's look (colours, fonts, the style of each type) and the properties of its PDF come from
the program that draws it, its **host**. DiagramForge imports no forge: a forge such as DocForge
hands it its design tokens through `diagramforge.host`, so a document's brand reaches its
diagrams. Without a host, DiagramForge uses its own packaged tokens, the look DocForge documents
had when the package moved here (`DG-DEC-001`).

## Where the look comes from

`diagramforge.host` is the one module through which every other module asks for a token or a PDF
property; `tests/test_host_boundary.py` keeps it that way. A host answers five questions, the
fields of `host.Host`:

| Field | What it gives |
| --- | --- |
| `current_tokens` | The active token set, such as one document's brand |
| `load_tokens` | The default token set, or the default with a brand patch |
| `builtin_data` | The key palette as plain data, before any platform look |
| `platform_data` | The default tokens with the platform look applied |
| `finalize_pdf` | Honest, reproducible PDF properties (no tool name, a fixed date) |

Standalone, the answers are the packaged `tokens/platform.json` over `tokens/builtin.json`, and PDF
properties written with `pypdf`.

## Giving DiagramForge a host

The first of these that applies wins:

1. `with host.use_host(...)` for one block (one request, one test, one document's brand);
2. `host.set_host(...)` for the whole process (`None` goes back to the standalone answers);
3. an installed distribution that declares an entry point in the `diagramforge.host` group, naming
   a function that returns a `Host`. It is looked up once, the first time a token is needed.

```python
from diagramforge import host

host.set_host(host.Host(current_tokens=..., load_tokens=..., builtin_data=...,
                        platform_data=..., finalize_pdf=...))
```

```toml
[project.entry-points."diagramforge.host"]
docforge = "docforge.design.diagram_host:host"   # a function that returns a Host
```

Two installed entry points are an error: the caller must choose one with `set_host`.

## Themes

`style: classic` (the default) keeps the filled C4 boxes with white text.
`style: outline` draws white shapes with a coloured 2 pt outline and the text in
that colour, following the newer C4 examples. A draft can set
`diagram_style: outline` in its front matter to apply the theme to every diagram;
a diagram's own `style` wins over it.

```yaml
type: c4-container
style: outline
elements:
  - {id: api, kind: container, label: Payments API, technology: Java, at: [0, 0]}
```

| Kind | Stroke and text |
| --- | --- |
| person | `#2E7D32` |
| software system (internal) | `#1565C0` |
| container, database, queue, container shapes | `#1565C0` |
| component | `#1E88E5` |
| external system, external person | `#B71C1C` |
| deployment node frame | `#424242`, solid |
| boundary frame | `#1565C0`, dashed, label in the same colour |
| relation lines | `#424242`, dashed, arrow filled; a `bidirectional` relation keeps a head at each end |

The fill is white, the outline is 2 pt for elements and 1.25 pt for frames, and
the name, type line and description all take the outline colour. Sequence,
swimlane and data flow diagrams honour the theme too: participants and steps are
outlined, data flow processes stay outlined circles, and a trust boundary stays
red and dashed. A two-headed `bidirectional` relation stays two-headed on its
dashed graphite line, and its legend entry is `Bidirectional relationship`. The
legend draws its swatches with the same style. Shape and border style still
distinguish every kind in black-and-white print.

An unknown `style` value is a `diagram_syntax` problem that names the allowed
values, and an unknown `diagram_style` front-matter value is a front-matter
error with the same message.
