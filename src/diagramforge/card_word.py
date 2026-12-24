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


def _cell(content: str, width: int, *, fill: Optional[str] = None, span: int = 1, valign: str = "center",
          borders: Optional[str] = None, margin: float = 6.0) -> str:
    props = [f'<w:tcW w:w="{width}" w:type="pct"/>']
    if span > 1:
        props.append(f'<w:gridSpan w:val="{span}"/>')
    if borders is not None:
        props.append(f"<w:tcBorders>{borders}</w:tcBorders>")
    if fill:
        props.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{_c(fill)}"/>')
    side = int(margin * 20)
    props.append(f'<w:tcMar><w:top w:w="{side}" w:type="dxa"/><w:left w:w="{int(side * 1.4)}" w:type="dxa"/>'
                 f'<w:bottom w:w="{side}" w:type="dxa"/><w:right w:w="{int(side * 1.4)}" w:type="dxa"/></w:tcMar>')
    props.append(f'<w:vAlign w:val="{valign}"/>')
    return f'<w:tc><w:tcPr>{"".join(props)}</w:tcPr>{content or _p("")}</w:tc>'


def _row(cells: Sequence[str], header: bool = False) -> str:
    props = "<w:cantSplit/>" + ("<w:tblHeader/>" if header else "")
    return f"<w:tr><w:trPr>{props}</w:trPr>{''.join(cells)}</w:tr>"


def _borders(colour: Optional[str], size: int = 6, inside: bool = True) -> str:
    if colour is None:
        return "".join(f'<w:{side} w:val="nil"/>' for side in ("top", "left", "bottom", "right", "insideH", "insideV"))
    line = f'w:val="single" w:sz="{size}" w:space="0" w:color="{_c(colour)}"'
    edges = "".join(f"<w:{side} {line}/>" for side in ("top", "left", "bottom", "right"))
    inner = (f"<w:insideH {line}/><w:insideV {line}/>" if inside
             else '<w:insideH w:val="nil"/><w:insideV w:val="nil"/>')
    return edges + inner


def _table(rows: Sequence[str], widths: Sequence[int], *, border: Optional[str] = None, inside: bool = True,
           width: int = FULL, align: str = "center", spacing: float = 0.0) -> str:
    grid = "".join(f'<w:gridCol w:w="{max(1, int(w * 96))}"/>' for w in widths)  # proportional; Word refits
    spacing_xml = f'<w:tblCellSpacing w:w="{int(spacing * 20)}" w:type="dxa"/>' if spacing else ""
    props = (f'<w:tblW w:w="{width}" w:type="pct"/><w:jc w:val="{align}"/>{spacing_xml}'
             f"<w:tblBorders>{_borders(border, inside=inside)}</w:tblBorders>"
             '<w:tblLayout w:type="autofit"/>'
             '<w:tblLook w:firstRow="0" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" w:noHBand="1" w:noVBand="1"/>')
    return f"<w:tbl><w:tblPr>{props}</w:tblPr><w:tblGrid>{grid}</w:tblGrid>{''.join(rows)}</w:tbl>"


def _gap(points: float = 6.0) -> str:
    """An empty paragraph between two tables: Word would merge touching tables into one."""
    return (f'<w:p><w:pPr><w:keepNext/><w:spacing w:before="0" w:after="0" w:line="{int(points * 20)}" '
            f'w:lineRule="exact"/></w:pPr><w:r><w:rPr><w:sz w:val="2"/></w:rPr></w:r></w:p>')


def _split(total: int, weights: Sequence[float]) -> List[int]:
    weight = sum(weights) or 1.0
    widths = [int(total * w / weight) for w in weights]
    widths[-1] += total - sum(widths)
    return widths


def _caption(caption: Optional[str], s) -> str:
    return _p(_run(caption, 10.0, bold=True, colour=s["muted"]), after=4) if caption else ""


def _text_block(title: Optional[str], *rest: tuple, s) -> str:
    """A cell's paragraphs: a bold title, then each (text, colour, italic) under it."""
    paragraphs = []
    if title:
        paragraphs.append(_p(_run(title, 10.0, bold=True, colour=s["ink"]), after=2 if any(r[0] for r in rest) else 0))
    for text, colour, italic in rest:
        if text:
            paragraphs.append(_p(_run(text, 9.5, colour=colour, italic=italic), after=2))
    return "".join(paragraphs)


def _header(card: CardDiagram, s) -> str:
    parts = []
    if card.eyebrow:
        parts.append(_p(_run(card.eyebrow, 8.0, bold=True, colour=s["head_ink"], caps=True), after=2))
    parts.append(_p(_run(card.title, 18.0, bold=True, colour=s["head_ink"]), after=2 if card.subtitle else 0, line=1.0))
    if card.subtitle:
        parts.append(_p(_run(card.subtitle, 10.5, colour=s["head_ink"])))
    return _table([_row([_cell("".join(parts), FULL, fill=s["head"], margin=9)])], [1])


def _grid_table(card: CardDiagram, s) -> str:
    table = card.table
    columns = len(table.columns)
    longest = [max([len(row.cells[c]) for row in table.rows] + [len(table.columns[c])]) for c in range(columns)]
    weights = [min(max(v, 22 if c == 0 else 12), 90) for c, v in enumerate(longest)]
    widths = _split(FULL, weights)
    head = _row([_cell(_p(_run(name, 9.5, bold=True, colour=s["head_ink"])), w, fill=s["head"])
                 for name, w in zip(table.columns, widths)], header=True)
    rows = [head]
    for index, row in enumerate(table.rows):
        cells = [_cell(_p(_run(row.cells[0], 9.5, bold=True, colour=s["ink"])), widths[0], fill=TINTS[index % 6])]
        cells += [_cell(_p(_run(text, 9.5, colour=s["ink"])), w) for text, w in zip(row.cells[1:], widths[1:])]
        rows.append(_row(cells))
    return _caption(table.caption, s) + _table(rows, widths, border=s["line"])


def _compare(card: CardDiagram, s) -> str:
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
    return _caption(block.caption, s) + _table([head, _row(body)], widths, border="#FFFFFF", spacing=0)


def _numbered(items, s, *, marker, title, text=lambda item: None, note=lambda item: None, fill_marker=True) -> str:
    """Rows with a coloured marker cell on the left (a number, a time, a box to tick)."""
    widths = [700, FULL - 700]
    rows = []
    for index, item in enumerate(items):
        colour = _hue(index, "light")
        mark = marker(index, item)
        left = _cell(_p(_run(mark, 10.0 if len(mark) < 4 else 8.5, bold=True,
                             colour="#FFFFFF" if fill_marker else colour), align="center"),
                     widths[0], fill=colour if fill_marker else None)
        right = _cell(_text_block(title(item), (text(item), s["ink"], False), (note(item), s["muted"], True), s=s),
                      widths[1], fill=TINTS[index % 6] if fill_marker else None)
        rows.append(_row([left, right]))
    return _table(rows, widths, border="#FFFFFF" if fill_marker else s["line"], inside=True)


def _steps(card, s) -> str:
    block = card.steps
    return _caption(block.caption, s) + _numbered(
        block.items, s, marker=lambda i, it: it.number or str(i + 1), title=lambda it: it.title, text=lambda it: it.text)


def _timeline(card, s) -> str:
    block = card.timeline
    widths = [1300, FULL - 1300]
    rows = []
    for index, moment in enumerate(block.items):
        colour = _hue(index % 6, "light")
        left = _cell(_p(_run(moment.when, 9.5, bold=True, colour="#FFFFFF")), widths[0], fill=colour)
        right = _cell(_text_block(moment.title, (moment.text, s["ink"], False), s=s) or _p(""), widths[1],
                      fill=TINTS[index % 6])
        rows.append(_row([left, right]))
    return _caption(block.caption, s) + _table(rows, widths, border="#FFFFFF")


def _checklist(card, s) -> str:
    block = card.checklist
    return _caption(block.caption, s) + _numbered(
        block.items, s, marker=lambda i, it: "\u2610", title=lambda it: None, text=lambda it: it, fill_marker=False)


def _case(card, s) -> str:
    block = card.case
    widths = [1300, FULL - 1300]
    rows = []
    for index, part in enumerate(block.items):
        colour = _hue(index, "light")
        rows.append(_row([
            _cell(_p(_run(part.label, 9.5, bold=True, colour="#FFFFFF")), widths[0], fill=colour),
            _cell(_p(_run(part.text, 9.5, colour=s["ink"])), widths[1], fill=TINTS[index % 6]),
        ]))
    return _caption(block.caption, s) + _table(rows, widths, border="#FFFFFF")


def _cycle(card, s) -> str:
    """The loop as numbered stops; the last row says it starts again, around the centre label."""
    block = card.cycle
    items = list(block.items)
    out = _caption(block.caption, s)
    if block.centre:
        out += _table([_row([_cell(_p(_run("\u21bb  " + block.centre, 11.0, bold=True, colour=s["head_ink"]),
                                      align="center"), FULL, fill=s["head"])])], [1])
        out += _gap(3)
    out += _numbered(items, s, marker=lambda i, it: str(i + 1), title=lambda it: None, text=lambda it: it)
    out += _p(_run(f"\u21bb  {len(items)} \u2192 1", 9.0, bold=True, colour=s["muted"]), before=2, align="right")
    return out


def _levels(card, s) -> str:
    """A pyramid: one centred band per level, the top the narrowest, the base the full width."""
    block = card.levels
    count = len(block.items)
    out = _caption(block.caption, s)
    for index, level in enumerate(block.items):
        width = int(FULL * (0.55 + 0.45 * index / max(1, count - 1)))
        colour = _hue(index, "light")
        content = _p(_run(level.label, 10.5, bold=True, colour="#FFFFFF"), align="center", after=1)
        if level.text:
            content += _p(_run(level.text, 9.0, colour="#FFFFFF"), align="center", after=1)
        if level.note:
            content += _p(_run(level.note, 8.5, colour="#FFFFFF", italic=True), align="center")
        out += _table([_row([_cell(content, FULL, fill=colour)])], [1], width=width)
        if index < count - 1:
            out += _gap(3)
    return out


def _stats(card, s) -> str:
    block = card.stats
    out = _caption(block.caption, s)
    if block.measure:
        out += _p(_run(block.measure, 9.0, colour=s["muted"]), after=3)
    items = list(block.items)
    per_row = 4 if len(items) > 4 else len(items)
    for start in range(0, len(items), per_row):
        chunk = items[start:start + per_row]
        widths = _split(FULL, [1] * per_row)
        cells = []
        for offset, figure in enumerate(chunk):
            index = start + offset
            content = (_p(_run(figure.value, 20.0, bold=True, colour=_hue(index, "light")), after=2, line=1.0)
                       + _p(_run(figure.label, 9.5, bold=True, colour=s["ink"]), after=2))
            if figure.note:
                content += _p(_run(figure.note, 8.5, colour=s["muted"]))
            cells.append(_cell(content, widths[offset], fill=TINTS[index % 6], valign="top"))
        cells += [_cell("", w) for w in widths[len(chunk):]]
        out += _table([_row(cells)], widths, border="#FFFFFF")
        if start + per_row < len(items):
            out += _gap(3)
    return out


def _phases(card, s) -> str:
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
    return _table(rows, widths, border="#FFFFFF")


def _panel(panel: CardPanel, s) -> str:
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
    head = _row([_cell(_p(_run(panel.title, 10.0, bold=True, colour="#FFFFFF")), FULL, fill=light)])
    return _table([head, _row([_cell("".join(body), FULL, fill=s["panel"])])], [1], border=light)


def _chips(card: CardDiagram, s) -> str:
    out = ""
    if card.chips:
        runs = []
        if card.chips_label:
            runs.append(_run(card.chips_label + "  ", 9.0, bold=True, colour=s["muted"]))
        for index, chip in enumerate(card.chips):
            text = _run("\u00a0" + chip.text + "\u00a0", 8.5, bold=True, colour=s["chip_ink"])
            runs.append(text.replace("<w:rPr>", f'<w:rPr><w:shd w:val="clear" w:color="auto" w:fill="{_c(s["chip"])}"/>', 1))
            if index < len(card.chips) - 1:
                runs.append(_run("  ", 8.5))
        out += _p(runs, before=8, after=2, line=1.5)
    if card.footer:
        out += _p(_run(card.footer, 8.0, colour=s["muted"]), before=4, align="right", keep=False)
    return out


MAIN = {"compare": _compare, "steps": _steps, "levels": _levels, "cycle": _cycle, "timeline": _timeline,
        "stats": _stats, "checklist": _checklist, "case": _case}


def render_card_openxml(card: CardDiagram) -> str:
    """The card as WordprocessingML body content (tables and paragraphs) for a printed page."""
    s = SCHEMES["light"]
    parts = [_header(card, s), _gap(8)]
    if card.type == "process":
        parts.append(_phases(card, s))
    elif card.table:
        parts.append(_grid_table(card, s))
    else:
        for name, render in MAIN.items():
            if getattr(card, name) is not None:
                parts.append(render(card, s))
                break
    for panel in card.panels:
        parts += [_gap(8), _panel(panel, s)]
    parts.append(_chips(card, s) or _p("", keep=False))
    return "".join(parts)
