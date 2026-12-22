# Troubleshooting

The messages you are most likely to meet, what they mean and what to do.

## `diagram_syntax: ... unknown field`

A key is misspelt or does not belong to this type. The message names the field and, when it can,
the right one: `unknown field 'elements.0.labels' (did you mean 'label'?)`. Fix the key and run
`diagramforge check` again. [Writing a diagram](../concepts/writing.md) lists the fields.

## `diagram_overlap` or `diagram_line_crosses_element`

Two elements share a grid cell, or a line runs through a box. Move one element with `at`, or remove
every `at` and let the automatic layout place them ([Layout and routing](../concepts/layout.md)).
[Quality report and checks](../guides/quality.md) lists every rule.

## An icon is not synced

`icon 'azure/aks' is not synced; run diagramforge icons sync azure`. Vendor icons are downloaded
once into the icon cache after you accept the vendor's terms:

```text
diagramforge icons status
diagramforge icons sync azure --accept-terms
```

Without network access, sync from a local copy of the vendor archive with `--source`. The cache is
`$DIAGRAMFORGE_ICON_DIR`, else `$XDG_CACHE_HOME/diagramforge/icons` or
`~/.cache/diagramforge/icons` ([Icons](../guides/icons.md)).

## `WeasyPrint is missing` or `pdftoppm is missing`

PDF and PNG need the `pdf` extra (WeasyPrint and pypdf, which need the Pango and Cairo system
libraries), and PNG also needs `pdftoppm` from Poppler. On Debian or Ubuntu:

```text
sudo apt-get install libpango-1.0-0 libpangocairo-1.0-0 libcairo2 poppler-utils
```

SVG, draw.io and Mermaid need none of them.

## A Word or PowerPoint export fails to import

Install the `docx` or `pptx` extra (`python-docx`, `python-pptx`).

## Book figures: `dot` not found

`diagramforge graphviz` renders with Graphviz. `diagramforge graphviz --check` verifies the
manifest without it ([Book figures](../guides/book-figures.md)).

## Still stuck

[Report an issue](https://github.com/cesarcastrocuba/diagramforge/issues) with the YAML and the
output of `diagramforge check --json`.
