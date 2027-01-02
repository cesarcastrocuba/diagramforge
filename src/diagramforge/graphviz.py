"""Graphviz figures for the books: one house style, rendered the same way in every book.

A book keeps structure-only Graphviz sources in ``assets/diagrams/src/*.dot``: nodes, labels,
edges, shapes, clusters and layout hints, with ``class="focal"`` on at most one node and
``class="titled"`` on a node whose first line is a title over a detail. Colour,
font, resolution, pen widths, margins and spacing live here, in :data:`STYLES`, so every figure of
every book looks the same and a change of style is one edit.

``python -m diagramforge.graphviz`` (HandbookForge runs it as ``handbookforge diagrams``) renders
each source to ``assets/diagrams/rendered/<name>.png`` and records the hashes and the style in
``assets/diagrams/render-manifest.json``. ``--check`` verifies that manifest without Graphviz, so
CI can prove the committed figures match their sources without installing Graphviz or fonts.

Two styles:

``transparent`` (the default for a book without a manifest)
    No background: the PNG has an alpha channel, so a figure sits on the page colour of any
    edition and on both web themes. Everything that carries text is opaque and light (nodes,
    cluster panels, a box behind each edge label), and lines are a middle grey that keeps at least
    3:1 contrast on white and on the dark web theme.
``classic``
    The white-background style the architecture trilogy shipped with. Its values and composed
    sources are identical to the books' former ``scripts/render_diagrams.py``, so their manifests
    stay valid without a new render.

A book keeps the style its manifest records; ``--style`` switches it, and every figure is rendered
again.
"""

from __future__ import annotations

import argparse
import hashlib
import copy
import json
import re
import struct
import subprocess
import sys
import zlib
from collections.abc import Iterable, Sequence
from html import escape
from pathlib import Path

__all__ = [
    "DEFAULT_STYLE",
    "STYLES",
    "Book",
    "check_manifest",
    "compose",
    "main",
    "render",
    "render_all",
    "svg",
]

_CLASSIC = {
    # Type: one font, one size for nodes, edges and cluster labels.
    "font": "Liberation Sans",
    "fontsize": 11,
    "text": "#000000",
    # Monochrome: white behind two light greys, and one accent.
    "node_fill": "#f2f2f2",
    "node_border": "#444444",
    "diamond_fill": "#e6e6e6",
    "edge": "#333333",
    "cluster_border": "#9a9a9a",
    # One accent colour, used only for the single node marked class="focal".
    "accent": "#0065b3",
    # Geometry.
    "dpi": 200,
    "penwidth": 1.0,
    "focal_penwidth": 1.8,
    "arrowsize": 0.7,
    "margin": "0.14,0.07",
    "nodesep": 0.3,
    "ranksep": 0.4,
    "pad": 0.15,
    # Width rules.
    "max_width_px": 2000,
    "target_width_px": 1700,
}

_TRANSPARENT = {
    **_CLASSIC,
    "name": "transparent",
    # No page behind the figure: the edition's page colour or the web theme shows through.
    "background": "transparent",
    # Lines: a middle grey with >= 3:1 contrast on white and on the dark web theme.
    "edge": "#7f7f7f",
    "cluster_border": "#7f7f7f",
    # Text never sits on the transparent background: clusters are light panels and each edge
    # label gets a light box, so text keeps the node contrast in both themes.
    "cluster_fill": "#fafafa",
    "edge_label_fill": "#ffffff",
    "edge_label_text": "#333333",
}

_BOOK = {
    **_TRANSPARENT,
    "name": "book",
    # 9 pt text with margins to match, as the YAML figures print: a figure that fits the page needs no
    # shrinking, so the text keeps one size across the book.
    "fontsize": 9,
    "margin": "0.11,0.08",
    "node_min": [0.4, 0.3],
    # The book look (DiagramForge 0.13.0), shared with the YAML figures (diagramforge.bookfigure):
    # near-white nodes, slate lines and text, the focal node on a light accent panel.
    "text": "#1f2933",
    "node_fill": "#f5f7fa",
    "node_border": "#7b8794",
    "diamond_fill": "#ffffff",
    "edge": "#7b8794",
    "cluster_border": "#9aa5b1",
    "cluster_fill": "#fbfcfd",
    "focal_fill": "#e6f0fa",
    # Graphviz sets a label beside its arrow, so it needs no panel: the page shows through.
    # Graphviz sets a label's box beside its arrow; a wider margin keeps the text off the line.
    "edge_label_pad": 5,
    "edge_label_fill": "transparent",
    "edge_label_text": "#3e4c59",
}

WEB_PALETTE = {
    # The reading site's colours, from the caller's design tokens (HandbookForge passes the book's
    # with ``--palette``). These defaults are DesignForge's handbook theme (light scheme): the
    # accent and the callouts' accent and tint pairs. DiagramForge imports no forge.
    "text": "#1D2A2C", "muted": "#55666A", "surface": "#FFFDF8",
    "accent": "#0B5D5F",
    "note": ["#EFF6FC", "#0065B3"], "tip": ["#F1FAF1", "#107C10"], "warning": ["#FDF3F0", "#CE3901"],
    "important": ["#F5F0FA", "#5C2D91"], "review": ["#F2F1ED", "#55666A"],
    "caution": ["#FEF5DC", "#8F5F00"],
}
"""The web copy's palette by role; ``(tint, accent)`` pairs come from the design's callouts."""


def _mix(colour: str, base: str, share: float) -> str:
    """``share`` of ``colour`` over ``base`` (both #RRGGBB)."""

    a = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(base[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x * share + y * (1 - share)):02x}" for x, y in zip(a, b))


def bookfigure_text_scale() -> dict:
    from diagramforge import bookfigure

    return copy.deepcopy(bookfigure.LOOK["type_text_scale"])


def web_style(palette: dict | None = None) -> dict:
    """The ``web`` style: the book style's geometry in the reading site's colours (``palette``).

    Nodes take the note callout's pair, the focal node the accent, decisions the warning pair,
    groups the important pair, lines and details the muted text. Light tints carry dark text, so
    the dark theme's invert-and-rotate filter keeps every hue with light text.
    """

    p = {**WEB_PALETTE, **(palette or {})}
    surface, accent = p["surface"], p["accent"]
    return {
        **_BOOK,
        "name": "web",
        "palette": p,
        "text": p["text"],
        "node_fill": p["note"][0],
        "node_border": p["note"][1],
        "title_text": p["note"][1],
        "diamond_fill": p["warning"][0],
        "diamond_border": p["warning"][1],
        "edge": p["muted"],
        "cluster_border": p["important"][1],
        "cluster_fill": p["important"][0],
        "accent": accent,
        "focal_fill": _mix(accent, surface, 0.14),
        "edge_label_text": p["muted"],
        # YAML figures (diagramforge.bookfigure): the parts a type colours one by one, the outcome
        # tones, the bars (the key bar in the accent), and a larger text for the types drawn wide
        # with small text.
        "yaml_tints": [[_mix(accent, surface, 0.10), accent], p["warning"], p["important"], p["tip"], p["note"],
                       p["review"]],
        "yaml_tones": {"accent": [_mix(accent, surface, 0.10), accent], "critical": p["warning"],
                       "caution": p["caution"], "good": p["tip"], "grey": p["review"],
                       "plain": [surface, p["muted"]]},
        "yaml_bar_rest": [_mix(p["note"][1], surface, 0.22), p["note"][1]],
        "yaml_bar_key": [_mix(accent, surface, 0.32), accent],
        "yaml_text_scale": bookfigure_text_scale(),
    }


_WEB = web_style()

STYLES: dict[str, dict] = {"classic": _CLASSIC, "transparent": _TRANSPARENT, "book": _BOOK, "web": _WEB}
"""The house styles by name. ``classic`` must never change: books' manifests freeze it."""


def use_palette(palette: dict) -> None:
    """Draw the ``web`` style in ``palette`` (the caller's design colours) from now on."""

    STYLES["web"] = web_style(palette)

DEFAULT_STYLE = "transparent"

_ATTR = re.compile(r'(\w+)\s*=\s*("(?:[^"\\]|\\.)*"|[^,\]\s]+)')
_EDGE_LABEL = re.compile(r'(?<![\w])label\s*=\s*"((?:[^"\\]|\\.)*)"')
_NODE_ID = r'(?:"(?:[^"\\]|\\.)*"|[\w.:]+)'
# An edge chain (a -> b -> c, or a -- b) and the attribute list right after it.
_EDGE_STATEMENT = re.compile(rf"({_NODE_ID}\s*(?:-[->]\s*{_NODE_ID}\s*)+)\[([^\]]*)\]")


def _header(style: dict) -> str:
    # A style may lower Graphviz's smallest node (0.75 x 0.5 in) so a box fits its text.
    smallest = (f' node [width={style["node_min"][0]}, height={style["node_min"][1]}];\n'
                if "node_min" in style else "")
    return (
        'graph [fontname="{font}", fontsize={fontsize}, fontcolor="{text}", '
        'bgcolor="{bg}", pad={pad}, nodesep={nodesep}, ranksep={ranksep}, dpi={dpi}];\n'
        ' node [fontname="{font}", fontsize={fontsize}, shape=box, style="rounded,filled", '
        'fillcolor="{node_fill}", color="{node_border}", fontcolor="{text}", '
        'penwidth={penwidth}, margin="{margin}"];\n'
        ' edge [fontname="{font}", fontsize={fontsize}, color="{edge}", '
        'fontcolor="{edge}", arrowsize={arrowsize}, penwidth={penwidth}];\n'
    ).format(bg=style.get("background", "white"), **style) + smallest


def _cluster_style(style: dict) -> str:
    if "cluster_fill" in style:
        return (
            'fontname="{font}"; fontsize={fontsize}; fontcolor="{text}"; '
            'color="{cluster_border}"; penwidth={penwidth}; style="rounded,dashed,filled"; '
            'fillcolor="{cluster_fill}";'
        ).format(**style)
    return (
        'fontname="{font}"; fontsize={fontsize}; fontcolor="{text}"; '
        'color="{cluster_border}"; penwidth={penwidth}; style="rounded,dashed";'
    ).format(**style)


def _html_label(text: str, style: dict) -> str:
    """A Graphviz string label as an HTML-like label on a light box (escapes kept as breaks)."""

    parts = re.split(r"(\\[nlr])", text)
    out = []
    for part in parts:
        if part == "\\n":
            out.append('<br/>')
        elif part == "\\l":
            out.append('<br align="left"/>')
        elif part == "\\r":
            out.append('<br align="right"/>')
        else:
            out.append(escape(part.replace('\\"', '"').replace("\\\\", "\\"), quote=False))
    return (
        f'<<table border="0" cellborder="0" cellspacing="0" cellpadding="{style.get("edge_label_pad", 2)}" '
        f'bgcolor="{style["edge_label_fill"]}"><tr><td>'
        f'<font color="{style["edge_label_text"]}">{"".join(out)}</font></td></tr></table>>'
    )


def compose(source: str, style: str | dict = DEFAULT_STYLE) -> str:
    """Prepend the house header to a structure-only source and apply the role-based overrides."""

    values = STYLES[style] if isinstance(style, str) else style
    brace = source.index("{")
    head, rest = source[: brace + 1], source[brace + 1 :]
    rest = re.sub(r"(subgraph\s+cluster_\w+\s*\{)", r"\1 " + _cluster_style(values), rest)

    def attributes(match: re.Match) -> str:
        raw = match.group(1)
        pairs = [(k, v) for k, v in _ATTR.findall(raw) if k != "class"]
        roles = dict(_ATTR.findall(raw)).get("class", '""').strip('"').split()
        if "titled" in roles:
            pairs = [(k, _titled(v, values) if k == "label" else v) for k, v in pairs]
        if "focal" in roles:
            pairs += [
                ("fillcolor", f'"{values["focal_fill"]}"' if "focal_fill" in values else "white"),
                ("color", f'"{values["accent"]}"'),
                ("penwidth", str(values["focal_penwidth"])),
            ]
        if any(k == "shape" and "diamond" in v for k, v in pairs):
            pairs.append(("fillcolor", f'"{values["diamond_fill"]}"'))
            if "diamond_border" in values:
                pairs.append(("color", f'"{values["diamond_border"]}"'))
        return "[" + ", ".join(f"{k}={v}" for k, v in pairs) + "]"

    rest = re.sub(r"\[([^\]]*)\]", attributes, rest)
    if "edge_label_fill" in values:
        rest = _EDGE_STATEMENT.sub(
            lambda m: m.group(1)
            + "["
            + _EDGE_LABEL.sub(lambda label: "label=" + _html_label(label.group(1), values), m.group(2))
            + "]",
            rest,
        )
    return head + "\n " + _header(values) + rest


def _titled(label: str, values: dict) -> str:
    """A node marked ``class="titled"``: its first line is a bold title, the others a regular detail.

    A title that takes more than one line ends at an empty line (``"Title,\\nwrapped\\n\\ndetail"``).
    """

    lines = [escape(line.replace('\\"', '"')) for line in label[1:-1].split("\\n")]
    # A title that wraps ends at the first empty line; without one, the title is the first line.
    cut = lines.index("") if "" in lines else 1
    head, lines = "<br/>".join(lines[:cut]), [""] + [line for line in lines[cut:] if line]
    detail = "<br/>".join(lines[1:])
    colour = values.get("edge_label_text", values["text"])
    body = f'<br/><font color="{colour}">{detail}</font>' if detail else ""
    title = f"<b>{head}</b>"
    if "title_text" in values and detail:
        title = f'<font color="{values["title_text"]}">{title}</font>'
    return f"<{title}{body}>"


def _png_width(path: Path) -> int:
    return struct.unpack(">I", path.read_bytes()[16:20])[0]


def _add_phys(path: Path, dpi: int) -> None:
    """Give the PNG a pHYs chunk that declares ``dpi`` (Graphviz writes none; pdftocairo writes its own).

    The declared resolution sets the figure's printed size, so a chunk already there is replaced.
    """

    data = path.read_bytes()
    ppm = round(dpi / 0.0254)
    payload = struct.pack(">IIB", ppm, ppm, 1)
    chunk = struct.pack(">I", len(payload)) + b"pHYs" + payload
    chunk += struct.pack(">I", zlib.crc32(chunk[4:]) & 0xFFFFFFFF)
    at = data.find(b"pHYs")
    if at >= 4:
        # Length (4) + type (4) + payload (9) + CRC (4), starting 4 bytes before the type.
        path.write_bytes(data[:at - 4] + chunk + data[at - 4 + 21:])
        return
    # The signature (8) and IHDR chunk (25) precede the first ancillary chunk.
    path.write_bytes(data[:33] + chunk + data[33:])


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class Book:
    """The diagram folders of one book (``root`` is the book repository)."""

    def __init__(self, root: Path, web: bool = False) -> None:
        self.root = Path(root)
        self.web = web
        self.src = self.root / "assets" / "diagrams" / "src"
        # The web edition's colour copies sit beside the print renders, with their own manifest.
        self.out = self.root / "assets" / "diagrams" / ("rendered-web" if web else "rendered")
        self.manifest = self.root / "assets" / "diagrams" / (
            "render-manifest-web.json" if web else "render-manifest.json")
        if web:
            recorded = (self.manifest_data() or {}).get("style", {})
            if recorded.get("name") == "web" and "palette" in recorded:
                use_palette(recorded["palette"])

    def sources(self) -> list[Path]:
        """The Graphviz (``.dot``) and DiagramForge (``.yaml``) sources, by name."""

        paths = sorted([*self.src.glob("*.dot"), *self.src.glob("*.yaml")])
        stems = [p.stem for p in paths]
        twins = sorted({s for s in stems if stems.count(s) > 1})
        if twins:
            raise SystemExit(f"two sources share a name: {', '.join(twins)}")
        return paths

    def source(self, name: str) -> Path:
        """The source file of the figure ``name``, ``.dot`` or ``.yaml``."""

        for suffix in (".dot", ".yaml"):
            path = self.src / f"{name}{suffix}"
            if path.is_file():
                return path
        raise FileNotFoundError(f"no source {self.src / name}.dot or .yaml")

    def manifest_data(self) -> dict | None:
        try:
            return json.loads(self.manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def svg(self, name: str) -> str:
        """The figure ``name`` (its source file without ``.dot``) as SVG, in the book's style."""

        path = self.source(name)
        if path.suffix == ".yaml":
            from diagramforge import bookfigure

            return bookfigure.svg(path.read_text(encoding="utf-8"))
        return svg(path.read_text(encoding="utf-8"), self.style_name())

    def style_name(self) -> str:
        """The style the manifest records, or the default for a book without one."""

        data = self.manifest_data()
        if data:
            for name, values in STYLES.items():
                if data.get("style") == values:
                    return name
        return DEFAULT_STYLE


def _version(style: str) -> int:
    # Version 2 is the classic manifest the books shipped; named styles came with version 3.
    return 2 if style == "classic" else 3


def render(book: Book, path: Path, style: str) -> int:
    """Render one source to its PNG; return the PNG width in pixels."""

    values = STYLES[style]
    book.out.mkdir(parents=True, exist_ok=True)
    out = book.out / f"{path.stem}.png"
    if path.suffix == ".yaml":
        from diagramforge import bookfigure

        used = bookfigure.render_png(path.read_text(encoding="utf-8"), out, values["dpi"], values["target_width_px"],
                                     colour=values if style == "web" else False)
        _add_phys(out, used)
    else:
        text = compose(path.read_text(encoding="utf-8"), values)
        cap = values["target_width_px"] / values["dpi"]
        subprocess.run(["dot", "-Tpng", f"-Gsize={cap:.2f},40", "-o", str(out)], input=text.encode(), check=True)
        _add_phys(out, values["dpi"])
    width = _png_width(out)
    if width > values["max_width_px"]:
        raise SystemExit(f"{path.name}: {width} px is wider than {values['max_width_px']} px")
    return width


def svg(source: str, style: str | dict = DEFAULT_STYLE) -> str:
    """One structure-only source drawn as SVG in a house style (needs Graphviz's ``dot``).

    The books commit PNGs; a caller that animates a figure (``diagramforge.reveal``) draws the
    same source as SVG, with the same composed text, so the two look alike. Graphviz keeps every
    node, edge and cluster in its own ``<g>`` named by its ``<title>``.
    """

    values = dict(STYLES[style] if isinstance(style, str) else style)
    # SVG is measured in points: at the PNG's dpi Graphviz scales the drawing but not its viewBox.
    values["dpi"] = 72
    text = compose(source, values)
    try:
        done = subprocess.run(["dot", "-Tsvg"], input=text.encode(), capture_output=True, check=True)
    except FileNotFoundError as error:
        raise RuntimeError("Graphviz is not installed: 'dot' was not found on PATH") from error
    except subprocess.CalledProcessError as error:
        raise RuntimeError(f"Graphviz failed: {error.stderr.decode(errors='replace').strip()}") from error
    return done.stdout.decode("utf-8")


def _entry(book: Book, path: Path, style: str) -> dict:
    png = book.out / f"{path.stem}.png"
    if not png.exists():
        raise SystemExit(f"missing render for {path.name}: {png}")
    source = path.read_text(encoding="utf-8")
    if path.suffix == ".yaml":
        from diagramforge import bookfigure

        # A YAML figure's "composed source" is its text plus the book look and the house style.
        styled = json.dumps([source, bookfigure.look_digest(), STYLES[style]], sort_keys=True)
    else:
        styled = compose(source, STYLES[style])
    return {
        "source_sha256": _sha256(path.read_bytes()),
        "styled_source_sha256": _sha256(styled.encode()),
        "png_sha256": _sha256(png.read_bytes()),
    }


def _write_manifest(book: Book, paths: Iterable[Path], style: str) -> None:
    """Record the source, composed-source and PNG hashes plus the style.

    A full render replaces the exact file set; a selective render keeps the other entries whose
    source still exists. ``styled_source_sha256`` covers the exact text Graphviz received, so a
    change of style is as stale as a change of source.
    """

    current = {p.stem for p in book.sources()}
    previous = book.manifest_data() or {}
    data = {"version": _version(style), "style": STYLES[style], "diagrams": {}}
    if previous.get("style") == STYLES[style]:
        data["diagrams"] = {k: v for k, v in previous.get("diagrams", {}).items() if k in current}
    paths = list(paths)
    for path in paths:
        data["diagrams"][path.stem] = _entry(book, path, style)
    data["diagrams"] = {name: data["diagrams"][name] for name in sorted(data["diagrams"])}
    book.manifest.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def render_all(book: Book, names: Sequence[str] = (), style: str | None = None) -> list[tuple[int, str]]:
    """Render the named sources (all by default) and update the manifest; return (width, name)."""

    chosen = style or book.style_name()
    switching = chosen != book.style_name() and book.manifest.exists()
    try:
        paths = book.sources() if (not names or switching) else [book.source(n) for n in names]
    except FileNotFoundError as error:
        raise SystemExit(str(error)) from error
    widths = sorted((render(book, p, chosen), p.name) for p in paths)
    _write_manifest(book, paths, chosen)
    return widths


def check_manifest(book: Book) -> list[str]:
    """Check the exact source/render set, the style and the three hashes (no Graphviz needed)."""

    data = book.manifest_data()
    if data is None:
        return [f"manifest unavailable or invalid: {book.manifest}"]
    style = next((n for n, v in STYLES.items() if data.get("style") == v), None)
    if style is None or data.get("version") != _version(style):
        return ["manifest version or style differs from every house style"]
    sources = {p.stem for p in book.sources()}
    renders = {p.stem for p in book.out.glob("*.png")}
    if not sources or sources != renders or sources != set(data.get("diagrams", {})):
        return ["manifest/source/render file sets differ or are empty"]
    errors = []
    for stem in sorted(sources):
        if data["diagrams"][stem] != _entry(book, book.source(stem), style):
            errors.append(f"{stem}: source, composed source or PNG hash differs; render it again")
    return errors


def main(argv: Sequence[str] | None = None, prog: str = "python -m diagramforge.graphviz") -> int:
    parser = argparse.ArgumentParser(prog=prog, description=__doc__.split("\n")[0])
    parser.add_argument("names", nargs="*", help="source names without .dot or .yaml (default: all)")
    parser.add_argument("--root", type=Path, default=Path("."), help="the book repository (default: .)")
    parser.add_argument("--check", action="store_true", help="verify the manifest; needs no Graphviz")
    parser.add_argument("--style", choices=sorted(STYLES), help="switch the book's style and render every figure")
    parser.add_argument("--web", action="store_true",
                        help="render the web edition's colour copies (style web) to assets/diagrams/rendered-web")
    parser.add_argument("--palette", type=Path,
                        help="JSON palette of the web copies (keys of WEB_PALETTE), from the caller's design tokens")
    args = parser.parse_args(argv)
    book = Book(args.root, web=args.web)
    if args.palette:
        if not args.web:
            parser.error("--palette goes with --web")
        use_palette(json.loads(args.palette.read_text(encoding="utf-8")))
    if args.web and args.style and args.style != "web":
        parser.error("--web always uses the web style")
    if args.check:
        if args.names or args.style:
            parser.error("--check takes no names and no --style")
        if not book.src.is_dir():
            print("DIAGRAMS_OK: no assets/diagrams/src, nothing to check")
            return 0
        errors = check_manifest(book)
        if errors:
            print("\n".join(errors), file=sys.stderr)
            return 1
        print(f"DIAGRAMS_OK: {len(book.sources())} source/render pairs ({book.style_name()}); hashes match")
        web = Book(args.root, web=True)
        if not args.web and web.manifest.exists():
            errors = check_manifest(web)
            if errors:
                print("\n".join(f"web: {e}" for e in errors), file=sys.stderr)
                return 1
            print(f"DIAGRAMS_OK: {len(web.sources())} web colour copies; hashes match")
        return 0
    if not book.sources():
        parser.error(f"no sources in {book.src}")
    widths = render_all(book, args.names, "web" if args.web else args.style)
    print(f"RENDER: {len(widths)} diagrams ({book.style_name()}), width min {widths[0][0]} max {widths[-1][0]} px")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
