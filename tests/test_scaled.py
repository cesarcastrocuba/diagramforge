"""Drawings to scale: beams and plans at the caller's coordinates (DG-DEC-011)."""

from __future__ import annotations

import ast
import re
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from xml.etree import ElementTree

import pytest

import diagramforge
from diagramforge import scaled

FIXTURES = Path(__file__).parent / "fixtures" / "scaled"
SVG = "{http://www.w3.org/2000/svg}"


def beam() -> scaled.Beam:
    """A beam over two spans and a cantilever, with every mark there is."""
    stations = tuple(20.0 * step / 40 for step in range(41))
    shear = tuple(900.0 - 95.0 * x for x in stations)
    moment = tuple(900.0 * x - 47.5 * x * x for x in stations)
    curves = (
        scaled.Curve("dead", stations, tuple(value / 2 for value in shear)),
        scaled.Curve("dead + live", stations, shear, color="#0072B2"),
    )
    bending = (
        scaled.Curve("dead", stations, tuple(value / 2 for value in moment)),
        scaled.Curve("dead + live", stations, moment, color="#0072B2"),
    )
    sag = scaled.Curve("live", stations, tuple(value / 9000 for value in moment))
    return scaled.Beam(
        length=20.0,
        title="Loading",
        supports=(
            scaled.Support(0.0, scaled.SupportKind.FIXED, "fixed"),
            scaled.Support(9.0, scaled.SupportKind.PIN, "pin"),
            scaled.Support(17.0, scaled.SupportKind.ROLLER, "roller"),
            scaled.Support(20.0, scaled.SupportKind.FREE, "free"),
        ),
        distributed=(
            scaled.DistributedLoad(0.0, 20.0, label="dead 60 plf"),
            scaled.DistributedLoad(9.0, 17.0, color="#c53030", up=True, label="wind 20 plf"),
        ),
        points=(
            scaled.PointLoad(5.0, color="#0072B2", label="P1 <500 lb>"),
            scaled.PointLoad(13.0, color="#c53030", up=True, label="P2"),
        ),
        dimensions=(
            scaled.Dimension(0.0, 9.0, "9 ft"),
            scaled.Dimension(9.0, 17.0, "8 ft"),
            scaled.Dimension(17.0, 20.0, "3 ft"),
            scaled.Dimension(0.0, 20.0, "20 ft", row=1),
        ),
        plots=(
            scaled.Plot("Shear (lb)", curves, describe=lambda v, x, c: f"{v:,.0f} at {x:g}"),
            scaled.Plot("Moment (lb-ft)", bending),
            scaled.Plot("Deflection (in)", (sag,), downward_positive=True),
        ),
    )


def plain(rows: list[scaled.Row]) -> list[str]:
    return ["".join(text for text, _ in row) for row in rows]


def style_at(row: scaled.Row, column: int) -> str:
    return [style for text, style in row for _ in text][column]


# ------------------------------------------------------------------ SVG


def test_the_drawing_is_the_approved_one_byte_for_byte():
    """A change here changes every published drawing: say so in the changelog."""
    assert scaled.beam_svg(beam()) == (FIXTURES / "beam.svg").read_text(encoding="utf-8")


def test_positions_are_to_scale():
    root = ElementTree.fromstring(scaled.beam_svg(beam()))
    texts = {t.text: float(t.get("x")) for t in root.iter(f"{SVG}text")}
    left, right = texts["fixed"], texts["free"]
    assert (left, right) == (30.0, 662.0)
    assert texts["pin"] == pytest.approx(left + (right - left) * 9 / 20, abs=0.05)
    assert texts["roller"] == pytest.approx(left + (right - left) * 17 / 20, abs=0.05)


def test_what_the_caller_writes_never_becomes_markup():
    hostile = '"/><script>&'
    drawn = replace(
        beam(),
        title=hostile,
        points=(scaled.PointLoad(5.0, color=hostile, label=hostile),),
    )
    look = scaled.Look(ink=hostile, font=hostile, paper=hostile)
    root = ElementTree.fromstring(scaled.beam_svg(drawn, look))
    assert not list(root.iter(f"{SVG}script"))
    assert hostile in {text.text for text in root.iter(f"{SVG}text")}


def test_the_look_changes_the_ink_and_the_font():
    svg = scaled.beam_svg(beam(), scaled.Look(ink="#112233", font="Lora", paper="#fafafa"))
    assert 'font-family="Lora" fill="#112233"' in svg
    assert "Helvetica" not in svg
    assert 'fill="#fafafa"' in svg


def test_a_load_up_comes_from_below_the_beam():
    def arrow(up: bool) -> tuple[float, float]:
        drawn = scaled.Beam(10.0, points=(scaled.PointLoad(5.0, color="#abcdef", up=up),))
        root = ElementTree.fromstring(scaled.beam_svg(drawn))
        line = next(x for x in root.iter(f"{SVG}line") if x.get("stroke") == "#abcdef")
        return float(line.get("y1")), float(line.get("y2"))

    (tail_down, head_down), (tail_up, head_up) = arrow(False), arrow(True)
    assert tail_down < head_down
    assert tail_up > head_up > head_down


def test_a_zero_diagram_and_an_empty_one_still_draw():
    flat = scaled.Plot("Shear", (scaled.Curve("a", (0.0, 5.0), (0.0, 0.0)),))
    svg = scaled.beam_svg(scaled.Beam(5.0, plots=(flat, scaled.Plot("Moment", ()))))
    assert "Shear" in svg and "Moment" in svg
    assert ">0<" not in svg
    assert plain(scaled.plot_rows(scaled.Plot("Moment", ()), 6, 2)) == [" " * 6] * 2


def test_each_row_of_dimensions_has_its_own_height_and_plots_share_the_width():
    def height(rows: int) -> float:
        items = tuple(scaled.Dimension(0.0, 5.0, "5", row=row) for row in range(rows))
        return float(ElementTree.fromstring(
            scaled.beam_svg(scaled.Beam(5.0, dimensions=items))
        ).get("height"))

    assert height(0) == height(1) == height(2) == height(3) - 16
    flat = scaled.Plot("Same", (scaled.Curve("a", (0.0, 5.0), (0.0, 1.0)),))
    svg = scaled.beam_svg(scaled.Beam(5.0, plots=(flat,) * 4))
    assert "translate(510.0," in svg


@pytest.mark.parametrize("length", [0.0, -1.0, float("nan"), float("inf")])
def test_a_beam_with_no_length_is_refused(length):
    with pytest.raises(ValueError, match="positive"):
        scaled.beam_svg(scaled.Beam(length))


def test_a_curve_with_a_value_missing_is_refused():
    broken = scaled.Plot("Shear", (scaled.Curve("a", (0.0, 5.0), (1.0,)),))
    with pytest.raises(ValueError):
        scaled.beam_svg(scaled.Beam(5.0, plots=(broken,)))


# ------------------------------------------------------------------ terminal


LOOK = scaled.TextLook(beam="b", support="s", axis="a", leading="l", behind="q")


def test_the_beam_in_text():
    rows = scaled.beam_rows(beam(), 61, LOOK)
    labels, arrows, line, supports, ruler = plain(rows)
    assert all(len(row) == 61 for row in (labels, arrows, line, supports, ruler))
    assert line == "━" * 61
    assert "P1 <500 lb>" in labels
    assert arrows[15] == "▼" and arrows[39] == "▲"
    assert "↓" in arrows and "↑" in arrows
    assert supports.startswith("█fixed") and "▲pin" in supports and "●roller" in supports
    assert "free" not in supports
    assert ruler[0] == "├" and ruler[-1] == "┤" and ruler[27] == ruler[51] == "┼"
    assert " 9 ft " in ruler and "20 ft" not in ruler
    assert style_at(rows[2], 0) == "b" and style_at(rows[1], 15) == "#0072B2"


def test_a_dimension_with_no_room_is_left_out_whole():
    for width in range(4, 61):
        ruler = plain(scaled.beam_rows(beam(), width))[-1]
        left = re.sub(r"[983] ft", "", ruler)
        assert set(left) <= set("├┤┼─ "), width


def test_a_beam_with_nothing_on_it_is_a_line():
    assert plain(scaled.beam_rows(scaled.Beam(5.0), 8)) == [" " * 8, " " * 8, "━" * 8, *[" " * 8] * 2]


def test_the_leading_curve_is_over_the_others():
    small = scaled.Curve("small", (0.0, 5.0, 10.0), (0.0, 1.0, 0.0))
    large = scaled.Curve("large", (0.0, 4.0, 10.0), (0.0, -9.0, 0.0))
    plot = scaled.Plot("Moment", (small, large))
    assert scaled.leading(plot) == (large, 1)
    rows = scaled.plot_rows(plot, 20, 4, LOOK)
    assert [len(row) for row in plain(rows)] == [20] * 4
    assert {style for row in rows for _, style in row} <= {"", "a", "l", "q"}
    lowest = plain(rows)[-1]
    assert lowest[8] != " " and style_at(rows[-1], 8) == "l"
    turned = scaled.plot_rows(replace(plot, downward_positive=True), 20, 4, LOOK)
    assert plain(turned)[0][8] != " "


def test_dots_outside_the_canvas_are_ignored():
    canvas = scaled.DotCanvas(1, 1)
    canvas.dot(0, 0, "red")
    canvas.dot(9, 9, "red")
    canvas.dot(-1, 0, "red")
    assert canvas.rows() == [(("\u2801", "red"),)]


# ------------------------------------------------------------------ plan


MARKS = (
    scaled.PlanMark("chosen", (0.0, 0.0), (20.0, 0.0), "bold", "reverse"),
    scaled.PlanMark("north", (0.0, 30.0), (20.0, 30.0), "blue", "blue"),
    scaled.PlanMark("post", (20.0, 15.0), style="blue", tag_style="blue"),
)


def test_north_is_up_and_the_first_mark_wins():
    rows = scaled.plan_rows(MARKS, (0.0, 0.0), (20.0, 30.0), 60, 16)
    text = plain(rows)
    assert all(len(row) == 60 for row in text)
    where = {tag: next(i for i, row in enumerate(text) if tag in row) for tag in ("north", "post", "chosen")}
    assert where["north"] < where["post"] < where["chosen"]
    row = where["chosen"]
    assert style_at(rows[row], text[row].index("chosen")) == "reverse"
    assert any("■" in row for row in text)


@pytest.mark.parametrize("size", [(1, 1), (4, 2), (200, 60)])
def test_a_plan_fits_any_window(size):
    rows = scaled.plan_rows(MARKS, (0.0, 0.0), (20.0, 30.0), *size)
    assert [len(row) for row in plain(rows)] == [size[0]] * size[1]


def test_tags_never_touch():
    crowd = [scaled.PlanMark(f"B{i:02}", (i / 5, 5.0), (i / 5, 6.0)) for i in range(40)]
    for row in plain(scaled.plan_rows(crowd, (0.0, 0.0), (10.0, 10.0), 30, 12)):
        for word in "".join(c if c.isalnum() else " " for c in row).split():
            assert len(word) == 3


# ------------------------------------------------------------------ the package


def test_it_loads_only_the_standard_library():
    """A program that draws one beam does not wait for the rest of DiagramForge."""
    code = (
        "import sys, diagramforge.scaled; "
        "print(sorted({'pydantic', 'yaml', 'lxml', 'diagramforge.layout'} & set(sys.modules)))"
    )
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert done.stdout.strip() == "[]"


def test_every_public_name_is_loaded_from_the_module_the_types_say():
    tree = ast.parse(Path(diagramforge.__file__).read_text(encoding="utf-8"))
    declared = {
        name.name: node.module.removeprefix("diagramforge.")
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module.startswith("diagramforge.")
        for name in node.names
    }
    assert declared == diagramforge._MODULES
    assert set(diagramforge.__all__) <= set(declared)
    for name, module in declared.items():
        assert getattr(diagramforge, name) is getattr(sys.modules[f"diagramforge.{module}"], name)
    assert diagramforge.icons.__name__ == "diagramforge.icons"
    assert set(diagramforge.__all__) <= set(dir(diagramforge))
    with pytest.raises(AttributeError, match="no_such_name"):
        diagramforge.no_such_name
