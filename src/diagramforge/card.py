"""Reference cards and process cards: a book or a chapter on one page (DG-DEC-009).

Two types of the infographic pack, drawn straight to one SVG with a fixed layout, so the same
YAML always gives the same page and the page can go into a web page, a PDF (Typst draws SVG) and,
as a PNG, a Word file:

- ``reference-card``: a header, a table whose rows may carry an icon, side panels (a definition,
  key takeaways, when to use it) and a row of chips (the sections, each a link). The shape of a
  "cheat sheet" or reference card.
  Instead of a table, the main block may be a ``compare`` (two to four options side by side, each
  with its labelled fields: a decision and its trade-off), ``steps`` (a numbered path of steps,
  each with a title and a sentence) or ``levels`` (a pyramid of levels, each with its label and
  text), so a set of cards need not all look alike.
- ``process``: a header, phases down the left, each with its numbered steps as tiles (icon,
  label, link), side panels (the objectives or outcomes) and chips. The shape of a phased process
  map; a book card puts its chapter groups as phases and its chapters as steps.

``orientation`` is ``landscape`` (a screen, 1200 pt wide: the panels sit beside the table) or
``portrait`` (a book page, 640 pt wide: the panels go under it). ``scheme`` is ``light`` or
``dark``. Icons come from the ``concepts`` pack (Bootstrap Icons 1.13.1, MIT): an explicit name,
or ``auto`` to match the row's label against the pack's aliases. Text is wrapped with Inter's own
advance widths (``tokens/inter-metrics.json``), so every machine breaks lines the same way; the
caller supplies the words and DiagramForge invents none.
"""

from __future__ import annotations

from contextvars import ContextVar

import json
import math
import re
from functools import cache
from html import escape
from importlib.resources import files
from typing import Dict, List, Literal, Optional, Tuple

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from diagramforge.model import DiagramError, describe_validation_errors

CARD_TYPES = ("reference-card", "process")
MAIN_BLOCKS = ("table", "compare", "steps", "levels", "cycle", "timeline", "stats", "checklist", "case")
FONT_FAMILY = "Inter, 'Helvetica Neue', Arial, sans-serif"
WIDTHS = {"landscape": 1200.0, "portrait": 640.0}
MARGIN = 20.0
GAP = 14.0
RADIUS = 10.0
LEADING = 1.36

# Six hues (DesignForge's poster hues): a solid for light, a light one for dark.
HUES = (
    ("#0F766E", "#5EEAD4"),
    ("#B45309", "#FBBF24"),
    ("#6D28D9", "#C4B5FD"),
    ("#15803D", "#86EFAC"),
    ("#BE185D", "#F9A8D4"),
    ("#1D4ED8", "#93C5FD"),
)
SCHEMES = {
    "light": {
        "bg": "#FFFFFF", "ink": "#0F172A", "muted": "#475569", "line": "#E2E8F0", "panel": "#F8FAFC",
        "head": "#0F3D3A", "head_ink": "#FFFFFF", "chip": "#ECFDF5", "chip_ink": "#0F766E", "tint": "14",
    },
    "dark": {
        "bg": "#0B1220", "ink": "#E2E8F0", "muted": "#94A3B8", "line": "#1E293B", "panel": "#111A2E",
        "head": "#134E4A", "head_ink": "#F0FDFA", "chip": "#0F2A2A", "chip_ink": "#5EEAD4", "tint": "33",
    },
}
# Panel kinds: (icon, light header, dark header, bullet icon, bullet hue index)
PANELS = {
    "info": ("info-circle", "#0F766E", "#115E59", None, 0),
    "takeaways": ("bullseye", "#15803D", "#166534", "check-circle-fill", 3),
    "outcomes": ("bullseye", "#15803D", "#166534", "check-circle-fill", 3),
    "when": ("lightbulb", "#1D4ED8", "#1E3A8A", "arrow-right", 5),
    "steps": ("signpost-split", "#6D28D9", "#4C1D95", None, 2),
    "note": ("info-circle", "#1D4ED8", "#1E3A8A", "arrow-right", 5),
    "routes": ("signpost-split", "#6D28D9", "#4C1D95", None, 2),
    "key": ("bullseye", "#0065B3", "#0B3D6B", None, 5),
    "decisions": ("signpost-split", "#52606D", "#323F4B", None, 5),
    "pitfalls": ("exclamation-triangle", "#52606D", "#323F4B", None, 5),
    "checklist": ("check2-square", "#52606D", "#323F4B", None, 5),
    "results": ("graph-up-arrow", "#52606D", "#323F4B", None, 5),
    "links": ("link-45deg", "#52606D", "#323F4B", None, 5),
}
PanelKind = Literal["info", "takeaways", "outcomes", "when", "steps", "note", "routes",
                    "key", "decisions", "pitfalls", "checklist", "results", "links"]


class CardEntry(BaseModel):
    """One entry of a panel: a bold title, a sentence under it, short items (the options of a
    decision) and a note beside it (the section it comes from)."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(..., min_length=1, max_length=400)
    text: Optional[str] = Field(None, min_length=1, max_length=600)
    items: List[str] = Field(default_factory=list, max_length=6)
    note: Optional[str] = Field(None, min_length=1, max_length=40)
    link: Optional[str] = Field(None, min_length=1, max_length=2000)


class CardPanel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: PanelKind = "note"
    title: str = Field(..., min_length=1, max_length=80)
    text: Optional[str] = Field(None, min_length=1, max_length=1200)
    items: List[str] = Field(default_factory=list, max_length=10)
    # Two-column rows (a reader and where to start): the first cell bold, the second beside it.
    rows: List[List[str]] = Field(default_factory=list, max_length=16)
    entries: List[CardEntry] = Field(default_factory=list, max_length=12)
    # The book look (a full-page sheet): two half panels in a row sit side by side; the items of a
    # panel may run in two columns.
    half: bool = False
    columns: int = Field(1, ge=1, le=2)
    link: Optional[str] = Field(None, min_length=1, max_length=2000)


class CardRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cells: List[str] = Field(..., min_length=1, max_length=4)
    icon: Optional[str] = Field(None, min_length=1, max_length=80)
    link: Optional[str] = Field(None, min_length=1, max_length=2000)


class CardTable(BaseModel):
    model_config = ConfigDict(extra="forbid")

    caption: Optional[str] = Field(None, max_length=200)
    columns: List[str] = Field(..., min_length=1, max_length=4)
    rows: List[CardRow] = Field(..., min_length=1, max_length=16)


class CardField(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=60)
    text: str = Field(..., min_length=1, max_length=600)


class CardOption(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(..., min_length=1, max_length=160)
    icon: Optional[str] = Field(None, min_length=1, max_length=80)
    fields: List[CardField] = Field(..., min_length=1, max_length=4)


class CardCompare(BaseModel):
    """Options side by side: a decision (the caption) and what each option means."""

    model_config = ConfigDict(extra="forbid")

    caption: Optional[str] = Field(None, max_length=300)
    options: List[CardOption] = Field(..., min_length=2, max_length=4)


class CardStep(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(..., min_length=1, max_length=160)
    number: Optional[str] = Field(None, min_length=1, max_length=8)
    text: Optional[str] = Field(None, max_length=600)
    link: Optional[str] = Field(None, min_length=1, max_length=2000)


class CardSteps(BaseModel):
    """A numbered path: each step on a rail with its title and a sentence."""

    model_config = ConfigDict(extra="forbid")

    caption: Optional[str] = Field(None, max_length=300)
    items: List[CardStep] = Field(..., min_length=2, max_length=10)


class CardLevel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=160)
    text: Optional[str] = Field(None, max_length=600)
    note: Optional[str] = Field(None, max_length=600)


class CardLevels(BaseModel):
    """A pyramid: the first level is the top (the narrowest), the last the base."""

    model_config = ConfigDict(extra="forbid")

    caption: Optional[str] = Field(None, max_length=300)
    items: List[CardLevel] = Field(..., min_length=2, max_length=7)


class CardCycle(BaseModel):
    """A loop: two to eight statements around a ring, with an optional label in its centre."""

    model_config = ConfigDict(extra="forbid")

    caption: Optional[str] = Field(None, max_length=300)
    centre: Optional[str] = Field(None, max_length=60)
    items: List[str] = Field(..., min_length=2, max_length=8)


class CardMoment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    when: str = Field(..., min_length=1, max_length=60)
    title: Optional[str] = Field(None, max_length=160)
    text: Optional[str] = Field(None, max_length=600)


class CardTimeline(BaseModel):
    """Moments in order on a line (a time, a phase or a step each)."""

    model_config = ConfigDict(extra="forbid")

    caption: Optional[str] = Field(None, max_length=300)
    items: List[CardMoment] = Field(..., min_length=2, max_length=12)


class CardFigure(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: str = Field(..., min_length=1, max_length=24)
    label: str = Field(..., min_length=1, max_length=160)
    note: Optional[str] = Field(None, max_length=400)


class CardStats(BaseModel):
    """A band of figures: each a value, what it measures and a note."""

    model_config = ConfigDict(extra="forbid")

    caption: Optional[str] = Field(None, max_length=300)
    measure: Optional[str] = Field(None, max_length=120)  # what every value is, such as "Budget at p99"
    items: List[CardFigure] = Field(..., min_length=2, max_length=8)


class CardChecklist(BaseModel):
    """Questions to tick, such as a review checklist."""

    model_config = ConfigDict(extra="forbid")

    caption: Optional[str] = Field(None, max_length=300)
    items: List[str] = Field(..., min_length=2, max_length=12)


class CardPart(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=60)
    text: str = Field(..., min_length=1, max_length=600)


class CardCase(BaseModel):
    """A worked example told in its parts (context, alternatives, outcome, measures, what failed)."""

    model_config = ConfigDict(extra="forbid")

    caption: Optional[str] = Field(None, max_length=300)
    items: List[CardPart] = Field(..., min_length=2, max_length=6)


class CardChip(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(..., min_length=1, max_length=120)
    link: Optional[str] = Field(None, min_length=1, max_length=2000)


class ProcessStep(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=120)
    number: Optional[str] = Field(None, min_length=1, max_length=4)
    icon: Optional[str] = Field(None, min_length=1, max_length=80)
    link: Optional[str] = Field(None, min_length=1, max_length=2000)


class ProcessPhase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=120)
    range: Optional[str] = Field(None, max_length=60)
    text: Optional[str] = Field(None, max_length=600)
    steps: List[ProcessStep] = Field(..., min_length=1, max_length=12)


class CardDiagram(BaseModel):
    """A ``reference-card`` or a ``process`` card."""

    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    type: Literal["reference-card", "process"]
    alt: Optional[str] = Field(None, min_length=1, max_length=1000)
    eyebrow: Optional[str] = Field(None, max_length=160)
    title: str = Field(..., min_length=1, max_length=160)
    subtitle: Optional[str] = Field(None, max_length=400)
    icon: Optional[str] = Field(None, max_length=80)
    orientation: Literal["landscape", "portrait"] = "landscape"
    # ``book``: the sober look of a book's figures (grey, one blue key box) and the panels as the
    # sections of a full page (card_sheet); ``classic``: the coloured card.
    look: Literal["classic", "book"] = "classic"
    # A wider page than the orientation's own, for a card that would otherwise be too tall to print
    # at the full text width (a book's process card): the layout stays the orientation's.
    width: Optional[float] = Field(None, ge=480, le=1200)
    table: Optional[CardTable] = None
    compare: Optional[CardCompare] = None
    steps: Optional[CardSteps] = None
    levels: Optional[CardLevels] = None
    cycle: Optional[CardCycle] = None
    timeline: Optional[CardTimeline] = None
    stats: Optional[CardStats] = None
    checklist: Optional[CardChecklist] = None
    case: Optional[CardCase] = None
    phases: List[ProcessPhase] = Field(default_factory=list, max_length=6)
    panels: List[CardPanel] = Field(default_factory=list, max_length=10)
    chips_label: Optional[str] = Field(None, max_length=40)
    chips: List[CardChip] = Field(default_factory=list, max_length=24)
    footer: Optional[str] = Field(None, max_length=300)


def validate_card_data(data: Dict[str, object]) -> CardDiagram:
    try:
        card = CardDiagram.model_validate(data)
    except ValidationError as error:
        raise DiagramError(describe_validation_errors(error, {"": CardDiagram})) from error
    errors = [message for level, message in check_card(card) if level == "error"]
    if errors:
        raise DiagramError("; ".join(errors))
    return card


def check_card(card: CardDiagram) -> List[Tuple[str, str]]:
    """Problems as (level, message): structure, links and icons that do not exist."""
    from diagramforge.svg import safe_link

    problems: List[Tuple[str, str]] = []
    blocks = [name for name in MAIN_BLOCKS if getattr(card, name) is not None]
    if len(blocks) > 1:
        problems.append(("error", f"a card has one main block; this one has {', '.join(blocks)}"))
    if card.type == "process" and blocks:
        problems.append(("error", "a process card draws its phases; it takes no other main block"))
    if card.type == "reference-card" and not blocks and not card.panels:
        problems.append(("error", "a reference-card needs a main block (" + ", ".join(MAIN_BLOCKS) + ") or a panel"))
    if card.type == "process" and not card.phases:
        problems.append(("error", "a process card needs at least one phase"))
    if card.table:
        width = len(card.table.columns)
        for index, row in enumerate(card.table.rows, start=1):
            if len(row.cells) != width:
                problems.append(("error", f"table row {index} has {len(row.cells)} cells; the table has {width} columns"))
    links = [card.table and [r.link for r in card.table.rows] or [], [c.link for c in card.chips],
             [p.link for p in card.panels], [e.link for p in card.panels for e in p.entries], [s.link for ph in card.phases for s in ph.steps],
             [s.link for s in (card.steps.items if card.steps else [])]]
    for link in (link for group in links for link in group if link):
        if not safe_link(link):
            problems.append(("error", f"link '{link}' must be a #fragment, a relative path or an http(s) address"))
    names = [card.icon] + [r.icon for r in (card.table.rows if card.table else [])]
    names += [s.icon for ph in card.phases for s in ph.steps]
    names += [o.icon for o in (card.compare.options if card.compare else [])]
    for name in names:
        if name and name != "auto" and icon_path(name) is None:
            problems.append(("error", f"unknown concept icon '{name}'; see `diagramforge icons list --pack concepts`"))
    return problems


# -- text -------------------------------------------------------------------------------------


@cache
def _metrics() -> Dict[str, Dict[str, float]]:
    text = files("diagramforge").joinpath("tokens/inter-metrics.json").read_text(encoding="utf-8")
    return json.loads(text)["widths"]


def text_width(text: str, size: float, weight: str = "regular") -> float:
    table = _metrics()[weight]
    return sum(table.get(ch, 0.6) for ch in text) * size


def wrap(text: Optional[str], width: float, size: float, weight: str = "regular") -> List[str]:
    """Greedy word wrap with Inter's advance widths; a word longer than the line stays whole."""
    if not text:
        return []
    lines: List[str] = []
    current = ""
    for word in text.split():
        trial = f"{current} {word}" if current else word
        if current and text_width(trial, size, weight) > width:
            lines.append(current)
            current = word
        else:
            current = trial
    if current:
        lines.append(current)
    return lines


# -- icons ------------------------------------------------------------------------------------


@cache
def _concepts() -> Tuple[Dict[str, str], Dict[str, str]]:
    """(name -> svg file name, alias -> name) for the concepts pack."""
    import yaml

    root = files("diagramforge").joinpath("icons/packs/concepts/index.yaml")
    data = yaml.safe_load(root.read_text(encoding="utf-8"))
    names: Dict[str, str] = {}
    aliases: Dict[str, str] = {}
    for entry in data["icons"]:
        name = entry["id"].split("/", 1)[1]
        names[name] = entry["file"]
        for alias in [name, *entry.get("aliases", [])]:
            aliases.setdefault(alias.lower(), name)
    return names, aliases


def icon_path(name: str):
    names, _ = _concepts()
    name = name.split("/", 1)[1] if name.startswith("concepts/") else name
    if name not in names:
        return None
    return files("diagramforge").joinpath("icons/packs/concepts").joinpath(names[name])


def auto_icon(label: str) -> Optional[str]:
    """The concept icon whose alias matches the label: the whole label first, then each word."""
    _, aliases = _concepts()
    key = label.lower().strip()
    if key in aliases:
        return aliases[key]
    for part in re.split(r"[\s/,()]+", key):
        if part in aliases:
            return aliases[part]
    return None


def _resolve(name: Optional[str], label: str) -> Optional[str]:
    if not name:
        return None
    if name == "auto":
        return auto_icon(label)
    return name.split("/", 1)[1] if name.startswith("concepts/") else name


@cache
def _icon_body(name: str) -> str:
    path = icon_path(name)
    if path is None:
        return ""
    svg = path.read_text(encoding="utf-8")
    inner = re.search(r"<svg[^>]*>(.*)</svg>", svg, re.S)
    return inner.group(1).strip() if inner else ""


def _icon(name: Optional[str], x: float, y: float, size: float, color: str) -> str:
    body = _icon_body(name) if name else ""
    if not body:
        return ""
    return (f'<svg x="{_n(x)}" y="{_n(y)}" width="{_n(size)}" height="{_n(size)}" viewBox="0 0 16 16" '
            f'fill="{color}" aria-hidden="true">{body}</svg>')


# -- drawing ----------------------------------------------------------------------------------


def _n(value: float) -> str:
    return f"{value:.1f}".rstrip("0").rstrip(".")


def _text(lines: List[str], x: float, top: float, size: float, color: str, weight: str = "regular",
          anchor: str = "start") -> Tuple[str, float]:
    """Lines from ``top``; returns the markup and the height used."""
    out = []
    step = size * LEADING
    attr = {"regular": "", "semibold": ' font-weight="600"', "bold": ' font-weight="700"'}[weight]
    for index, line in enumerate(lines):
        baseline = top + size * 0.95 + index * step
        out.append(f'<text x="{_n(x)}" y="{_n(baseline)}" font-size="{_n(size)}"{attr} fill="{color}" '
                   f'text-anchor="{anchor}">{escape(line)}</text>')
    return "".join(out), len(lines) * step


def _rect(x, y, w, h, fill, stroke=None, radius=RADIUS, stroke_width=1.2) -> str:
    edge = f' stroke="{stroke}" stroke-width="{_n(stroke_width)}"' if stroke else ""
    return (f'<rect x="{_n(x)}" y="{_n(y)}" width="{_n(w)}" height="{_n(h)}" rx="{_n(radius)}" '
            f'fill="{fill}"{edge}/>')


def _link(markup: str, link: Optional[str], title: str = "") -> str:
    if not link:
        return markup
    tip = f"<title>{escape(title)}</title>" if title else ""
    return f'<a href="{escape(link, quote=True)}" target="_top">{tip}{markup}</a>'


# The book look draws its shapes in the greys of a book's figures (DG-DEC-015), not in hues.
BOOK_HUES = (("#52606D", "#9AA5B1"), ("#3E4C59", "#CBD2D9"))
_BOOK: ContextVar[bool] = ContextVar("card_book_look", default=False)


BOOK_FILL = {"light": ("#F5F7FA", "#7B8794"), "dark": ("#1F2933", "#9AA5B1")}  # a book figure's box


def _hue(index: int, scheme: str) -> str:
    hues = BOOK_HUES if _BOOK.get() else HUES
    return hues[index % len(hues)][1 if scheme == "dark" else 0]


def _tint(index: int, scheme: str) -> str:
    if _BOOK.get():
        return BOOK_FILL[scheme][0]
    return HUES[index % len(HUES)][0] + SCHEMES[scheme]["tint"]


def _shape_paint(index: int, scheme: str) -> str:
    """Fill (and edge) of a solid shape: a hue, or in the book look a near-white box with a thin
    grey edge, as the book's figures draw them."""
    if _BOOK.get():
        fill, edge = BOOK_FILL[scheme]
        return f'fill="{fill}" stroke="{edge}" stroke-width="1"'
    return f'fill="{_hue(index, scheme)}"'


def _on_shape(scheme: str, s) -> str:
    """The colour of a number or a word on a solid shape."""
    if _BOOK.get():
        return s["ink"]
    return s["bg"] if scheme == "dark" else "#FFFFFF"


def _header(card: CardDiagram, width: float, s: Dict[str, str], y: float) -> Tuple[str, float]:
    inner = width - 2 * MARGIN
    # The book look's header is lower: the page below it is full.
    eye_size, title_size, pad = (9.0, 20.0, 11.0) if card.look == "book" else (10.5, 24.0, 16.0)
    icon_size = (30.0 if card.look == "book" else 40.0) if card.icon else 0.0
    left = MARGIN + 20 + (icon_size + 16 if card.icon else 0)
    text_w = MARGIN + inner - 20 - left
    parts: List[str] = []
    cursor = y + pad
    eyebrow = wrap(card.eyebrow.upper() if card.eyebrow else None, text_w, eye_size, "semibold")
    title = wrap(card.title, text_w, title_size, "bold")
    subtitle = wrap(card.subtitle, text_w, 12.5)
    blocks = []
    for lines, size, weight, gap in ((eyebrow, eye_size, "semibold", 4), (title, title_size, "bold", 4), (subtitle, 12.5, "regular", 0)):
        markup, used = _text(lines, left, cursor, size, s["head_ink"], weight)
        blocks.append(markup)
        cursor += used + (gap if lines else 0)
    height = cursor - y + pad - 2
    parts.append(_rect(MARGIN, y, inner, height, s["head"], radius=12))
    if card.icon:
        parts.append(_icon(_resolve(card.icon, card.title), MARGIN + 20, y + (height - icon_size) / 2, icon_size, s["head_ink"]))
    parts.extend(blocks)
    return "".join(parts), height


def _panel(panel: CardPanel, x: float, y: float, w: float, s: Dict[str, str], scheme: str) -> Tuple[str, float]:
    icon, light, dark, bullet, hue = PANELS[panel.kind]
    head_h = 30.0
    pad = 12.0
    size = 10.5
    parts = [f'<path d="M{_n(x)},{_n(y + head_h)} V{_n(y + RADIUS)} Q{_n(x)},{_n(y)} {_n(x + RADIUS)},{_n(y)} '
             f'H{_n(x + w - RADIUS)} Q{_n(x + w)},{_n(y)} {_n(x + w)},{_n(y + RADIUS)} V{_n(y + head_h)} Z" '
             f'fill="{dark if scheme == "dark" else light}"/>']
    parts.append(_icon(icon, x + pad, y + 7, 16, "#FFFFFF"))
    title, _ = _text([panel.title], x + pad + 24, y + 7.5, 13.0, "#FFFFFF", "bold")
    parts.append(title)
    cursor = y + head_h + pad
    body: List[str] = []
    if panel.text:
        markup, used = _text(wrap(panel.text, w - 2 * pad, size), x + pad, cursor, size, s["ink"])
        body.append(markup)
        cursor += used + (6 if panel.items else 0)
    for item in panel.items + [" · ".join([e.title] + e.items + ([e.text] if e.text else [])) for e in panel.entries]:
        indent = 20.0 if bullet else 0.0
        lines = wrap(item, w - 2 * pad - indent, size)
        if bullet:
            body.append(_icon(bullet, x + pad, cursor + 1.5, 12.5, _hue(hue, scheme)))
        markup, used = _text(lines, x + pad + indent, cursor, size, s["ink"])
        body.append(markup)
        cursor += used + 6
    if panel.rows:
        small = 9.5
        # A wide panel (under a table or the phases) sets its rows in two columns.
        columns = 2 if w >= 600 and len(panel.rows) > 3 else 1
        col_w = (w - 2 * pad - (columns - 1) * 24) / columns
        first = min(max(text_width(r[0], small, "bold") for r in panel.rows if r) + 10, col_w * 0.45)
        half = -(-len(panel.rows) // columns)
        bottoms = []
        for column in range(columns):
            cx, row_y = x + pad + column * (col_w + 24), cursor
            for index, row in enumerate(panel.rows[column * half:(column + 1) * half]):
                left = wrap(row[0], first - 10, small, "bold")
                right = wrap(row[1] if len(row) > 1 else "", col_w - first, small)
                used = max(len(left), len(right)) * small * LEADING
                if index:
                    body.append(f'<line x1="{_n(cx)}" y1="{_n(row_y - 3)}" x2="{_n(cx + col_w)}" y2="{_n(row_y - 3)}" '
                                f'stroke="{s["line"]}" stroke-width="0.8"/>')
                body.append(_text(left, cx, row_y, small, s["ink"], "bold")[0])
                body.append(_text(right, cx + first, row_y, small, s["ink"])[0])
                row_y += used + 6
            bottoms.append(row_y)
        cursor = max(bottoms)
    height = cursor - y + pad - (6 if panel.items or panel.rows else 0)
    box = _rect(x, y, w, height, s["panel"], s["line"], stroke_width=1.2)
    return _link(box + "".join(parts) + "".join(body), panel.link, panel.title), height


_PART_PREFIX: ContextVar[Optional[str]] = ContextVar("card_part_prefix", default=None)


def _part(name: str, markup: str) -> str:
    """Wrap ``markup`` in a group named for its part when the caller asked for parts."""
    prefix = _PART_PREFIX.get()
    if prefix is None or not markup:
        return markup
    return f'<g id="{prefix}-{name}" data-part="{name}">{markup}</g>'


def _panels(card: CardDiagram, x: float, y: float, w: float, s, scheme) -> Tuple[str, float]:
    parts, cursor = [], y
    for panel in card.panels:
        markup, used = _panel(panel, x, cursor, w, s, scheme)
        parts.append(_part(f"panel-{panel.kind}", markup))
        cursor += used + GAP
    return "".join(parts), cursor - y - (GAP if card.panels else 0)


def _table(table: CardTable, x: float, y: float, w: float, s, scheme, clip_id: str = "card-table-clip") -> Tuple[str, float]:
    parts: List[str] = []
    cursor = y
    if table.caption:
        markup, used = _text(wrap(table.caption, w, 11.0, "bold"), x, cursor, 11.0, s["muted"], "bold")
        parts.append(markup)
        cursor += used + 6
    columns = len(table.columns)
    has_icons = any(row.icon for row in table.rows)
    size, pad = 10.5, 9.0
    # The first column holds the term (and its icon); the others share the rest evenly.
    # Each column gets a share of the width in proportion to its longest cell (a long cell counts
    # as at most 260 pt, so one long sentence does not starve the others); the first column also
    # holds the row's icon and never takes more than 36 %.
    def natural(column: int) -> float:
        weight = "bold" if column == 0 else "regular"
        longest = max([text_width(row.cells[column], size, weight) for row in table.rows]
                      + [text_width(table.columns[column], 10.5, "bold") * 0.6])
        return min(longest, 260.0) + 2 * pad + (26 if column == 0 and has_icons else 0)

    if columns == 1:
        widths = [w]
    else:
        wanted = [natural(c) for c in range(columns)]
        first = min(max(wanted[0] * w / sum(wanted), 110.0), w * 0.36)
        others = sum(wanted[1:])
        widths = [first] + [(w - first) * v / others for v in wanted[1:]]
    head_lines = [wrap(name, cw - 2 * pad, 10.5, "bold") for name, cw in zip(table.columns, widths)]
    head_h = max(len(lines) for lines in head_lines) * 10.5 * LEADING + 14
    table_top = cursor
    head = [f'<path d="M{_n(x)},{_n(cursor + head_h)} V{_n(cursor + RADIUS)} Q{_n(x)},{_n(cursor)} '
            f'{_n(x + RADIUS)},{_n(cursor)} H{_n(x + w - RADIUS)} Q{_n(x + w)},{_n(cursor)} {_n(x + w)},'
            f'{_n(cursor + RADIUS)} V{_n(cursor + head_h)} Z" fill="{s["head"]}"/>']
    cx = x
    for lines, cw in zip(head_lines, widths):
        markup, _ = _text(lines, cx + pad, cursor + 7, 10.5, s["head_ink"], "bold")
        head.append(markup)
        cx += cw
    cursor += head_h
    rows: List[str] = []
    for index, row in enumerate(table.rows):
        icon = _resolve(row.icon, row.cells[0])
        offset = 26.0 if has_icons else 0.0
        cell_lines = [wrap(row.cells[0], widths[0] - 2 * pad - offset, size, "bold")]
        cell_lines += [wrap(text, cw - 2 * pad, size) for text, cw in zip(row.cells[1:], widths[1:])]
        height = max(len(lines) for lines in cell_lines) * size * LEADING + 2 * pad - 2
        height = max(height, 30.0)
        part = [f'<rect x="{_n(x)}" y="{_n(cursor)}" width="{_n(widths[0])}" height="{_n(height)}" '
                f'fill="{_tint(index, scheme)}"/>']
        part.append(f'<line x1="{_n(x)}" y1="{_n(cursor)}" x2="{_n(x + w)}" y2="{_n(cursor)}" '
                    f'stroke="{s["line"]}" stroke-width="1"/>')
        if has_icons:
            if icon:
                part.append(_icon(icon, x + pad, cursor + (height - 17) / 2, 17, _hue(index, scheme)))
            else:
                part.append(f'<circle cx="{_n(x + pad + 8.5)}" cy="{_n(cursor + height / 2)}" r="8.5" '
                            f'fill="{_hue(index, scheme)}"/>')
                markup, _ = _text([str(index + 1)], x + pad + 8.5, cursor + height / 2 - 6, 9.0, "#FFFFFF", "bold", "middle")
                part.append(markup)
        cx = x
        for column, (lines, cw) in enumerate(zip(cell_lines, widths)):
            used = len(lines) * size * LEADING
            top = cursor + (height - used) / 2
            left = cx + pad + (offset if column == 0 else 0)
            markup, _ = _text(lines, left, top, size, s["ink"], "bold" if column == 0 else "regular")
            part.append(markup)
            cx += cw
        rows.append(_link("".join(part), row.link, row.cells[0]))
        cursor += height
    frame = (f'<rect x="{_n(x)}" y="{_n(table_top)}" width="{_n(w)}" height="{_n(cursor - table_top)}" '
             f'rx="{_n(RADIUS)}" fill="none" stroke="{s["line"]}" stroke-width="1.5"/>')
    clip = f'<clipPath id="{clip_id}"><rect x="{_n(x)}" y="{_n(table_top)}" width="{_n(w)}" height="{_n(cursor - table_top)}" rx="{_n(RADIUS)}"/></clipPath>'
    body = (f'<rect x="{_n(x)}" y="{_n(table_top)}" width="{_n(w)}" height="{_n(cursor - table_top)}" '
            f'rx="{_n(RADIUS)}" fill="{s["bg"]}"/><g clip-path="url(#{clip_id})">' + "".join(head) + "".join(rows) + "</g>")
    return clip + "".join(parts) + body + frame, cursor - y


def _caption(caption: Optional[str], x: float, y: float, w: float, s) -> Tuple[str, float]:
    if not caption:
        return "", 0.0
    markup, used = _text(wrap(caption, w, 11.0, "bold"), x, y, 11.0, s["muted"], "bold")
    return markup, used + 6


def _compare(block: CardCompare, x: float, y: float, w: float, s, scheme) -> Tuple[str, float]:
    """The options in a grid: as many columns as give each 170 pt (four in a row on a screen, two
    by two on a book page); the options of one row share its height."""
    markup, used = _caption(block.caption, x, y, w, s)
    parts = [markup]
    cursor = y + used
    count, gap, pad, size = len(block.options), 12.0, 10.0, 10.0
    columns = next(c for c in range(count, 0, -1) if (w - (c - 1) * gap) / c >= 170 or c == 1)
    if columns < count and columns > 1:
        columns = next(c for c in range(columns, 0, -1) if count % c == 0 or c == 1)
    col_w = (w - (columns - 1) * gap) / columns

    def head_lines(option: CardOption) -> List[str]:
        return wrap(option.title, col_w - 2 * pad - (22 if option.icon else 0), 11.0, "bold")

    def fields(option: CardOption) -> List[Tuple[List[str], List[str]]]:
        return [(wrap(f.label.upper(), col_w - 2 * pad, 8.5, "bold"), wrap(f.text, col_w - 2 * pad, size))
                for f in option.fields]

    for first in range(0, count, columns):
        row = block.options[first:first + columns]
        head_h = max(len(head_lines(o)) * 11.0 * LEADING + 2 * pad - 2 for o in row)
        rest_h = max(sum(len(a) * 8.5 * LEADING + 2 + len(b) * size * LEADING + 8 for a, b in fields(o)) + pad
                     for o in row)
        for col, option in enumerate(row):
            index = first + col
            ox = x + col * (col_w + gap)
            hue = _hue(index, scheme)
            parts.append(_rect(ox, cursor, col_w, head_h + rest_h, s["panel"], s["line"]))
            parts.append(f'<path d="M{_n(ox)},{_n(cursor + head_h)} V{_n(cursor + RADIUS)} Q{_n(ox)},{_n(cursor)} '
                         f'{_n(ox + RADIUS)},{_n(cursor)} H{_n(ox + col_w - RADIUS)} Q{_n(ox + col_w)},{_n(cursor)} '
                         f'{_n(ox + col_w)},{_n(cursor + RADIUS)} V{_n(cursor + head_h)} Z" fill="{_tint(index, scheme)}"/>')
            parts.append(f'<rect x="{_n(ox)}" y="{_n(cursor + RADIUS)}" width="4" height="{_n(head_h - RADIUS)}" fill="{hue}"/>')
            left = ox + pad
            if option.icon:
                parts.append(_icon(_resolve(option.icon, option.title), left, cursor + pad, 16, hue))
                left += 22
            title, _ = _text(head_lines(option), left, cursor + pad - 1, 11.0, s["ink"], "bold")
            parts.append(title)
            fy = cursor + head_h + pad
            for label, text in fields(option):
                markup, lh = _text(label, ox + pad, fy, 8.5, hue, "bold")
                parts.append(markup)
                fy += lh + 2
                markup, th = _text(text, ox + pad, fy, size, s["ink"])
                parts.append(markup)
                fy += th + 8
        cursor += head_h + rest_h + gap
    return "".join(parts), cursor - gap - y


def _steps(block: CardSteps, x: float, y: float, w: float, s, scheme) -> Tuple[str, float]:
    """A rail of numbered dots; each step's title and sentence beside its dot."""
    parts: List[str] = []
    markup, used = _caption(block.caption, x, y, w, s)
    parts.append(markup)
    cursor = y + used
    dot, size = 13.0, 10.0
    text_x = x + 2 * dot + 12
    text_w = w - (text_x - x)
    centres = []
    rows = []
    for index, step in enumerate(block.items):
        title = wrap(step.title, text_w, 11.0, "bold")
        text = wrap(step.text, text_w, size) if step.text else []
        height = len(title) * 11.0 * LEADING + (len(text) * size * LEADING + 3 if text else 0)
        height = max(height, 2 * dot)
        rows.append((step, title, text, cursor, height, index))
        centres.append(cursor + dot)
        cursor += height + 12
    cursor -= 12
    if len(centres) > 1:
        parts.append(f'<line x1="{_n(x + dot)}" y1="{_n(centres[0])}" x2="{_n(x + dot)}" y2="{_n(centres[-1])}" '
                     f'stroke="{s["line"]}" stroke-width="3" stroke-linecap="round"/>')
    for step, title, text, top, height, index in rows:
        hue = _hue(index, scheme)
        mark = (f'<circle cx="{_n(x + dot)}" cy="{_n(top + dot)}" r="{_n(dot)}" fill="{hue}"/>')
        number, _ = _text([step.number or str(index + 1)], x + dot, top + dot - 6.2, 9.5,
                          s["bg"] if scheme == "dark" else "#FFFFFF", "bold", "middle")
        head, th = _text(title, text_x, top + 1, 11.0, s["ink"], "bold")
        line, _ = _text(text, text_x, top + 1 + th + 3, size, s["muted"]) if text else ("", 0)
        parts.append(_link(mark + number + head + line, step.link, step.title))
    return "".join(parts), cursor - y


def _levels(block: CardLevels, x: float, y: float, w: float, s, scheme) -> Tuple[str, float]:
    """A pyramid down the left, one slice per level; each level's label and text beside it."""
    parts: List[str] = []
    markup, used = _caption(block.caption, x, y, w, s)
    parts.append(markup)
    cursor = y + used
    pyramid = min(220.0, w * 0.36)
    text_x = x + pyramid + 16
    text_w = w - pyramid - 16
    size = 10.0
    rows = []
    for level in block.items:
        label = wrap(level.label, text_w, 11.0, "bold")
        text = wrap(level.text, text_w, size) if level.text else []
        note = wrap(level.note, text_w, size) if level.note else []
        compact = _BOOK.get()
        height = len(label) * 11.0 * LEADING + sum(len(t) * size * LEADING + 3 for t in (text, note) if t) + (6 if compact else 14)
        rows.append((label, text, note, max(height, 30.0 if compact else 40.0)))
    total = sum(row[-1] for row in rows) + 4 * (len(rows) - 1)
    # The book look ends in a point, as the book's pyramid figures do.
    top_w, base_w = (0.0 if _BOOK.get() else pyramid * 0.16), pyramid
    centre = x + pyramid / 2

    def width_at(offset: float) -> float:
        return top_w + (base_w - top_w) * offset / total

    offset = 0.0
    for index, (label, text, note, height) in enumerate(rows):
        a, b = width_at(offset), width_at(offset + height)
        y0, y1 = cursor + offset, cursor + offset + height
        hue = _hue(index, scheme)
        parts.append(f'<polygon points="{_n(centre - a / 2)},{_n(y0)} {_n(centre + a / 2)},{_n(y0)} '
                     f'{_n(centre + b / 2)},{_n(y1)} {_n(centre - b / 2)},{_n(y1)}" {_shape_paint(index, scheme)}/>')
        parts.append(f'<line x1="{_n(centre + (a + b) / 4 + 4)}" y1="{_n(y0 + height / 2)}" x2="{_n(text_x - 4)}" '
                     f'y2="{_n(y0 + height / 2)}" stroke="{hue}" stroke-width="1.2" stroke-dasharray="2 3"/>')
        used_h = len(label) * 11.0 * LEADING + sum(len(t) * size * LEADING + 3 for t in (text, note) if t)
        top = y0 + (height - used_h) / 2
        head, lh = _text(label, text_x, top, 11.0, s["ink"], "bold")
        parts.append(head)
        top += lh
        for lines, color in ((text, s["ink"]), (note, s["muted"])):
            if lines:
                body, bh = _text(lines, text_x, top + 3, size, color)
                parts.append(body)
                top += bh + 3
        offset += height + 4
    return "".join(parts), used + total


def _cycle(block: CardCycle, x: float, y: float, w: float, s, scheme) -> Tuple[str, float]:
    """A ring with a numbered stop per item and the centre label; the items, numbered, beside it."""
    markup, used = _caption(block.caption, x, y, w, s)
    parts = [markup]
    top = y + used
    compact = _BOOK.get()  # the book look's sheet: a smaller ring and tighter statements
    ring = min(110.0 + 8 * len(block.items), w * 0.3) if compact else min(150.0 + 15 * len(block.items), w * 0.38)
    radius = ring / 2 - (12 if compact else 16)
    stop = 11.0 if compact else 14.0
    gap = 5.0 if compact else 10.0
    cx, cy = x + ring / 2, top + ring / 2
    text_x, text_w, size = x + ring + 18, w - ring - 18, (10.2 if compact else 10.5)
    parts.append(f'<circle cx="{_n(cx)}" cy="{_n(cy)}" r="{_n(radius)}" fill="none" stroke="{s["line"]}" '
                 f'stroke-width="{2 if compact else 6}"/>')
    count = len(block.items)
    for index in range(count):
        # An arrowhead halfway to the next stop shows the direction of the loop.
        angle = math.radians(-90 + 360 * (index + 0.5) / count)
        ax, ay = cx + radius * math.cos(angle), cy + radius * math.sin(angle)
        tangent = angle + math.pi / 2
        tip = (ax + 6 * math.cos(tangent), ay + 6 * math.sin(tangent))
        back = [(ax - 5 * math.cos(tangent) + 6 * math.cos(tangent + math.pi / 2 * s_), ay - 5 * math.sin(tangent)
                 + 6 * math.sin(tangent + math.pi / 2 * s_)) for s_ in (1, -1)]
        parts.append(f'<polygon points="{_n(tip[0])},{_n(tip[1])} {_n(back[0][0])},{_n(back[0][1])} '
                     f'{_n(back[1][0])},{_n(back[1][1])}" fill="{s["muted"]}"/>')
    for index in range(count):
        angle = math.radians(-90 + 360 * index / count)
        px, py = cx + radius * math.cos(angle), cy + radius * math.sin(angle)
        parts.append(f'<circle cx="{_n(px)}" cy="{_n(py)}" r="{_n(stop)}" {_shape_paint(index, scheme)}/>')
        number, _ = _text([str(index + 1)], px, py - stop * 0.46, stop * 0.78, _on_shape(scheme, s),
                          "bold", "middle")
        parts.append(number)
    if block.centre:
        lines = wrap(block.centre, radius * 1.3, 11.0, "bold")
        centre, _ = _text(lines, cx, cy - len(lines) * 11.0 * LEADING / 2, 11.0, s["ink"], "bold", "middle")
        parts.append(centre)
    listed = [wrap(item, text_w - 26, size) for item in block.items]
    list_h = sum(max(len(lines) * size * LEADING, 18) + gap for lines in listed) - gap
    # The numbered statements sit level with the ring's centre when they are shorter than it.
    cursor = top + max(0.0, (ring - list_h) / 2)
    for index, item in enumerate(block.items):
        lines = listed[index]
        parts.append(f'<circle cx="{_n(text_x + 9)}" cy="{_n(cursor + 8)}" r="9" {_shape_paint(index, scheme)}/>')
        number, _ = _text([str(index + 1)], text_x + 9, cursor + 2, 9.0, _on_shape(scheme, s),
                          "bold", "middle")
        body, bh = _text(lines, text_x + 26, cursor, size, s["ink"])
        parts += [number, body]
        cursor += max(bh, 18) + gap
    return "".join(parts), max(ring, list_h) + used


def _timeline(block: CardTimeline, x: float, y: float, w: float, s, scheme) -> Tuple[str, float]:
    """Moments on a line: across the block when each gets 120 pt, else down a rail."""
    markup, used = _caption(block.caption, x, y, w, s)
    parts = [markup]
    top = y + used
    count, size = len(block.items), 10.0
    if w / count >= 120:
        col = w / count
        line_y = top + 34
        parts.append(f'<line x1="{_n(x + col / 2)}" y1="{_n(line_y)}" x2="{_n(x + w - col / 2)}" y2="{_n(line_y)}" '
                     f'stroke="{s["line"]}" stroke-width="4" stroke-linecap="round"/>')
        height = 0.0
        for index, item in enumerate(block.items):
            cx = x + col * index + col / 2
            hue = _hue(index, scheme)
            when, _ = _text(wrap(item.when, col - 12, 10.5, "bold")[:2], cx, top, 10.5, hue, "bold", "middle")
            parts.append(when)
            parts.append(f'<circle cx="{_n(cx)}" cy="{_n(line_y)}" r="8" fill="{hue}" stroke="{s["bg"]}" stroke-width="3"/>')
            cursor = line_y + 18
            if item.title:
                head, hh = _text(wrap(item.title, col - 12, 10.5, "bold"), cx, cursor, 10.5, s["ink"], "bold", "middle")
                parts.append(head)
                cursor += hh + 3
            if item.text:
                body, bh = _text(wrap(item.text, col - 12, size), cx, cursor, size, s["muted"], anchor="middle")
                parts.append(body)
                cursor += bh
            height = max(height, cursor - top)
        return "".join(parts), height + used
    # Down a rail, as the steps draw it (a timeline may hold more moments than a path of steps).
    steps = CardSteps.model_construct(caption=None, items=[CardStep.model_construct(
        number=str(i + 1), title=item.when + (f" · {item.title}" if item.title else ""), text=item.text, link=None)
        for i, item in enumerate(block.items)])
    markup, height = _steps(steps, x, top, w, s, scheme)
    return "".join(parts) + markup, height + used


def _stats(block: CardStats, x: float, y: float, w: float, s, scheme) -> Tuple[str, float]:
    """Figures as tiles: the value large, its label and a note under it."""
    markup, used = _caption(block.caption, x, y, w, s)
    parts = [markup]
    cursor = y + used
    if block.measure:
        measure, mh = _text(wrap(block.measure, w, 9.5), x, cursor - 4, 9.5, s["muted"])
        parts.append(measure)
        cursor += mh + 4
    count, gap, pad = len(block.items), 12.0, 12.0
    columns = next(c for c in range(min(count, 4), 0, -1) if (w - (c - 1) * gap) / c >= 150 or c == 1)
    col_w = (w - (columns - 1) * gap) / columns
    for first in range(0, count, columns):
        row = block.items[first:first + columns]
        blocks = []
        for item in row:
            value = wrap(item.value, col_w - 2 * pad, 22.0, "bold")
            label = wrap(item.label, col_w - 2 * pad, 10.5, "bold")
            note = wrap(item.note, col_w - 2 * pad, 9.5) if item.note else []
            blocks.append((value, label, note))
        height = max(len(v) * 22 * 1.15 + len(lab) * 10.5 * LEADING + (len(n) * 9.5 * LEADING + 4 if n else 0)
                     for v, lab, n in blocks) + 2 * pad + 6
        for col, (value, label, note) in enumerate(blocks):
            index = first + col
            tx = x + col * (col_w + gap)
            hue = _hue(index, scheme)
            parts.append(_rect(tx, cursor, col_w, height, _tint(index, scheme), s["line"]))
            parts.append(f'<rect x="{_n(tx)}" y="{_n(cursor + RADIUS)}" width="4" height="{_n(height - 2 * RADIUS)}" fill="{hue}"/>')
            ty = cursor + pad
            for line in value:
                parts.append(f'<text x="{_n(tx + pad)}" y="{_n(ty + 20)}" font-size="22" font-weight="700" '
                             f'fill="{hue}">{escape(line)}</text>')
                ty += 22 * 1.15
            ty += 6
            body, lh = _text(label, tx + pad, ty, 10.5, s["ink"], "bold")
            parts.append(body)
            ty += lh + 4
            if note:
                body, _ = _text(note, tx + pad, ty, 9.5, s["muted"])
                parts.append(body)
        cursor += height + gap
    return "".join(parts), cursor - gap - y


def _checklist(block: CardChecklist, x: float, y: float, w: float, s, scheme) -> Tuple[str, float]:
    """Questions with an empty box each, in two columns when each gets 280 pt."""
    markup, used = _caption(block.caption, x, y, w, s)
    parts = [markup]
    top = y + used
    columns = 2 if (w - 16) / 2 >= 280 and len(block.items) > 3 else 1
    col_w = (w - (columns - 1) * 16) / columns
    size = 10.5
    per = -(-len(block.items) // columns)
    height = 0.0
    for col in range(columns):
        cursor = top
        for index, item in enumerate(block.items[col * per:(col + 1) * per], start=col * per):
            lines = wrap(item, col_w - 52, size)
            box_h = len(lines) * size * LEADING + 18
            cx = x + col * (col_w + 16)
            parts.append(_rect(cx, cursor, col_w, box_h, s["panel"], s["line"], radius=8))
            parts.append(_rect(cx + 12, cursor + 9, 15, 15, s["bg"], _hue(index, scheme), radius=3, stroke_width=1.8))
            body, _ = _text(lines, cx + 38, cursor + 9, size, s["ink"])
            parts.append(body)
            cursor += box_h + 8
        height = max(height, cursor - 8 - top)
    return "".join(parts), height + used


def _case(block: CardCase, x: float, y: float, w: float, s, scheme) -> Tuple[str, float]:
    """A worked example as a story: its parts side by side with arrows, or down a rail on a narrow card."""
    markup, used = _caption(block.caption, x, y, w, s)
    parts = [markup]
    top = y + used
    count, gap, pad, size = len(block.items), 22.0, 12.0, 10.0
    if (w - (count - 1) * gap) / count >= 150:
        col = (w - (count - 1) * gap) / count
        boxes = [(wrap(i.label, col - 2 * pad, 10.5, "bold"), wrap(i.text, col - 2 * pad, size)) for i in block.items]
        height = max(len(lab) * 10.5 * LEADING + len(txt) * size * LEADING for lab, txt in boxes) + 2 * pad + 10
        for index, (label, text) in enumerate(boxes):
            bx = x + index * (col + gap)
            hue = _hue(index, scheme)
            parts.append(_rect(bx, top, col, height, _tint(index, scheme), s["line"]))
            parts.append(f'<rect x="{_n(bx + RADIUS)}" y="{_n(top)}" width="{_n(col - 2 * RADIUS)}" height="4" fill="{hue}"/>')
            head, hh = _text(label, bx + pad, top + pad + 2, 10.5, hue, "bold")
            body, _ = _text(text, bx + pad, top + pad + 8 + hh, size, s["ink"])
            parts += [head, body]
            if index < count - 1:
                # A round badge with a chevron, on the gap between two parts, halfway down them.
                cx, cy = bx + col + gap / 2, top + height / 2
                parts.append(f'<circle cx="{_n(cx)}" cy="{_n(cy)}" r="11" fill="{s["bg"]}" stroke="{s["line"]}" '
                             f'stroke-width="1.2"/>')
                parts.append(f'<path d="M{_n(cx - 2.5)} {_n(cy - 5)} L{_n(cx + 3)} {_n(cy)} L{_n(cx - 2.5)} {_n(cy + 5)}" '
                             f'fill="none" stroke="{s["muted"]}" stroke-width="2" stroke-linecap="round" '
                             f'stroke-linejoin="round"/>')
        return "".join(parts), height + used
    label_w = min(130.0, w * 0.26)
    cursor = top
    rail = x + 7
    rows = []
    for index, item in enumerate(block.items):
        label = wrap(item.label, label_w - 22, 10.5, "bold")
        text = wrap(item.text, w - label_w - 8, size)
        rows.append((cursor, label, text))
        cursor += max(len(label) * 10.5, len(text) * size) * LEADING + 14
    parts.append(f'<line x1="{_n(rail)}" y1="{_n(top + 8)}" x2="{_n(rail)}" y2="{_n(rows[-1][0] + 8)}" '
                 f'stroke="{s["line"]}" stroke-width="3"/>')
    for index, (row_top, label, text) in enumerate(rows):
        hue = _hue(index, scheme)
        parts.append(f'<circle cx="{_n(rail)}" cy="{_n(row_top + 8)}" r="7" fill="{hue}"/>')
        head, _ = _text(label, x + 22, row_top, 10.5, hue, "bold")
        body, _ = _text(text, x + label_w + 8, row_top, size, s["ink"])
        parts += [head, body]
    return "".join(parts), cursor - 14 - top + used


def _phases(card: CardDiagram, x: float, y: float, w: float, s, scheme, portrait: bool,
            extra: float = 0.0) -> Tuple[str, float]:
    """``extra`` adds height to every phase, so the bands reach the foot of the side panels."""
    parts: List[str] = []
    cursor = y
    rail = 220.0 if not portrait else 190.0 * max(1.0, w / 600.0)
    per_row = 4 if not portrait else 3
    tile_gap = 8.0
    tiles_x = x + rail + GAP
    tile_w = (x + w - tiles_x - (per_row - 1) * tile_gap) / per_row
    number = 0
    for index, phase in enumerate(card.phases):
        hue, tint = _hue(index, scheme), _tint(index, scheme)
        # Tiles first, to know the height of the phase.
        tiles: List[str] = []
        layouts = []
        for step in phase.steps:
            number += 1
            label = wrap(step.label, tile_w - 64, 10.5, "semibold")
            layouts.append((step, step.number or str(number), label))
        tile_h = max(max(len(lab) for _, _, lab in layouts) * 10.5 * LEADING + 18, 42.0)
        rows = (len(layouts) + per_row - 1) // per_row
        tiles_h = rows * tile_h + (rows - 1) * tile_gap
        label_lines = wrap(phase.label, rail - 26, 13.0, "bold")
        range_lines = wrap(phase.range, rail - 26, 9.5, "semibold")
        text_lines = wrap(phase.text, rail - 26, 9.5)
        rail_h = (len(label_lines) * 13 + len(range_lines) * 9.5 + len(text_lines) * 9.5) * LEADING + 28
        height = max(tiles_h, rail_h) + extra
        parts.append(_rect(x, cursor, rail, height, tint, radius=10))
        parts.append(f'<rect x="{_n(x)}" y="{_n(cursor)}" width="4" height="{_n(height)}" fill="{hue}"/>')
        top = cursor + 12
        for lines, size, weight, color in ((label_lines, 13.0, "bold", hue), (range_lines, 9.5, "semibold", s["muted"]),
                                           (text_lines, 9.5, "regular", s["ink"])):
            markup, used = _text(lines, x + 14, top, size, color, weight)
            parts.append(markup)
            top += used + (3 if lines else 0)
        tiles_top = cursor + (height - tiles_h) / 2
        for position, (step, label_number, label) in enumerate(layouts):
            row, col = divmod(position, per_row)
            tx = tiles_x + col * (tile_w + tile_gap)
            ty = tiles_top + row * (tile_h + tile_gap)
            tile = [_rect(tx, ty, tile_w, tile_h, s["panel"], s["line"], radius=8)]
            paint = _shape_paint(index, scheme) if _BOOK.get() else f'fill="{HUES[index % 6][0]}"'
            tile.append(f'<circle cx="{_n(tx + 18)}" cy="{_n(ty + tile_h / 2)}" r="10.5" {paint}/>')
            markup, _ = _text([label_number], tx + 18, ty + tile_h / 2 - 6.2, 9.5,
                              _on_shape(scheme, s) if _BOOK.get() else "#FFFFFF", "bold", "middle")
            tile.append(markup)
            icon = _resolve(step.icon, step.label)
            tile.append(_icon(icon, tx + 34, ty + (tile_h - 15) / 2, 15, hue))
            used = len(label) * 10.5 * LEADING
            markup, _ = _text(label, tx + 56, ty + (tile_h - used) / 2, 10.5, s["ink"], "semibold")
            tile.append(markup)
            tiles.append(_link("".join(tile), step.link, step.label))
        parts.extend(tiles)
        cursor += height
        if index + 1 < len(card.phases):
            # The arrow from one phase to the next runs down the rail, between the two bands.
            ax, gap = x + rail / 2, 22.0
            parts.append(f'<path d="M{_n(ax)},{_n(cursor + 4)} V{_n(cursor + gap - 4)} M{_n(ax - 5)},{_n(cursor + gap - 9)} '
                         f'L{_n(ax)},{_n(cursor + gap - 4)} L{_n(ax + 5)},{_n(cursor + gap - 9)}" fill="none" '
                         f'stroke="{s["muted"]}" stroke-width="1.5"/>')
            cursor += gap
    return "".join(parts), cursor - y


def _chips(card: CardDiagram, x: float, y: float, w: float, s) -> Tuple[str, float]:
    if not card.chips and not card.footer:
        return "", 0.0
    parts: List[str] = []
    cx, cy, height = x, y, 22.0
    if card.chips:
        if card.chips_label:
            parts.append(_icon("book-half", cx, cy + 3.5, 15, s["muted"]))
            markup, _ = _text([card.chips_label], cx + 20, cy + 5, 10.5, s["muted"], "bold")
            parts.append(markup)
            cx += 26 + text_width(card.chips_label, 10.5, "bold")
        for chip in card.chips:
            cw = text_width(chip.text, 10.0, "semibold") + 20
            if cx + cw > x + w:
                cx, cy = x, cy + height + 6
            chip_markup = _rect(cx, cy, cw, height, s["chip"], radius=11)
            label, _ = _text([chip.text], cx + 10, cy + 5.5, 10.0, s["chip_ink"], "semibold")
            parts.append(_link(chip_markup + label, chip.link, chip.text))
            cx += cw + 6
        cy += height
        parts = [_part("sections", "".join(parts))]
    if card.footer:
        lines = wrap(card.footer, w, 9.5)
        markup, used = _text(lines, x + w, cy + 8, 9.5, s["muted"], anchor="end")
        parts.append(_part("footer", markup))
        cy += 8 + used
    return "".join(parts), cy - y


def describe(card: CardDiagram) -> str:
    if card.alt:
        return card.alt
    if card.type == "process":
        steps = sum(len(phase.steps) for phase in card.phases)
        return f"{card.title}: {len(card.phases)} phases and {steps} numbered steps, with {len(card.panels)} side panels."
    if card.compare:
        main = f"{len(card.compare.options)} options compared"
    elif card.steps:
        main = f"a path of {len(card.steps.items)} steps"
    elif card.levels:
        main = f"a pyramid of {len(card.levels.items)} levels"
    elif card.cycle:
        main = f"a cycle of {len(card.cycle.items)} statements"
    elif card.timeline:
        main = f"a timeline of {len(card.timeline.items)} moments"
    elif card.stats:
        main = f"{len(card.stats.items)} figures"
    elif card.checklist:
        main = f"a checklist of {len(card.checklist.items)} questions"
    elif card.case:
        main = f"a worked example in {len(card.case.items)} parts"
    elif card.table:
        main = f"a table of {len(card.table.rows)} rows"
    else:
        return f"{card.title}: a page of {len(card.panels)} sections."
    return f"{card.title}: {main} and {len(card.panels)} panels."


def render_card_svg(card: CardDiagram, scheme: str = "light", font_css: str = "", id_prefix: str = "card",
                    background: bool = True, parts: bool = False) -> str:
    """The card as one SVG. ``font_css`` may carry ``@font-face`` rules (an embedded Inter);
    ``id_prefix`` keeps ids unique when several cards are inlined in one page; ``background=False``
    leaves the page under the card showing (a printed page with its own paper colour); ``parts=True``
    wraps each part in a ``<g id="<id_prefix>-<part>" data-part="<part>">``: ``header``, ``main``,
    ``panel-<kind>`` (``panel-info``, ``panel-takeaways``, ``panel-when``...), ``sections`` (the
    chips) and ``footer``, so a video or a page can reveal them one by one. The drawing is the same."""
    token = _PART_PREFIX.set(id_prefix if parts else None)
    look = _BOOK.set(card.look == "book")
    try:
        return _render_card_svg(card, scheme, font_css, id_prefix, background)
    finally:
        _PART_PREFIX.reset(token)
        _BOOK.reset(look)


def _render_card_svg(card: CardDiagram, scheme: str, font_css: str, id_prefix: str, background: bool) -> str:
    if scheme not in SCHEMES:
        raise DiagramError(f"unknown scheme '{scheme}'; use light or dark")
    book = card.look == "book"
    if book:
        from diagramforge.card_sheet import SHEET

        s = SHEET[scheme]
    else:
        s = SCHEMES[scheme]
    portrait = card.orientation == "portrait" or book
    width = card.width or WIDTHS[card.orientation]
    inner = width - 2 * MARGIN
    header, header_h = _header(card, width, s, MARGIN)
    y = MARGIN + header_h + (12 if book else 16)
    lead = ""
    if book and card.panels and card.panels[0].kind == "key":
        # The book look opens with its one blue box, the Key Takeaway, above the drawing.
        from diagramforge.card_sheet import GAP as SHEET_GAP, sheet_panel

        markup, used = sheet_panel(card.panels[0], MARGIN, y, inner, s)
        lead = _part("panel-key", markup)
        y += used + SHEET_GAP
        card = card.model_copy(update={"panels": card.panels[1:]})
    side_w = 0.0 if portrait or not card.panels else (360.0 if card.type == "reference-card" else 300.0)
    main_w = inner - (side_w + 18 if side_w else 0)
    if card.type == "reference-card" and card.table:
        main, main_h = _table(card.table, MARGIN, y, main_w, s, scheme, f"{id_prefix}-{scheme}-table")
    elif card.type == "process":
        main, main_h = _phases(card, MARGIN, y, main_w, s, scheme, portrait)
    elif card.compare:
        main, main_h = _compare(card.compare, MARGIN, y, main_w, s, scheme)
    elif card.steps:
        main, main_h = _steps(card.steps, MARGIN, y, main_w, s, scheme)
    elif card.levels:
        main, main_h = _levels(card.levels, MARGIN, y, main_w, s, scheme)
    elif card.cycle:
        main, main_h = _cycle(card.cycle, MARGIN, y, main_w, s, scheme)
    elif card.timeline:
        main, main_h = _timeline(card.timeline, MARGIN, y, main_w, s, scheme)
    elif card.stats:
        main, main_h = _stats(card.stats, MARGIN, y, main_w, s, scheme)
    elif card.checklist:
        main, main_h = _checklist(card.checklist, MARGIN, y, main_w, s, scheme)
    elif card.case:
        main, main_h = _case(card.case, MARGIN, y, main_w, s, scheme)
    else:
        main, main_h = "", 0.0
    if side_w:
        # A short table or a few phases leave room: the last panels may go under them, wide, when
        # that makes the page shorter. Every split is tried; a tie keeps the panels at the side.
        def height_of(panels, width):
            return _panels(card.model_copy(update={"panels": panels}), 0, 0, width, s, scheme)[1]

        best = None
        for keep in range(len(card.panels), 0, -1):
            right = height_of(card.panels[:keep], side_w)
            rest = card.panels[keep:]
            left = main_h + (GAP + height_of(rest, main_w) if rest else 0)
            if best is None or max(left, right) < best[0] - 1:
                best = (max(left, right), keep)
        side_panels, under = card.panels[:best[1]], card.panels[best[1]:]
        under_markup = ""
        side, side_h = _panels(card.model_copy(update={"panels": side_panels}), MARGIN + main_w + 18, y, side_w, s, scheme)
        if under:
            extra, extra_h = _panels(card.model_copy(update={"panels": under}), MARGIN, y + main_h + GAP, main_w, s, scheme)
            under_markup = extra
            main_h += GAP + extra_h
        if card.type == "process" and not under and side_h > main_h + 1:
            stretch = (side_h - main_h) / len(card.phases)
            main, main_h = _phases(card, MARGIN, y, main_w, s, scheme, portrait, stretch)
        y += max(main_h, side_h)
    else:
        under_markup = ""
        y += main_h + (16 if main_h and card.panels else 0)
        if book:
            from diagramforge.card_sheet import sheet_panels

            side, side_h = sheet_panels(card, MARGIN, y, inner, s)
        else:
            side, side_h = _panels(card, MARGIN, y, inner, s, scheme)
        y += side_h
    chips, chips_h = _chips(card, MARGIN, y + 16, inner, s)
    height = y + (16 + chips_h if chips_h else 0) + MARGIN
    style = f"<style>{font_css}</style>" if font_css else ""
    title = escape(describe(card))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {_n(width)} {_n(height)}" width="{_n(width)}" '
        f'height="{_n(height)}" font-family="{FONT_FAMILY}" role="img" aria-label="{title}">'
        f"<title>{title}</title>{style}"
        + (f'<rect width="{_n(width)}" height="{_n(height)}" fill="{s["bg"]}"/>' if background else "") +
        f"{_part('header', header)}{lead}{_part('main', main)}{under_markup}{side}{chips}</svg>"
    )


def card_visible_text(card: CardDiagram) -> List[str]:
    texts = [t for t in (card.eyebrow, card.title, card.subtitle, card.footer) if t]
    if card.table:
        texts += ([card.table.caption] if card.table.caption else []) + card.table.columns
        texts += [cell for row in card.table.rows for cell in row.cells]
    if card.compare:
        texts += [t for t in [card.compare.caption] if t]
        for option in card.compare.options:
            texts += [option.title] + [t for f in option.fields for t in (f.label.upper(), f.text)]
    for block in (card.steps, card.levels):
        if block:
            texts += [t for t in [block.caption] if t]
            for item in block.items:
                texts += [t for t in (getattr(item, "title", None) or getattr(item, "label", None), item.text,
                                      getattr(item, "note", None)) if t]
    if card.cycle:
        texts += [t for t in (card.cycle.caption, card.cycle.centre) if t] + card.cycle.items
    if card.timeline:
        texts += [t for t in [card.timeline.caption] if t]
        texts += [t for m in card.timeline.items for t in (m.when, m.title, m.text) if t]
    if card.stats:
        texts += [t for t in (card.stats.caption, card.stats.measure) if t]
        texts += [t for f in card.stats.items for t in (f.value, f.label, f.note) if t]
    if card.checklist:
        texts += [t for t in [card.checklist.caption] if t] + card.checklist.items
    if card.case:
        texts += [t for t in [card.case.caption] if t] + [t for p in card.case.items for t in (p.label, p.text)]
    for phase in card.phases:
        texts += [t for t in (phase.label, phase.range, phase.text) if t] + [s.label for s in phase.steps]
    for panel in card.panels:
        texts += [panel.title] + ([panel.text] if panel.text else []) + panel.items
        texts += [cell for row in panel.rows for cell in row]
        texts += [t for e in panel.entries for t in (e.title, e.text, e.note) if t] + [i for e in panel.entries for i in e.items]
    texts += [chip.text for chip in card.chips]
    return texts


def write_card_png(svg: str, path, dpi: int = 200, font_css: str = "") -> None:
    """A PNG of the card (for a Word file) through WeasyPrint and ``pdftoppm``."""
    import subprocess
    import tempfile
    from pathlib import Path

    from weasyprint import HTML

    match = re.search(r'width="([\d.]+)" height="([\d.]+)"', svg)
    width, height = float(match.group(1)), float(match.group(2))
    html = (f'<!doctype html><html><head><meta charset="utf-8"><style>{font_css}@page {{ size: {width}pt {height}pt; margin: 0 }}'
            f"html, body {{ margin: 0 }} svg {{ display: block; width: {width}pt; height: {height}pt }}</style></head>"
            f"<body>{svg}</body></html>")
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        pdf = Path(folder) / "card.pdf"
        HTML(string=html).write_pdf(str(pdf))
        subprocess.run(["pdftoppm", "-png", "-r", str(dpi), "-singlefile", str(pdf), str(target.with_suffix(""))],
                       check=True, capture_output=True)
