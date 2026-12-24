"""A card as native Word content: shaded tables and paragraphs, never a picture.

``render_card_openxml`` returns WordprocessingML body elements (``w:tbl`` and ``w:p``) as one
string, ready for a raw ``openxml`` block in Pandoc or for any other DOCX writer. Every word of
the card stays text a reader can select, search, copy and edit; every shape is a table, so the
card reflows with the page and keeps the document's own body font. The colours are the card's
light scheme (a printed page). Links are left out: a raw block cannot add the relationships a
hyperlink needs, and the chips keep their text.
"""

from __future__ import annotations

from typing import Iterable, List, Optional, Sequence
from xml.sax.saxutils import escape

from diagramforge.card import (
    PANELS,
    SCHEMES,
    CardDiagram,
    CardPanel,
    _hue,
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
        cells = [_cell(_p(_run(row.cells[0], 9.5, bold=True, colour=s["ink"])), widths[0], fill=TINTS[index % 6])]
        cells += [_cell(_p(_run(text, 9.5, colour=s["ink"])), w) for text, w in zip(row.cells[1:], widths[1:])]
        rows.append(_row(cells))
    return Shape(widths, rows, s["line"], [head], table.caption)


def _compare(card: CardDiagram, s) -> Shape:
    block = card.compare
    widths = _split(FULL, [1] * len(block.options))
    head = _row([_cell(_p(_run(o.title, 10.0, bold=True, colour="#FFFFFF")), w, fill=_hue(i, "light"))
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
                             _run(step.label, 9.5, colour=s["ink"])], after=2))
        rows.append(_row([_cell(left, widths[0], fill=colour, valign="top"),
                          _cell("".join(steps), widths[1], fill=TINTS[index % 6], valign="top")]))
    return Shape(widths, rows)


def _panel_rows(panel: CardPanel, columns: int, s) -> List[str]:
    _, light, _, _, _ = PANELS[panel.kind]
    body = []
    if panel.text:
        body.append(_p(_run(panel.text, 9.5, colour=s["ink"]), after=3))
    for number, item in enumerate(panel.items, 1):
        mark = f"{number}. " if panel.kind == "outcomes" else "\u2022 "
        body.append(_p([_run(mark, 9.5, bold=True, colour=light), _run(item, 9.5, colour=s["ink"])], after=2))
    for row in panel.rows:
        body.append(_p([_run(row[0] + ": ", 9.5, bold=True, colour=s["ink"])]
                       + [_run(" ".join(row[1:]), 9.5, colour=s["ink"])], after=2))
    return [_spacer(columns, 8),
            _row([_span(_p(_run(panel.title, 10.0, bold=True, colour="#FFFFFF")), columns, fill=light, plain=True)]),
            _row([_span("".join(body), columns, fill=s["panel"], plain=True)])]


def _header(card: CardDiagram, s) -> str:
    parts = []
    if card.eyebrow:
        parts.append(_p(_run(card.eyebrow, 8.0, bold=True, colour=s["head_ink"], caps=True), after=2))
    parts.append(_p(_run(card.title, 18.0, bold=True, colour=s["head_ink"]), after=2 if card.subtitle else 0, line=1.0))
    if card.subtitle:
        parts.append(_p(_run(card.subtitle, 10.5, colour=s["head_ink"])))
    return "".join(parts)


def _chips(card: CardDiagram, s) -> str:
    if not card.chips:
        return ""
    runs = []
    if card.chips_label:
        runs.append(_run(card.chips_label + "  ", 9.0, bold=True, colour=s["muted"]))
    for index, chip in enumerate(card.chips):
        text = _run("\u00a0" + chip.text + "\u00a0", 8.5, bold=True, colour=s["chip_ink"])
        runs.append(text.replace("<w:rPr>", f'<w:rPr><w:shd w:val="clear" w:color="auto" w:fill="{_c(s["chip"])}"/>', 1))
        if index < len(card.chips) - 1:
            runs.append(_run("  ", 8.5))
    return _p(runs, before=4, after=2, line=1.5)


MAIN = {"compare": _compare, "steps": _steps, "levels": _levels, "cycle": _cycle, "timeline": _timeline,
        "stats": _stats, "checklist": _checklist, "case": _case}


def render_card_openxml(card: CardDiagram) -> str:
    """The card as one Word table, for a printed page: the header, the main shape, the panels, the
    chips and the footer are its rows. A row never splits, and the header rows (with a table's
    column heads) repeat at the top of the next page, so the header is never left alone at the
    foot of a page: a page break cannot fall between a heading and the table it introduces."""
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
    chips = _chips(card, s)
    if chips:
        rows.append(_row([_span(chips, columns, plain=True, margin=2)]))
    if card.footer:
        rows.append(_row([_span(_p(_run(card.footer, 8.0, colour=s["muted"]), align="right"), columns, plain=True,
                                margin=2)]))
    grid = "".join(f'<w:gridCol w:w="{max(1, int(w * 96 / 50))}"/>' for w in shape.widths)
    line = f'w:val="single" w:sz="6" w:space="0" w:color="{_c(shape.border)}"'
    borders = "".join(f"<w:{side} {line}/>" for side in ("top", "left", "bottom", "right", "insideH", "insideV"))
    props = (f'<w:tblW w:w="{FULL}" w:type="pct"/><w:jc w:val="center"/>'
             f"<w:tblBorders>{borders}</w:tblBorders>"
             '<w:tblLayout w:type="fixed"/>'
             '<w:tblLook w:firstRow="0" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" w:noHBand="1" w:noVBand="1"/>')
    table = f"<w:tbl><w:tblPr>{props}</w:tblPr><w:tblGrid>{grid}</w:tblGrid>{''.join(rows)}</w:tbl>"
    # A paragraph after the table: Word merges two tables that touch, and a card is often followed by one.
    return table + _p("", keep=False)
