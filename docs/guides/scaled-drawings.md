# Drawings to scale

Every other diagram here is laid out for you. Some drawings are the opposite: a program has
calculated where each thing is, and the drawing must show it there. `diagramforge.scaled` draws
those: a beam as in a textbook, with its supports, loads, dimensions and diagrams on one scale, and
elements in plan. The same marks give an SVG for a page and rows of text for a terminal
(`DG-DEC-011`).

It is a Python API: there is no YAML type and no command, because the numbers come from a program.
It loads only the standard library, so it can sit in the core of one.

## What the caller gives

- **Positions and values**, already calculated, in any one unit.
- **Every text and number as it must be read**, in its own language, units and rounding.
  DiagramForge invents none.
- **Colours**, mark by mark; `Look` holds the ink, the font and the paper of the rest. The packaged
  tokens are not used.

## A beam

```python
from diagramforge import scaled

x = tuple(step / 2 for step in range(21))
moment = scaled.Curve("total", x, tuple(50 * at * (10 - at) for at in x))

beam = scaled.Beam(
    length=10.0,
    title="Loading",
    supports=(
        scaled.Support(0.0, scaled.SupportKind.PIN, "pin"),
        scaled.Support(10.0, scaled.SupportKind.ROLLER, "roller"),
    ),
    distributed=(scaled.DistributedLoad(0.0, 10.0, label="100 lb/ft"),),
    points=(scaled.PointLoad(4.0, color="#0072B2", label="P1"),),
    dimensions=(scaled.Dimension(0.0, 10.0, "10 ft"),),
    plots=(
        scaled.Plot("Moment (lb-ft)", (moment,), describe=lambda v, at, curve: f"{v:,.0f} at {at:g} ft"),
    ),
)
svg = scaled.beam_svg(beam)
```

| Mark | What it draws |
| --- | --- |
| `Support` | `PIN`, `ROLLER` or `FIXED`, with the text under it; `FREE` draws only its text |
| `DistributedLoad` | A band of arrows between two positions; `up=True` turns them |
| `PointLoad` | One bold arrow: down from its label, or `up=True` from below the beam |
| `Dimension` | A dimension line; `row=0` is the nearest to the beam, such as the spans, and `row=1` the total |
| `Plot` | A diagram of one or more `Curve`s, with a key; `describe` writes the label of its largest and smallest value, and `downward_positive` turns it |

Diagrams with the same curves share one key. The same beam gives the same bytes on every machine.

## The same beam in a terminal

```python
look = scaled.TextLook(beam="bold", axis="grey50", leading="cyan", behind="grey50")
rows = [
    *scaled.beam_rows(beam, 80, look),
    *scaled.plot_rows(beam.plots[0], 80, 6, look),
]
```

`beam_rows` returns five rows: the labels of the point loads, the arrows, the beam, the supports and
the dimensions. `plot_rows` draws a diagram with braille dots, two across and four down in each
character. A row is a tuple of `(text, style)` runs. A style is any string the terminal library
knows, and in a figure for a terminal the marks carry styles in the place of colours:

```python
from rich.text import Text

print(*(Text.assemble(*row) for row in rows), sep="\n")
```

A row has few characters, so a label with no room is left out whole, never cut.

## Elements in plan

```python
marks = [
    scaled.PlanMark("B1", (0.0, 0.0), (20.0, 0.0), style="bold", tag_style="reverse"),
    scaled.PlanMark("B2", (0.0, 30.0), (20.0, 30.0)),
    scaled.PlanMark("P1", (20.0, 15.0)),   # no end: a point
]
rows = scaled.plan_rows(marks, low=(0.0, 0.0), high=(20.0, 30.0), width=60, height=16)
```

One scale both ways, with `y` upward. The first marks matter most: they are drawn over the others
and choose the place of their tag first. It is approximate, to see where things are.

## Symbols of your own

`Canvas` has the marks the beam is made of (`line`, `polyline`, `polygon`, `text`, `boxed_text`,
`vertical_arrow`, `dimension`), `Axis` turns a value into a coordinate and `svg_document` joins the
groups. `DotCanvas` is the braille grid. A symbol that belongs to one product or office is drawn with
them in that product: this package holds the ones of a textbook.
