"""The ``diagramforge`` command: draw, check and import diagrams without a host forge.

DocForge, the books and MediaForge call DiagramForge as a library. This command gives the same
engine to anyone with a diagram file and nothing else, using the built-in look
(``tokens/builtin.json``):

- ``diagramforge render diagram.yaml --to svg|png|pdf|drawio|mermaid`` draws one diagram.
- ``diagramforge check diagram.yaml ...`` reports the rules a diagram breaks.
- ``diagramforge report diagram.yaml [--baseline saved.json] [--json]`` measures each diagram:
  smallest text, crossings, bends, line length, pills, white space (``diagramforge.report``).
- ``diagramforge layout diagram.yaml`` prints the YAML with every computed ``at`` filled in;
  ``--suggest`` adds only the missing ``at`` entries, keeping comments, and ``--write`` saves them.
- ``diagramforge import picture.svg|flow.mmd|flow.d2`` writes the diagram back as YAML.
- ``diagramforge compare diagram.yaml original.png`` puts the redraw beside the original.
- ``diagramforge types [--pack NAME] [--json]`` lists the diagram types, pack by pack.
- ``diagramforge mindmap chapter.md [--depth N]`` writes a mind map of a Markdown file's headings.
- ``diagramforge card card.yaml [--scheme dark] [--png]`` draws a reference card or a process card.
- ``diagramforge icons status|sync|list|show`` manage the icon cache and look icons up.
- ``diagramforge reveal figure.dot|diagram.yaml|figure.svg`` lists the parts a video can reveal,
  or stages them with ``--plan "a b | c"`` (``diagramforge.reveal``). A diagram is drawn with
  stable ids; ``render --to svg --ids [--prefix P]`` draws it that way too.
- ``diagramforge graphviz`` renders a book's Graphviz figures (``diagramforge.graphviz``).

Every command that reads diagrams takes a YAML file or a Markdown file, whose fenced
``diagram`` blocks it reads one by one.

Exit codes: 0 success, 1 a diagram breaks a rule or a command failed, 2 a usage error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from diagramforge import __version__

PROG = "diagramforge"
MARKDOWN = (".md", ".markdown", ".qmd")


def _blocks(path: Path, text: str):
    """The fenced diagram blocks of a Markdown file, or ``None`` for a YAML file."""
    if path.suffix.lower() not in MARKDOWN:
        return None
    from diagramforge.model import find_diagram_blocks

    return find_diagram_blocks(text)


def _sources(path: Path) -> list[tuple[int, str]]:
    """``(line, YAML)`` for the one diagram of a YAML file or each block of a Markdown file."""
    text = path.read_text(encoding="utf-8")
    blocks = _blocks(path, text)
    if blocks is None:
        return [(1, text)]
    return [(block.line, block.source) for block in blocks]


def _reveal_svg(args: argparse.Namespace) -> str:
    """The SVG to reveal: a Graphviz source drawn in the house style, a DiagramForge diagram
    (YAML, or one fenced block of a Markdown file) drawn with stable ids, or an SVG as it is."""
    from diagramforge import graphviz, reveal

    suffix = args.file.suffix.lower()
    text = args.file.read_text(encoding="utf-8")
    if suffix == ".dot":
        return graphviz.svg(text, args.style or graphviz.DEFAULT_STYLE)
    if suffix in (".yaml", ".yml") or suffix in MARKDOWN:
        sources = _sources(args.file)
        if not sources:
            raise reveal.RevealError("the file has no diagram block")
        if args.block is None and len(sources) > 1:
            raise reveal.RevealError(
                f"the file has {len(sources)} diagram blocks: choose one with --block 1..{len(sources)}"
            )
        index = (args.block or 1) - 1
        if not 0 <= index < len(sources):
            raise reveal.RevealError(f"no diagram block {args.block}: the file has {len(sources)}")
        return reveal.diagram_svg(sources[index][1], prefix=args.prefix, style=args.style)
    return text


def _reveal(args: argparse.Namespace) -> int:
    from diagramforge import reveal

    try:
        svg = _reveal_svg(args)
        if not args.plan:
            for part in reveal.parts(svg):
                print(f"{part.kind}\t{part.name}")
            return 0
        plan = [step.split() for step in args.plan.split("|")]
        staged = reveal.stage(svg, plan)
    except (reveal.RevealError, RuntimeError, KeyError) as error:
        print(f"{args.file}: {error}", file=sys.stderr)
        return 1
    if args.output:
        args.output.write_text(staged.svg, encoding="utf-8")
    else:
        print(staged.svg)
    return 0


def _render(args: argparse.Namespace) -> int:
    from diagramforge.exports import DEFAULT_WIDTH, export_suffix, write_export
    from diagramforge.layout import build_scene
    from diagramforge.model import DiagramError, parse_diagram
    from diagramforge.svg import scene_to_svg

    source = args.file.read_text(encoding="utf-8")
    try:
        suffix = export_suffix(args.to)
        diagram = parse_diagram(source)
        scene = build_scene(diagram, style=args.style)
        output = args.output or args.file.with_suffix(suffix)
        output.parent.mkdir(parents=True, exist_ok=True)
        if args.to == "svg":
            svg = scene_to_svg(scene, ids=args.prefix if args.ids else None)
            if not args.no_source:
                from diagramforge.embed import embed_svg

                svg = embed_svg(svg, source)
            output.write_text(svg, encoding="utf-8")
        else:
            write_export(scene, diagram, output, args.to, args.width or DEFAULT_WIDTH)
            if args.to == "png" and not args.no_source and output.is_file():
                from diagramforge.embed import embed_png

                output.write_bytes(embed_png(output.read_bytes(), source))
    except DiagramError as error:
        print(f"{args.file}: {error}", file=sys.stderr)
        return 1
    for warning in scene.warnings:
        print(f"{args.file}: warning: {warning}", file=sys.stderr)
    print(output)
    return 0


def _check(args: argparse.Namespace) -> int:
    from diagramforge.validate import check_diagram_source

    found = []
    for path in args.files:
        for line, source in _sources(path):
            for problem in check_diagram_source(source):
                found.append({"file": str(path), "line": line, "rule": problem.rule,
                              "severity": problem.severity, "message": problem.message,
                              "ids": list(problem.ids)})
    errors = sum(1 for problem in found if problem["severity"] == "error")
    if args.json:
        print(json.dumps({"problems": found, "errors": errors}, indent=2))
    else:
        for problem in found:
            print(f"{problem['file']}: {problem['severity']}: {problem['rule']}: {problem['message']}")
        print(f"DIAGRAMS_{'FAILED' if errors else 'OK'}: {len(args.files)} file(s), "
              f"{errors} error(s), {len(found) - errors} other finding(s)")
    return 1 if errors else 0


def _report(args: argparse.Namespace) -> int:
    from diagramforge.report import REPORT_VERSION, compare, format_table, load_baseline, measure
    from diagramforge.validate import check_diagram_source

    entries, errors = [], []
    for line, source in _sources(args.file):
        problems = check_diagram_source(source)
        failed = [problem for problem in problems if problem.severity == "error"]
        if failed:
            errors.extend(f"{args.file}:{line}: {p.rule}: {p.message}" for p in failed)
            continue
        entries.append({**measure(source, problems=problems), "line": line})
    if args.baseline is not None:
        try:
            entries = compare(entries, load_baseline(args.baseline))
        except (OSError, ValueError, AttributeError) as error:
            print(f"{args.baseline}: {error}", file=sys.stderr)
            return 1
    for message in errors:
        print(message, file=sys.stderr)
    if args.json:
        print(json.dumps({"version": REPORT_VERSION, "file": str(args.file), "diagrams": entries},
                         indent=2))
    else:
        sys.stdout.write(format_table(entries))
    return 1 if errors else 0


def _layout(args: argparse.Namespace) -> int:
    from diagramforge.autolayout import place_diagram
    from diagramforge.icons.theme import freeze_diagram_icons
    from diagramforge.model import DiagramError, diagram_to_yaml, parse_diagram

    if args.write and not args.suggest:
        print("--write needs --suggest", file=sys.stderr)
        return 2
    if args.suggest:
        from diagramforge.placement import suggested_text

        text = args.file.read_text(encoding="utf-8")
        updated, suggestions = suggested_text(text, _blocks(args.file, text))
        failed = [item for item in suggestions if "error" in item]
        for item in failed:
            print(f"{args.file}:{item['line']}: {item['error']}", file=sys.stderr)
        if args.write:
            if failed:
                return 1
            if updated == text:
                print("Every element already has an 'at'; nothing to write.", file=sys.stderr)
                return 0
            args.file.write_text(updated, encoding="utf-8")
            print(args.file)
            return 0
        print("\n".join(item["yaml"] for item in suggestions), end="")
        return 1 if failed else 0
    layouts, failed = [], False
    for line, source in _sources(args.file):
        try:
            diagram = parse_diagram(source)
            layouts.append(diagram_to_yaml(freeze_diagram_icons(place_diagram(diagram), None),
                                           include_layout=False))
        except DiagramError as error:
            print(f"{args.file}:{line}: {error}", file=sys.stderr)
            failed = True
    print("\n".join(layouts), end="")
    return 1 if failed else 0


def _import(args: argparse.Namespace) -> int:
    from diagramforge.importers import import_file
    from diagramforge.model import DiagramError, diagram_to_yaml

    try:
        imported = import_file(args.file, args.type, recognise=args.recognise)
    except DiagramError as error:
        print(f"{args.file}: {error}", file=sys.stderr)
        return 1
    text = imported.source_text or diagram_to_yaml(imported.diagram)
    output = args.output or args.file.with_suffix(".yaml")
    output.write_text(text, encoding="utf-8")
    for note in imported.notes:
        print(f"{args.file}: note: {note}", file=sys.stderr)
    print(output)
    return 0


def _compare(args: argparse.Namespace) -> int:
    from types import SimpleNamespace

    from diagramforge.compare import compare
    from diagramforge.exports import write_export
    from diagramforge.layout import build_scene
    from diagramforge.model import DiagramError, parse_diagram

    def render(path: Path, *, check: bool, output: Path, to: str, no_source: bool) -> SimpleNamespace:
        diagram = parse_diagram(path.read_text(encoding="utf-8"))
        write_export(build_scene(diagram), diagram, output / f"{path.stem}.png", to)
        return SimpleNamespace(ok=True, problems=[])

    try:
        target, _ = compare(args.file, args.image, args.output, render=render)
    except DiagramError as error:
        print(f"{args.file}: {error}", file=sys.stderr)
        return 1
    print(target)
    return 0


def _icons_status(args: argparse.Namespace) -> int:
    from diagramforge.icons.catalog import cache_root, pack_rows

    rows = pack_rows()
    if args.json:
        print(json.dumps({"cache": str(cache_root()), "packs": rows}, indent=2))
        return 0
    print(f"icon cache: {cache_root()}")
    for row in rows:
        state = "committed" if row["committed"] else (", ".join(row["releases"]) or "not synced")
        print(f"{row['name']:<10} {row['icon_count']:>5} icons  release {row['release']}  {state}")
    return 0


def _icons_sync(args: argparse.Namespace) -> int:
    from diagramforge.icons.sync import IconPackError, sync_pack

    try:
        result = sync_pack(args.pack, source=args.source, release=args.release,
                           accept_terms=args.accept_terms)
    except IconPackError as error:
        print(str(error), file=sys.stderr)
        return 1
    for warning in result.warnings:
        print(f"warning: {warning}", file=sys.stderr)
    verb = "synced" if result.changed else "up to date"
    print(f"{result.pack} {result.release}: {verb}, {result.icon_count} icons in {result.cache_root}")
    return 0


def _icons_list(args: argparse.Namespace) -> int:
    from diagramforge.icons.catalog import IconLookupError, icon_rows

    try:
        rows = icon_rows(args.pack, args.search)
    except IconLookupError as error:
        print(str(error), file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps({"icons": rows, "search": args.search or ""}, indent=2))
        return 0
    for row in rows:
        state = "" if row["synced"] else "  (not synced)"
        print(f"{row['id']:<40} {row['title']}{state}")
    return 0


def _icons_show(args: argparse.Namespace) -> int:
    from diagramforge.icons.catalog import IconLookupError, icon_details

    try:
        details = icon_details(args.icon)
    except IconLookupError as error:
        print(str(error), file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(details, indent=2))
        return 0
    for key, value in details.items():
        print(f"{key}: {value}")
    return 0


def _card(args: argparse.Namespace) -> int:
    import yaml

    from diagramforge.card import check_card, render_card_svg, validate_card_data, write_card_png
    from diagramforge.model import DiagramError

    try:
        data = yaml.safe_load(args.file.read_text(encoding="utf-8"))
        if args.orientation:
            data["orientation"] = args.orientation
        card = validate_card_data(data)
    except (OSError, yaml.YAMLError, DiagramError) as error:
        print(f"diagramforge card: {error}", file=sys.stderr)
        return 1
    for level, message in check_card(card):
        print(f"diagramforge card: {level}: {message}", file=sys.stderr)
    svg = render_card_svg(card, args.scheme)
    output = args.output or args.file.with_suffix(f".{args.scheme}.svg" if args.scheme == "dark" else ".svg")
    output.write_text(svg, encoding="utf-8")
    print(output)
    if args.png:
        png = output.with_suffix(".png")
        write_card_png(svg, png, dpi=args.dpi)
        print(png)
    return 0


def _mindmap(args: argparse.Namespace) -> int:
    from diagramforge.mindmap import outline_to_mindmap
    from diagramforge.model import DiagramError, diagram_to_yaml

    try:
        text = args.file.read_text(encoding="utf-8")
        diagram = outline_to_mindmap(
            text, depth=args.depth, title=args.title, link_base=args.link_base, notes=not args.no_notes
        )
    except (OSError, UnicodeDecodeError, DiagramError) as error:
        print(f"diagramforge mindmap: {error}", file=sys.stderr)
        return 1
    source = diagram_to_yaml(diagram)
    if args.output is None:
        sys.stdout.write(source)
        return 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(source, encoding="utf-8")
    print(args.output)
    return 0


def _types(args: argparse.Namespace) -> int:
    from diagramforge.model import DIAGRAM_TYPE_NAMES
    from diagramforge.packs import PACKS, get_pack

    try:
        packs = (get_pack(args.pack),) if args.pack else PACKS
    except KeyError as error:
        print(error.args[0], file=sys.stderr)
        return 2
    if args.json:
        rows = [
            {"pack": pack.name, "title": pack.title, "description": pack.description, "types": list(pack.types)}
            for pack in packs
        ]
        print(json.dumps(rows, indent=2))
        return 0
    for pack in packs:
        print(f"{pack.name}: {pack.description}")
        for diagram_type in pack.types:
            print(f"  {diagram_type:<22} {DIAGRAM_TYPE_NAMES[diagram_type]}")
    return 0


def parser() -> argparse.ArgumentParser:
    """The argument parser, exposed for the documentation and the tests."""
    from diagramforge.exports import FORMATS

    top = argparse.ArgumentParser(prog=PROG, description="Draw, check and import architecture diagrams.")
    top.add_argument("--version", action="version", version=f"{PROG} {__version__}")
    commands = top.add_subparsers(dest="command", required=True)

    render = commands.add_parser("render", help="draw one diagram YAML file")
    render.add_argument("file", type=Path)
    render.add_argument("-o", "--output", type=Path, help="output file (default: beside the source)")
    render.add_argument("--to", choices=FORMATS, default="svg")
    render.add_argument("--width", type=int, help="PNG width in pixels")
    render.add_argument("--style", help="diagram style, as the YAML's own 'style' key")
    render.add_argument("--no-source", action="store_true", help="do not embed the YAML in SVG or PNG")
    render.add_argument(
        "--ids", action="store_true", help="SVG: one group per element, relation and boundary, for a reveal"
    )
    render.add_argument("--prefix", default="", help="with --ids, start every id with this")
    render.set_defaults(run=_render)

    check = commands.add_parser("check", help="report the rules a diagram breaks")
    check.add_argument("files", type=Path, nargs="+", help="diagram YAML or Markdown files")
    check.add_argument("--json", action="store_true")
    check.set_defaults(run=_check)

    report = commands.add_parser("report", help="measure each diagram: text size, crossings, bends, space")
    report.add_argument("file", type=Path, help="a diagram YAML file or a Markdown file with diagram blocks")
    report.add_argument("--baseline", type=Path, help="a saved report --json: show each metric's change")
    report.add_argument("--json", action="store_true")
    report.set_defaults(run=_report)

    layout = commands.add_parser("layout", help="print the YAML with every computed 'at' filled in")
    layout.add_argument("file", type=Path, help="a diagram YAML file or a Markdown file with diagram blocks")
    layout.add_argument("--suggest", action="store_true",
                        help="add only the missing 'at' entries, keeping comments and key order")
    layout.add_argument("--write", action="store_true", help="with --suggest, save them into the file")
    layout.set_defaults(run=_layout)

    imports = commands.add_parser("import", help="write a Mermaid, D2, draw.io or image diagram as YAML")
    imports.add_argument("file", type=Path)
    imports.add_argument("-o", "--output", type=Path, help="output YAML (default: beside the source)")
    imports.add_argument("--type", help="diagram type when the source does not say")
    imports.add_argument("--recognise", action="store_true", help="read a picture without embedded source")
    imports.set_defaults(run=_import)

    compare = commands.add_parser("compare", help="the redraw beside the original picture")
    compare.add_argument("file", type=Path, help="the diagram YAML")
    compare.add_argument("image", type=Path, help="the original picture")
    compare.add_argument("-o", "--output", type=Path, help="output PNG (default: <yaml>.compare.png)")
    compare.set_defaults(run=_compare)

    mindmap = commands.add_parser("mindmap", help="write a mind map of a Markdown file's headings")
    mindmap.add_argument("file", type=Path, help="Markdown (or Quarto) file")
    mindmap.add_argument("--depth", type=int, default=2, help="levels of headings under the topic (default: 2)")
    mindmap.add_argument("--title", help="topic when the file has several top-level headings")
    mindmap.add_argument("--link-base", help="page the file becomes; nodes link to its #anchors")
    mindmap.add_argument("--no-notes", action="store_true", help="leave out each section's first sentence")
    mindmap.add_argument("-o", "--output", type=Path, help="YAML file to write (default: standard output)")
    mindmap.set_defaults(run=_mindmap)

    card = commands.add_parser("card", help="draw a reference card or a process card as SVG (and PNG)")
    card.add_argument("file", type=Path, help="the card YAML (type reference-card or process)")
    card.add_argument("--scheme", choices=("light", "dark"), default="light")
    card.add_argument("--orientation", choices=("landscape", "portrait"), help="override the YAML's orientation")
    card.add_argument("--png", action="store_true", help="also write a PNG beside the SVG (needs WeasyPrint and pdftoppm)")
    card.add_argument("--dpi", type=int, default=200, help="PNG resolution (default: 200)")
    card.add_argument("-o", "--output", type=Path, help="SVG to write (default: beside the YAML)")
    card.set_defaults(run=_card)

    types = commands.add_parser("types", help="the diagram types, pack by pack")
    types.add_argument("--pack", help="only this pack, such as generic, architecture or security")
    types.add_argument("--json", action="store_true")
    types.set_defaults(run=_types)

    icons = commands.add_parser("icons", help="icon packs and their cache")
    icon_commands = icons.add_subparsers(dest="icons_command", required=True)
    status = icon_commands.add_parser("status", help="one row per pack")
    status.add_argument("--json", action="store_true")
    status.set_defaults(run=_icons_status)
    sync = icon_commands.add_parser("sync", help="download a pack into the icon cache")
    sync.add_argument("pack")
    sync.add_argument("--release", help="pack release (default: the pinned one)")
    sync.add_argument("--source", type=Path, help="a local copy of the vendor archive")
    sync.add_argument("--accept-terms", action="store_true", help="accept the vendor's terms")
    sync.set_defaults(run=_icons_sync)
    listing = icon_commands.add_parser("list", help="the indexed icons, or those a search finds")
    listing.add_argument("pack", nargs="?", help="only this pack")
    listing.add_argument("--search", help="match id, title, alias, category or technology")
    listing.add_argument("--json", action="store_true")
    listing.set_defaults(run=_icons_list)
    show = icon_commands.add_parser("show", help="the files, release and size of one icon")
    show.add_argument("icon", help="an icon id such as azure/aks")
    show.add_argument("--json", action="store_true")
    show.set_defaults(run=_icons_show)

    reveal = commands.add_parser("reveal", help="list the parts of a figure, or stage them step by step")
    reveal.add_argument(
        "file", type=Path, help="a Graphviz source (.dot), a diagram (.yaml or Markdown) or an SVG"
    )
    reveal.add_argument("--plan", help='steps separated by "|", part names by spaces: "a | b c | a->b"')
    reveal.add_argument(
        "--style", help="house style of a .dot source (default: transparent), or a diagram's style"
    )
    reveal.add_argument("--block", type=int, help="which diagram block of a Markdown file (from 1)")
    reveal.add_argument(
        "--prefix", default="", help="start every id of a diagram with this (two drawings on one page)"
    )
    reveal.add_argument("-o", "--output", type=Path, help="write the staged SVG here (default: stdout)")
    reveal.set_defaults(run=_reveal)

    graphviz = commands.add_parser("graphviz", help="render a book's Graphviz figures", add_help=False)
    graphviz.add_argument("rest", nargs=argparse.REMAINDER)
    graphviz.set_defaults(run=None)
    return top


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments[:1] == ["graphviz"]:
        from diagramforge import graphviz

        return graphviz.main(arguments[1:], prog=f"{PROG} graphviz")
    args = parser().parse_args(arguments)
    return int(args.run(args))


if __name__ == "__main__":
    raise SystemExit(main())
