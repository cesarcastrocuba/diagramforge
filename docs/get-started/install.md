# Install

DiagramForge is a Python package installed from Git at a released commit. The core draws SVG,
draw.io, Mermaid and PlantUML with nothing else; extras add Word, PowerPoint, PDF, PNG and
pictures.

## From a release

Pin a released commit, with the extras you need:

```bash
pip install "diagramforge[docx,pptx,pdf] @ git+https://github.com/cesarcastrocuba/diagramforge@<40-hex commit>"  # vX.Y.Z
```

The [Releases](../project/releases.qmd) page lists every version with its commit. Callers pin a
released commit, never a branch.

## Extras

| Extra | Adds |
| --- | --- |
| (none) | YAML model, validation, layout, routing, SVG, draw.io, Mermaid and PlantUML |
| `docx`, `pptx` | Native Word and PowerPoint shapes |
| `pdf` | PDF and PNG exports and previews (WeasyPrint, pypdf; needs Pango and Cairo) |
| `vision` | Redrawing a diagram from a picture (OpenCV) |
| `all` | `docx`, `pptx` and `pdf` |

A PNG also needs `pdftoppm` (Poppler); book figures need Graphviz.

## Check the installation

```bash
diagramforge --version
diagramforge types
```

`python -m diagramforge` is the same command. To work on DiagramForge itself, see
[Contributing](../../CONTRIBUTING.md).
