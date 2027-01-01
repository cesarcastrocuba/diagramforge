"""A card as native Word content: shaded tables and paragraphs, never a picture.

``render_card_openxml`` returns WordprocessingML body elements (``w:tbl`` and ``w:p``) as one
string, ready for a raw ``openxml`` block in Pandoc or for any other DOCX writer. Every word of
the card stays text a reader can select, search, copy and edit; every shape is a table, so the
card reflows with the page and keeps the document's own body font. The colours are the card's
light scheme (a printed page). Links are left out: a raw block cannot add the relationships a
hyperlink needs, and the chips keep their text.
"""

from __future__ import annotations

import itertools
import zlib
import math
import re
from functools import cache
from typing import Iterable, List, Optional, Sequence
from xml.sax.saxutils import escape

from diagramforge.card import (
    PANELS,
    SCHEMES,
    CardDiagram,
    CardPanel,
    _hue,
    _resolve,
)

NAMESPACE = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
FULL = 5000  # a table width of 100 %, in fiftieths of a percent
TINTS = ("#E6F4F2", "#FDF1E1", "#EFEAFB", "#E8F5EC", "#FBE8F0", "#E8EEFB")


def _c(colour: str) -> str:
    return colour.lstrip("#").upper()


def _run(text: str, size: float = 10.0, bold: bool = False, colour: Optional[str] = None,
         caps: bool = False, italic: bool = False) -> str:
    props = []
    if bold:
        props.append("<w:b/><w:bCs/>")
    if italic:
        props.append("<w:i/><w:iCs/>")
    if caps:
        props.append("<w:caps/>")
    if colour:
        props.append(f'<w:color w:val="{_c(colour)}"/>')
    half = int(round(size * 2))
    props.append(f'<w:sz w:val="{half}"/><w:szCs w:val="{half}"/>')
    return f'<w:r><w:rPr>{"".join(props)}</w:rPr><w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def _p(runs: Iterable[str] | str, *, after: float = 0.0, before: float = 0.0, align: Optional[str] = None,
       keep: bool = True, line: float = 1.15) -> str:
    body = runs if isinstance(runs, str) else "".join(runs)
    props = ['<w:keepNext/>' if keep else "", '<w:keepLines/>',
             f'<w:spacing w:before="{int(before * 20)}" w:after="{int(after * 20)}" '
             f'w:line="{int(line * 240)}" w:lineRule="auto"/>']
    if align:
        props.append(f'<w:jc w:val="{align}"/>')
    return f'<w:p><w:pPr>{"".join(props)}</w:pPr>{body}</w:p>'


NIL = "".join(f'<w:{side} w:val="nil"/>' for side in ("top", "left", "bottom", "right"))


def _cell(content: str, width: int, *, fill: Optional[str] = None, span: int = 1, valign: str = "center",
          plain: bool = False, margin: float = 6.0) -> str:
    """One cell; ``plain`` drops its borders (the card's header, captions, chips and empty cells)."""
    props = [f'<w:tcW w:w="{width}" w:type="pct"/>']
    if span > 1:
        props.append(f'<w:gridSpan w:val="{span}"/>')
    if plain:
        props.append(f"<w:tcBorders>{NIL}</w:tcBorders>")
    if fill:
        props.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{_c(fill)}"/>')
    side = int(margin * 20)
    props.append(f'<w:tcMar><w:top w:w="{side}" w:type="dxa"/><w:left w:w="{int(side * 1.4)}" w:type="dxa"/>'
                 f'<w:bottom w:w="{side}" w:type="dxa"/><w:right w:w="{int(side * 1.4)}" w:type="dxa"/></w:tcMar>')
    props.append(f'<w:vAlign w:val="{valign}"/>')
    return f'<w:tc><w:tcPr>{"".join(props)}</w:tcPr>{content or _p("")}</w:tc>'


def _row(cells: Sequence[str], header: bool = False, height: Optional[float] = None) -> str:
    props = "<w:cantSplit/>" + ("<w:tblHeader/>" if header else "")
    if height is not None:
        props += f'<w:trHeight w:val="{int(height * 20)}" w:hRule="exact"/>'
    return f"<w:tr><w:trPr>{props}</w:trPr>{''.join(cells)}</w:tr>"


def _span(content: str, columns: int, **options) -> str:
    return _cell(content, FULL, span=columns, **options)


def _spacer(columns: int, points: float = 6.0, header: bool = False) -> str:
    tiny = '<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/></w:pPr></w:p>'
    return _row([_cell(tiny, FULL, span=columns, plain=True, margin=0)], header=header, height=points)


def _split(total: int, weights: Sequence[float]) -> List[int]:
    weight = sum(weights) or 1.0
    widths = [int(total * w / weight) for w in weights]
    widths[-1] += total - sum(widths)
    return widths


def _text_block(title: Optional[str], *rest: tuple, s) -> str:
    """A cell's paragraphs: a bold title, then each (text, colour, italic) under it."""
    paragraphs = []
    if title:
        paragraphs.append(_p(_run(title, 10.0, bold=True, colour=s["ink"]), after=2 if any(r[0] for r in rest) else 0))
    for text, colour, italic in rest:
        if text:
            paragraphs.append(_p(_run(text, 9.5, colour=colour, italic=italic), after=2))
    return "".join(paragraphs)


class Shape:
    """A main block as table rows: the grid's widths, the rows, the colour of its rules and the
    rows that repeat at the top of a page with the card's header (a table's column heads)."""

    def __init__(self, widths: Sequence[int], rows: List[str], border: str = "#FFFFFF",
                 heads: Optional[List[str]] = None, caption: Optional[str] = None):
        self.widths, self.rows, self.border, self.heads, self.caption = list(widths), rows, border, heads or [], caption


def _grid_table(card: CardDiagram, s) -> Shape:
    table = card.table
    columns = len(table.columns)
    longest = [max([len(row.cells[c]) for row in table.rows] + [len(table.columns[c])]) for c in range(columns)]
    widths = _split(FULL, [min(max(v, 12), 90) for v in longest])
    if columns > 1 and widths[0] < FULL // 5:  # the term column holds whole words
        rest = _split(FULL - FULL // 5, widths[1:])
        widths = [FULL - sum(rest)] + rest
    head = _row([_cell(_p(_run(name, 9.5, bold=True, colour=s["head_ink"])), w, fill=s["head"])
                 for name, w in zip(table.columns, widths)], header=True)
    rows = []
    for index, row in enumerate(table.rows):
        icon = _icon_run(_resolve(row.icon, row.cells[0]), 11.0, _hue(index, "light"))
        cells = [_cell(_p(icon + _run(row.cells[0], 9.5, bold=True, colour=s["ink"])), widths[0],
                       fill=TINTS[index % 6])]
        cells += [_cell(_p(_run(text, 9.5, colour=s["ink"])), w) for text, w in zip(row.cells[1:], widths[1:])]
        rows.append(_row(cells))
    return Shape(widths, rows, s["line"], [head], table.caption)


def _compare(card: CardDiagram, s) -> Shape:
    block = card.compare
    widths = _split(FULL, [1] * len(block.options))
    head = _row([_cell(_p(_icon_run(_resolve(o.icon, o.title), 11.0, "#FFFFFF")
                          + _run(o.title, 10.0, bold=True, colour="#FFFFFF")), w, fill=_hue(i, "light"))
                 for i, (o, w) in enumerate(zip(block.options, widths))], header=True)
    body = []
    for i, (option, w) in enumerate(zip(block.options, widths)):
        paragraphs = []
        for field in option.fields:
            paragraphs.append(_p(_run(field.label, 7.5, bold=True, colour=_hue(i, "light"), caps=True), after=1))
            paragraphs.append(_p(_run(field.text, 9.5, colour=s["ink"]), after=5))
        body.append(_cell("".join(paragraphs), w, fill=TINTS[i % 6], valign="top"))
    return Shape(widths, [_row(body)], heads=[head], caption=block.caption)


def _marked(items, s, *, marker, title=lambda item: None, text=lambda item: None, note=lambda item: None,
            filled: bool = True, left: int = 700, caption: Optional[str] = None) -> Shape:
    """Rows with a coloured marker cell on the left (a number, a time, a label, a box to tick)."""
    widths = [left, FULL - left]
    rows = []
    for index, item in enumerate(items):
        colour = _hue(index, "light")
        mark = marker(index, item)
        short = len(mark) < 5
        mark_cell = _cell(_p(_run(mark, 10.0 if short else 9.5, bold=True, colour="#FFFFFF" if filled else colour),
                             align="center" if short else None), widths[0], fill=colour if filled else None)
        body = _text_block(title(item), (text(item), s["ink"], False), (note(item), s["muted"], True), s=s)
        rows.append(_row([mark_cell, _cell(body, widths[1], fill=TINTS[index % 6] if filled else None)]))
    return Shape(widths, rows, "#FFFFFF" if filled else s["line"], caption=caption)


def _steps(card, s) -> Shape:
    block = card.steps
    return _marked(block.items, s, marker=lambda i, it: it.number or str(i + 1), title=lambda it: it.title,
                   text=lambda it: it.text, caption=block.caption)


def _timeline(card, s) -> Shape:
    block = card.timeline
    return _marked(block.items, s, marker=lambda i, it: it.when, title=lambda it: it.title,
                   text=lambda it: it.text, left=1300, caption=block.caption)


def _checklist(card, s) -> Shape:
    block = card.checklist
    return _marked(block.items, s, marker=lambda i, it: "\u2610", text=lambda it: it, filled=False,
                   caption=block.caption)


def _case(card, s) -> Shape:
    block = card.case
    return _marked(block.items, s, marker=lambda i, it: it.label, text=lambda it: it.text, left=1300,
                   caption=block.caption)


def _cycle(card, s) -> Shape:
    """The loop as numbered stops under its centre label, and a last line back to the first."""
    block = card.cycle
    shape = _marked(block.items, s, marker=lambda i, it: str(i + 1), text=lambda it: it, caption=block.caption)
    if block.centre:
        shape.rows.insert(0, _row([_span(_p(_run("\u21bb  " + block.centre, 11.0, bold=True, colour=s["head_ink"]),
                                            align="center"), 2, fill=s["head"])]))
    shape.rows.append(_row([_span(_p(_run(f"\u21bb  {len(block.items)} \u2192 1", 9.0, bold=True,
                                          colour=s["muted"]), align="right"), 2, plain=True, margin=2)]))
    return shape


def _levels(card, s) -> Shape:
    """A pyramid: one centred band per level, the top the narrowest, the base the full width."""
    block = card.levels
    count = len(block.items)
    steps = count - 1
    middle = int(FULL * 0.55)
    side = (FULL - middle) // (2 * steps)
    widths = [side] * steps + [FULL - 2 * side * steps] + [side] * steps
    rows = []
    for index, level in enumerate(block.items):
        colour = _hue(index, "light")
        content = _p(_run(level.label, 10.5, bold=True, colour="#FFFFFF"), align="center", after=1)
        if level.text:
            content += _p(_run(level.text, 9.0, colour="#FFFFFF"), align="center", after=1)
        if level.note:
            content += _p(_run(level.note, 8.5, colour="#FFFFFF", italic=True), align="center")
        empty = steps - index
        cells = [_cell("", side * empty, span=empty, plain=True)] if empty else []
        cells.append(_cell(content, FULL - 2 * side * empty, span=2 * index + 1, fill=colour))
        cells += [_cell("", side * empty, span=empty, plain=True)] if empty else []
        rows.append(_row(cells))
    return Shape(widths, rows, caption=block.caption)


def _stats(card, s) -> Shape:
    block = card.stats
    items = list(block.items)
    per_row = 4 if len(items) > 4 else len(items)
    widths = _split(FULL, [1] * per_row)
    rows = []
    if block.measure:
        rows.append(_row([_span(_p(_run(block.measure, 9.0, colour=s["muted"])), per_row, plain=True, margin=2)]))
    for start in range(0, len(items), per_row):
        cells = []
        for offset, figure in enumerate(items[start:start + per_row]):
            index = start + offset
            content = (_p(_run(figure.value, 20.0, bold=True, colour=_hue(index, "light")), after=2, line=1.0)
                       + _p(_run(figure.label, 9.5, bold=True, colour=s["ink"]), after=2))
            if figure.note:
                content += _p(_run(figure.note, 8.5, colour=s["muted"]))
            cells.append(_cell(content, widths[offset], fill=TINTS[index % 6], valign="top"))
        missing = per_row - len(cells)
        if missing:
            cells.append(_cell("", sum(widths[len(cells):]), span=missing, plain=True))
        rows.append(_row(cells))
    return Shape(widths, rows, caption=block.caption)


def _phases(card, s) -> Shape:
    widths = [1500, FULL - 1500]
    rows = []
    number = 0
    for index, phase in enumerate(card.phases):
        colour = _hue(index, "light")
        left = _p(_run(phase.label, 10.0, bold=True, colour="#FFFFFF"), after=1)
        if phase.range:
            left += _p(_run(phase.range, 8.5, colour="#FFFFFF"), after=1)
        if phase.text:
            left += _p(_run(phase.text, 8.5, colour="#FFFFFF"))
        steps = []
        for step in phase.steps:
            number += 1
            steps.append(_p([_run(f"{step.number or number}  ", 9.5, bold=True, colour=colour),
                             _icon_run(_resolve(step.icon, step.label), 10.0, colour),
                             _run(step.label, 9.5, colour=s["ink"])], after=2))
        rows.append(_row([_cell(left, widths[0], fill=colour, valign="top"),
                          _cell("".join(steps), widths[1], fill=TINTS[index % 6], valign="top")]))
    return Shape(widths, rows)


def _panel_rows(panel: CardPanel, columns: int, s) -> List[str]:
    icon, light, _, _, _ = PANELS[panel.kind]
    body = []
    if panel.text:
        body.append(_p(_run(panel.text, 9.5, colour=s["ink"]), after=3))
    for number, item in enumerate(panel.items, 1):
        mark = f"{number}. " if panel.kind == "outcomes" else "\u2022 "
        body.append(_p([_run(mark, 9.5, bold=True, colour=light), _run(item, 9.5, colour=s["ink"])], after=2))
    for entry in panel.entries:
        detail = " · ".join(entry.items) if entry.items else (entry.text or "")
        body.append(_p([_run((f"{entry.note} " if entry.note else "") + entry.title + (" " if detail else ""), 9.5,
                             bold=True, colour=s["ink"]), _run(detail, 9.5, colour=s["ink"])], after=2))
    for row in panel.rows:
        body.append(_p([_run(row[0] + ": ", 9.5, bold=True, colour=s["ink"])]
                       + [_run(" ".join(row[1:]), 9.5, colour=s["ink"])], after=2))
    return [_spacer(columns, 8),
            _row([_span(_p(_icon_run(icon, 11.0, "#FFFFFF") + _run(panel.title, 10.0, bold=True, colour="#FFFFFF")),
                        columns, fill=light, plain=True)]),
            _row([_span("".join(body), columns, fill=s["panel"], plain=True)])]


def _header(card: CardDiagram, s) -> str:
    parts = []
    if card.eyebrow:
        parts.append(_p(_run(card.eyebrow, 8.0, bold=True, colour=s["head_ink"], caps=True), after=2))
    icon = _icon_run(_resolve(card.icon, card.title), 18.0, s["head_ink"]) if card.icon else ""
    parts.append(_p(icon + _run(card.title, 18.0, bold=True, colour=s["head_ink"]), after=2 if card.subtitle else 0,
                    line=1.0))
    if card.subtitle:
        parts.append(_p(_run(card.subtitle, 10.5, colour=s["head_ink"])))
    return "".join(parts)


def _chips(card: CardDiagram, s) -> str:
    if not card.chips:
        return ""
    runs = []
    if card.chips_label:
        runs.append(_icon_run("book-half", 11.0, s["muted"]))
        runs.append(_run(card.chips_label + "   ", 9.0, bold=True, colour=s["muted"]))
    # Each section is a tag: a tinted run with a border of the same tint, so it reads as a label and a
    # line break never falls inside it (no-break spaces).
    tag = (f'<w:bdr w:val="single" w:sz="4" w:space="1" w:color="{_c(s["chip"])}"/>'
           f'<w:shd w:val="clear" w:color="auto" w:fill="{_c(s["chip"])}"/>')
    for index, chip in enumerate(card.chips):
        text = _run("\u00a0" + chip.text.replace(" ", "\u00a0") + "\u00a0", 8.5, bold=True, colour=s["chip_ink"])
        runs.append(text.replace("<w:rPr>", f"<w:rPr>{tag}", 1))
        if index < len(card.chips) - 1:
            runs.append(_run("   ", 8.5))
    return _p(runs, before=4, after=2, line=1.7)


MAIN = {"compare": _compare, "steps": _steps, "levels": _levels, "cycle": _cycle, "timeline": _timeline,
        "stats": _stats, "checklist": _checklist, "case": _case}


def render_card_openxml(card: CardDiagram) -> str:
    """The card as one Word table, for a printed page: the header, the main shape, the panels, the
    chips and the footer are its rows. A row never splits, and the header rows (with a table's
    column heads) repeat at the top of the next page, so the header is never left alone at the
    foot of a page: a page break cannot fall between a heading and the table it introduces."""
    global _SHAPE_IDS
    _SHAPE_IDS = itertools.count(1 + zlib.crc32(card.title.encode("utf-8")) % 9000 * 100)
    s = SCHEMES["light"]
    if card.type == "process":
        shape = _phases(card, s)
    elif card.table:
        shape = _grid_table(card, s)
    else:
        shape = next((render(card, s) for name, render in MAIN.items() if getattr(card, name) is not None),
                     Shape([FULL], []))
    columns = len(shape.widths)
    top = [_row([_span(_header(card, s), columns, fill=s["head"], plain=True, margin=9)], header=True),
           _spacer(columns, 8, header=True)]
    if shape.caption:
        top.append(_row([_span(_p(_run(shape.caption, 10.0, bold=True, colour=s["muted"])), columns, plain=True,
                               margin=2)], header=True))
    rows = top + shape.heads + shape.rows
    for panel in card.panels:
        rows += _panel_rows(panel, columns, s)
    grid = "".join(f'<w:gridCol w:w="{max(1, int(w * 96 / 50))}"/>' for w in shape.widths)
    line = f'w:val="single" w:sz="6" w:space="0" w:color="{_c(shape.border)}"'
    borders = "".join(f"<w:{side} {line}/>" for side in ("top", "left", "bottom", "right", "insideH", "insideV"))
    props = (f'<w:tblW w:w="{FULL}" w:type="pct"/><w:jc w:val="center"/>'
             f"<w:tblBorders>{borders}</w:tblBorders>"
             '<w:tblLayout w:type="fixed"/>'
             '<w:tblLook w:firstRow="0" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" w:noHBand="1" w:noVBand="1"/>')
    table = f"<w:tbl><w:tblPr>{props}</w:tblPr><w:tblGrid>{grid}</w:tblGrid>{''.join(rows)}</w:tbl>"
    # The chips and the footer follow the table as paragraphs: as rows they could be left alone on
    # the next page under the repeated header. A paragraph after the table also keeps Word from
    # merging it with a table that follows the card.
    tail = _chips(card, s)
    if card.footer:
        tail += _p(_run(card.footer, 8.0, colour=s["muted"]), before=2, align="right", keep=False)
    return table + (tail or _p("", keep=False))


# -- icons as Word shapes ---------------------------------------------------------------------------

WPS = "http://schemas.microsoft.com/office/word/2010/wordprocessingShape"
_NUMBER = re.compile(r"[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?")
_TOKEN = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?")


def _arc_curves(x1, y1, rx, ry, angle, large, sweep, x2, y2):
    """An SVG elliptical arc as cubic curves (the endpoint parameterisation, SVG 1.1 F.6)."""
    if rx == 0 or ry == 0 or (x1 == x2 and y1 == y2):
        return [((x1, y1), (x2, y2), (x2, y2))] if (x1, y1) != (x2, y2) else []
    rx, ry = abs(rx), abs(ry)
    phi = math.radians(angle)
    cos, sin = math.cos(phi), math.sin(phi)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p, y1p = cos * dx + sin * dy, -sin * dx + cos * dy
    scale = (x1p ** 2) / (rx ** 2) + (y1p ** 2) / (ry ** 2)
    if scale > 1:
        rx, ry = rx * math.sqrt(scale), ry * math.sqrt(scale)
    num = rx ** 2 * ry ** 2 - rx ** 2 * y1p ** 2 - ry ** 2 * x1p ** 2
    den = rx ** 2 * y1p ** 2 + ry ** 2 * x1p ** 2
    factor = math.sqrt(max(0.0, num / den)) if den else 0.0
    if large == sweep:
        factor = -factor
    cxp, cyp = factor * rx * y1p / ry, -factor * ry * x1p / rx
    cx = cos * cxp - sin * cyp + (x1 + x2) / 2
    cy = sin * cxp + cos * cyp + (y1 + y2) / 2

    def angle_of(ux, uy, vx, vy):
        value = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
        return value

    start = angle_of(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    delta = angle_of((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not sweep and delta > 0:
        delta -= 2 * math.pi
    elif sweep and delta < 0:
        delta += 2 * math.pi
    pieces = max(1, math.ceil(abs(delta) / (math.pi / 2)))
    step = delta / pieces
    k = 4 / 3 * math.tan(step / 4)
    curves = []
    for index in range(pieces):
        a1, a2 = start + index * step, start + (index + 1) * step

        def point(a):
            x, y = rx * math.cos(a), ry * math.sin(a)
            return cos * x - sin * y + cx, sin * x + cos * y + cy

        def tangent(a):
            x, y = -rx * math.sin(a), ry * math.cos(a)
            return cos * x - sin * y, sin * x + cos * y

        p1, p2 = point(a1), point(a2)
        t1, t2 = tangent(a1), tangent(a2)
        curves.append(((p1[0] + k * t1[0], p1[1] + k * t1[1]), (p2[0] - k * t2[0], p2[1] - k * t2[1]), p2))
    return curves


def path_commands(d: str) -> List[tuple]:
    """An SVG path as absolute ("M", p), ("L", p), ("C", c1, c2, p) and ("Z",) commands."""
    tokens = _TOKEN.findall(d)
    out: List[tuple] = []
    index, command = 0, None
    x = y = start_x = start_y = 0.0
    last_control = None
    last_quad = None

    def number():
        nonlocal index
        value = float(tokens[index])
        index += 1
        return value

    def flag():
        # Arc flags may be written without separators ("a.5.5 0 0 1 ..." or "011"): take one digit.
        nonlocal index
        token = tokens[index]
        if len(token) > 1 and token[0] in "01" and not token.startswith(("0.", "1.")):
            tokens[index] = token[1:]
            return float(token[0])
        index += 1
        return float(token)

    while index < len(tokens):
        if re.fullmatch(r"[A-Za-z]", tokens[index]):
            command = tokens[index]
            index += 1
            if command in "Zz":
                out.append(("Z",))
                x, y = start_x, start_y
                last_control = last_quad = None
                continue
        relative = command.islower()
        kind = command.upper()
        ox, oy = (x, y) if relative else (0.0, 0.0)
        if kind == "M":
            x, y = number() + ox, number() + oy
            start_x, start_y = x, y
            out.append(("M", (x, y)))
            command = "l" if relative else "L"
            last_control = last_quad = None
        elif kind == "L":
            x, y = number() + ox, number() + oy
            out.append(("L", (x, y)))
            last_control = last_quad = None
        elif kind == "H":
            x = number() + (x if relative else 0.0)
            out.append(("L", (x, y)))
            last_control = last_quad = None
        elif kind == "V":
            y = number() + (y if relative else 0.0)
            out.append(("L", (x, y)))
            last_control = last_quad = None
        elif kind == "C":
            c1 = (number() + ox, number() + oy)
            c2 = (number() + ox, number() + oy)
            x, y = number() + ox, number() + oy
            out.append(("C", c1, c2, (x, y)))
            last_control, last_quad = c2, None
        elif kind == "S":
            c1 = (2 * x - last_control[0], 2 * y - last_control[1]) if last_control else (x, y)
            c2 = (number() + ox, number() + oy)
            x0, y0 = x, y
            x, y = number() + ox, number() + oy
            del x0, y0
            out.append(("C", c1, c2, (x, y)))
            last_control, last_quad = c2, None
        elif kind in "QT":
            if kind == "Q":
                q = (number() + ox, number() + oy)
            else:
                q = (2 * x - last_quad[0], 2 * y - last_quad[1]) if last_quad else (x, y)
            end = (number() + ox, number() + oy)
            c1 = (x + 2 / 3 * (q[0] - x), y + 2 / 3 * (q[1] - y))
            c2 = (end[0] + 2 / 3 * (q[0] - end[0]), end[1] + 2 / 3 * (q[1] - end[1]))
            out.append(("C", c1, c2, end))
            x, y = end
            last_quad, last_control = q, None
        elif kind == "A":
            rx, ry, rotation = number(), number(), number()
            large, sweep = flag(), flag()
            end = (number() + ox, number() + oy)
            for c1, c2, p in _arc_curves(x, y, rx, ry, rotation, large, sweep, *end):
                out.append(("C", c1, c2, p))
            x, y = end
            last_control = last_quad = None
        else:  # pragma: no cover - the pack holds only the commands above
            raise ValueError(f"unsupported path command {command}")
    return out


@cache
def _icon_geometry(name: str) -> str:
    """The icon's paths as one DrawingML custom geometry on a 16 x 16 grid (in thousandths)."""
    from diagramforge.card import icon_path

    path = icon_path(name)
    if path is None:
        return ""
    svg = path.read_text(encoding="utf-8")
    commands = []
    for d in re.findall(r'\sd="([^"]+)"', svg):
        commands += path_commands(d)

    def pt(p):
        return f'<a:pt x="{int(round(p[0] * 1000))}" y="{int(round(p[1] * 1000))}"/>'

    parts = []
    for command in commands:
        if command[0] == "M":
            parts.append(f"<a:moveTo>{pt(command[1])}</a:moveTo>")
        elif command[0] == "L":
            parts.append(f"<a:lnTo>{pt(command[1])}</a:lnTo>")
        elif command[0] == "C":
            parts.append(f"<a:cubicBezTo>{pt(command[1])}{pt(command[2])}{pt(command[3])}</a:cubicBezTo>")
        else:
            parts.append("<a:close/>")
    return ('<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/>'
            f'<a:pathLst><a:path w="16000" h="16000">{"".join(parts)}</a:path></a:pathLst></a:custGeom>')


_SHAPE_IDS = itertools.count(1)  # reset per card from its title, so the same card gives the same XML


def _icon_run(name: Optional[str], size: float, colour: str) -> str:
    """A concept icon as an inline Word shape (vector, recoloured), followed by a space."""
    geometry = _icon_geometry(name) if name else ""
    if not geometry:
        return ""
    emu = int(size * 12700)
    shape_id = 880000 + next(_SHAPE_IDS)
    return (
        '<w:r><w:rPr><w:position w:val="-4"/></w:rPr><w:drawing>'
        f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{emu}" cy="{emu}"/>'
        f'<wp:docPr id="{shape_id}" name="Icon {escape(name)}" descr=""/>'
        '<a:graphic><a:graphicData uri="http://schemas.microsoft.com/office/word/2010/wordprocessingShape">'
        f'<wps:wsp xmlns:wps="{WPS}"><wps:cNvSpPr/><wps:spPr>'
        f'<a:xfrm><a:off x="0" y="0"/><a:ext cx="{emu}" cy="{emu}"/></a:xfrm>{geometry}'
        f'<a:solidFill><a:srgbClr val="{_c(colour)}"/></a:solidFill><a:ln><a:noFill/></a:ln></wps:spPr>'
        '<wps:bodyPr/></wps:wsp></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>'
        + _run("\u2002", size * 0.6)
    )


# -- the card drawn with Word shapes (the same drawing as the PDF) ---------------------------------

WPG = "http://schemas.microsoft.com/office/word/2010/wordprocessingGroup"
EMU = 12700  # EMU per point
_SVG = "{http://www.w3.org/2000/svg}"


def _colour(value: Optional[str]) -> Optional[tuple]:
    """(RRGGBB, alpha in thousandths of a percent) from #RGB, #RRGGBB or #RRGGBBAA; None for none."""
    if not value or value == "none":
        return None
    value = value.lstrip("#")
    if len(value) == 3:
        value = "".join(c * 2 for c in value)
    alpha = int(value[6:8], 16) * 100000 // 255 if len(value) == 8 else 100000
    return value[:6].upper(), alpha


def _solid(colour: tuple) -> str:
    """A solid fill. A see-through tint is mixed with the white page here, because Word can paint
    a transparent fill in a drawing group black; every colour written is opaque."""
    rgb, alpha = colour
    if alpha < 100000:
        share = alpha / 100000
        rgb = "".join(f"{round(int(rgb[i:i + 2], 16) * share + 255 * (1 - share)):02X}" for i in (0, 2, 4))
    return f'<a:solidFill><a:srgbClr val="{rgb}"/></a:solidFill>'


class _Drawing:
    """Collects the shapes of one card as children of a Word drawing group, in card points."""

    def __init__(self, first_id: int):
        self.shapes: List[str] = []
        self.ids = itertools.count(first_id)
        self.paragraph: Optional[dict] = None

    def _frame(self, x: float, y: float, w: float, h: float, flip: str = "") -> str:
        return (f'<a:xfrm{flip}><a:off x="{int(round(x * EMU))}" y="{int(round(y * EMU))}"/>'
                f'<a:ext cx="{max(1, int(round(w * EMU)))}" cy="{max(1, int(round(h * EMU)))}"/></a:xfrm>')

    def _line_props(self, stroke: Optional[tuple], width: float, dash: bool = False, round_cap: bool = False) -> str:
        if not stroke or width <= 0:
            return "<a:ln><a:noFill/></a:ln>"
        cap = ' cap="rnd"' if round_cap else ""
        dashed = '<a:prstDash val="sysDot"/>' if dash else ""
        return f'<a:ln w="{int(width * EMU)}"{cap}>{_solid(stroke)}{dashed}</a:ln>'

    def shape(self, x, y, w, h, geometry: str, fill, stroke, width=0.0, dash=False, round_cap=False) -> None:
        number = next(self.ids)
        fill_xml = _solid(fill) if fill else "<a:noFill/>"
        self.shapes.append(
            f'<wps:wsp><wps:cNvPr id="{number}" name="Shape {number}"/><wps:cNvSpPr/><wps:spPr>'
            f"{self._frame(x, y, w, h)}{geometry}{fill_xml}{self._line_props(stroke, width, dash, round_cap)}"
            '</wps:spPr><wps:bodyPr/></wps:wsp>')

    def path(self, commands: List[tuple], fill, stroke, width=0.0, dash=False, round_cap=False) -> None:
        points = [p for c in commands for p in c[1:]]
        if not points:
            return
        left, top = min(p[0] for p in points), min(p[1] for p in points)
        right, bottom = max(p[0] for p in points), max(p[1] for p in points)
        w, h = max(right - left, 0.01), max(bottom - top, 0.01)

        def pt(p):
            return f'<a:pt x="{int(round((p[0] - left) * EMU))}" y="{int(round((p[1] - top) * EMU))}"/>'

        parts = []
        for c in commands:
            if c[0] == "M":
                parts.append(f"<a:moveTo>{pt(c[1])}</a:moveTo>")
            elif c[0] == "L":
                parts.append(f"<a:lnTo>{pt(c[1])}</a:lnTo>")
            elif c[0] == "C":
                parts.append(f"<a:cubicBezTo>{pt(c[1])}{pt(c[2])}{pt(c[3])}</a:cubicBezTo>")
            else:
                parts.append("<a:close/>")
        fill_attr = "" if fill else ' fill="none"'
        geometry = ('<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/>'
                    f'<a:pathLst><a:path w="{max(1, int(round(w * EMU)))}" h="{max(1, int(round(h * EMU)))}"'
                    f'{fill_attr}>{"".join(parts)}</a:path></a:pathLst></a:custGeom>')
        self.shape(left, top, w, h, geometry, fill, stroke, width, dash, round_cap)

    def line(self, anchor_x: float, top: float, width: float, height: float, line: str, size: float,
             colour: tuple, bold: bool, align: str) -> None:
        """One line of the card's text. Lines that continue the same paragraph (same place, size,
        weight and colour, one line height apart) join it, so a paragraph is one text box."""
        key = (round(anchor_x, 1), round(size, 2), colour, bold, align)
        last = self.paragraph
        if last and last["key"] == key and abs(top - last["top"] - last["height"] * len(last["lines"])) < size * 0.3:
            last["lines"].append(line)
            last["width"] = max(last["width"], width)
            return
        self.flush()
        self.paragraph = {"key": key, "x": anchor_x, "top": top, "width": width, "height": height,
                          "lines": [line], "size": size, "colour": colour, "bold": bold, "align": align}

    def flush(self) -> None:
        p, self.paragraph = self.paragraph, None
        if not p:
            return
        many = len(p["lines"]) > 1
        # A paragraph wraps at the width its longest line takes in the PDF, so it stays inside its box;
        # a single line does not wrap and gets room for a fallback font wider than Inter.
        w = p["width"] * 1.02 + 2 if many else p["width"] * 1.12 + 2
        h = p["height"] * len(p["lines"])
        left = p["x"] if p["align"] == "left" else p["x"] - w / 2 if p["align"] == "center" else p["x"] - w
        self.text(left, p["top"], w, h, " ".join(p["lines"]), p["size"], p["colour"], p["bold"], p["align"],
                  p["height"], wrap=many)

    def text(self, x, y, w, h, line: str, size: float, colour: tuple, bold: bool, align: str,
             line_height: Optional[float] = None, wrap: bool = False) -> None:
        number = next(self.ids)
        half = int(round(size * 2))
        weight = "<w:b/><w:bCs/>" if bold else ""
        run = (f'<w:r><w:rPr><w:rFonts w:ascii="Inter" w:hAnsi="Inter" w:cs="Inter"/>{weight}'
               f'<w:color w:val="{colour[0]}"/><w:sz w:val="{half}"/><w:szCs w:val="{half}"/></w:rPr>'
               f'<w:t xml:space="preserve">{escape(line)}</w:t></w:r>')
        paragraph = (f'<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="{int(round((line_height or h) * 20))}" '
                     f'w:lineRule="exact"/><w:jc w:val="{align}"/></w:pPr>{run}</w:p>')
        self.shapes.append(
            f'<wps:wsp><wps:cNvPr id="{number}" name="Text {number}"/><wps:cNvSpPr txBox="1"/><wps:spPr>'
            f'{self._frame(x, y, w, h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/>'
            '<a:ln><a:noFill/></a:ln></wps:spPr>'
            f"<wps:txbx><w:txbxContent>{paragraph}</w:txbxContent></wps:txbx>"
            f'<wps:bodyPr rot="0" vert="horz" wrap="{"square" if wrap else "none"}" lIns="0" tIns="0" rIns="0" bIns="0" anchor="t" '
            'anchorCtr="0"><a:noAutofit/></wps:bodyPr></wps:wsp>')


def _number(value: Optional[str], default: float = 0.0) -> float:
    try:
        return float(value) if value is not None else default
    except ValueError:
        return default


def _walk(element, drawing: _Drawing, dx: float, dy: float, scale: float, inherited_fill: Optional[str]) -> None:
    from diagramforge.card import text_width

    for child in element:
        tag = child.tag.replace(_SVG, "") if isinstance(child.tag, str) else ""
        fill_value = child.get("fill", inherited_fill)
        if tag != "text":
            drawing.flush()
        if tag in ("g", "a"):
            _walk(child, drawing, dx, dy, scale, fill_value)
        elif tag == "svg":  # an icon: its own 16 x 16 grid at (x, y)
            size = _number(child.get("width"))
            _walk(child, drawing, dx + _number(child.get("x")) * scale, dy + _number(child.get("y")) * scale,
                  scale * size / 16.0, fill_value)
        elif tag in ("title", "style", "clipPath", "defs"):
            continue
        else:
            fill = _colour(fill_value)
            stroke = _colour(child.get("stroke"))
            width = _number(child.get("stroke-width"), 1.0 if stroke else 0.0) * scale
            dash = child.get("stroke-dasharray") is not None
            round_cap = child.get("stroke-linecap") == "round"

            def at(px, py):
                return dx + px * scale, dy + py * scale

            if tag == "rect":
                x, y = at(_number(child.get("x")), _number(child.get("y")))
                w, h = _number(child.get("width")) * scale, _number(child.get("height")) * scale
                radius = _number(child.get("rx")) * scale
                if radius > 0:
                    adjust = int(min(50000, radius / max(min(w, h), 0.01) * 100000))
                    geometry = f'<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val {adjust}"/></a:avLst></a:prstGeom>'
                else:
                    geometry = '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
                drawing.shape(x, y, w, h, geometry, fill, stroke, width)
            elif tag == "circle":
                cx, cy = at(_number(child.get("cx")), _number(child.get("cy")))
                r = _number(child.get("r")) * scale
                drawing.shape(cx - r, cy - r, 2 * r, 2 * r, '<a:prstGeom prst="ellipse"><a:avLst/></a:prstGeom>',
                              fill, stroke, width)
            elif tag == "line":
                p1 = at(_number(child.get("x1")), _number(child.get("y1")))
                p2 = at(_number(child.get("x2")), _number(child.get("y2")))
                drawing.path([("M", p1), ("L", p2)], None, stroke, width, dash, round_cap)
            elif tag == "polygon":
                values = [float(v) for v in re.findall(r"[-+]?\d*\.?\d+", child.get("points", ""))]
                points = [at(values[i], values[i + 1]) for i in range(0, len(values) - 1, 2)]
                if points:
                    drawing.path([("M", points[0])] + [("L", p) for p in points[1:]] + [("Z",)], fill, stroke, width)
            elif tag == "path":
                commands = []
                for c in path_commands(child.get("d", "")):
                    commands.append((c[0],) + tuple(at(*p) for p in c[1:]))
                drawing.path(commands, fill if fill_value != "none" else None, stroke, width, dash, round_cap)
            elif tag == "text":
                size = _number(child.get("font-size"), 10.0) * scale
                weight = child.get("font-weight", "400")
                bold = weight in ("600", "700", "bold")
                line = "".join(child.itertext())
                anchor = child.get("text-anchor", "start")
                x, baseline = at(_number(child.get("x")), _number(child.get("y")))
                measured = text_width(line, size / scale, "bold" if weight == "700" else
                                      "semibold" if weight == "600" else "regular") * scale
                h = size * 1.36
                top = baseline - size * 0.95 - (h - size * 1.2) / 2
                align = {"start": "left", "middle": "center", "end": "right"}[anchor]
                drawing.line(x, top, measured, h, line, size, fill or ("0F172A", 100000), bold, align)


def render_card_drawing(card: CardDiagram, max_width_pt: float, max_height_pt: Optional[float] = None) -> str:
    """The card as one inline Word drawing: a group of native shapes and text boxes laid out exactly
    as the PDF's picture (the light scheme, no background), scaled to ``max_width_pt`` and, when
    given, down to ``max_height_pt``. Every word stays editable text; nothing is a picture."""
    from lxml import etree

    from diagramforge.card import render_card_svg

    svg = render_card_svg(card, "light", id_prefix="word", background=False)
    root = etree.fromstring(svg.encode("utf-8"))
    width, height = _number(root.get("width")), _number(root.get("height"))
    factor = min(1.0, max_width_pt / width) if max_width_pt else 1.0
    if max_height_pt and height * factor > max_height_pt:
        factor = max_height_pt / height
    # Shapes are placed at their printed size: Word scales a group's shapes but not the text in them.
    drawing = _Drawing(1 + zlib.crc32(card.title.encode("utf-8")) % 9000 * 1000)
    _walk(root, drawing, 0.0, 0.0, factor, root.get("fill"))
    drawing.flush()
    cx, cy = int(width * factor * EMU), int(height * factor * EMU)
    group_id = next(drawing.ids)
    from diagramforge.card import describe

    return (
        '<w:p><w:pPr><w:keepNext/><w:spacing w:before="0" w:after="120"/><w:jc w:val="center"/></w:pPr><w:r><w:drawing>'
        f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
        f'<wp:docPr id="{group_id}" name="Card {group_id}" descr="{escape(describe(card), {chr(34): "&quot;"})}"/>'
        '<a:graphic><a:graphicData uri="http://schemas.microsoft.com/office/word/2010/wordprocessingGroup">'
        f'<wpg:wgp xmlns:wpg="{WPG}" xmlns:wps="{WPS}"><wpg:cNvGrpSpPr/><wpg:grpSpPr>'
        f'<a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/><a:chOff x="0" y="0"/>'
        f'<a:chExt cx="{cx}" cy="{cy}"/></a:xfrm></wpg:grpSpPr>'
        + "".join(drawing.shapes) +
        "</wpg:wgp></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>"
    )
