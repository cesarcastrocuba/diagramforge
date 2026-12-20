"""The pages of the DiagramForge documentation site, with every example drawn.

``python -m diagramforge.sitepages OUT`` copies the guides under ``docs/diagrams/`` into ``OUT``
and puts the drawing of each complete example above its source: a fenced ``yaml`` block that
starts with ``type:``, or a ``diagram`` block shown inside a ``markdown`` fence (how a draft embeds
it, as the infographic pack shows). CoreForge's docs-site generator then builds the site from ``OUT``
(``site.toml``). The drawings are SVG data URLs, so a page needs no extra files and two drawings
on one page cannot clash.
"""

from __future__ import annotations

import argparse
import base64
import re
from collections.abc import Sequence
from html import escape
from pathlib import Path

from diagramforge.layout import build_scene
from diagramforge.model import parse_diagram
from diagramforge.svg import scene_to_svg

GUIDES = Path("docs/diagrams")
"""The guides, relative to the repository root where the site is built."""

_EXAMPLE = re.compile(r"^```yaml\n(type:.*?)^```\n", re.S | re.M)
_EMBEDDED = re.compile(r"^````markdown\n```diagram\n(type:.*?)^```\n````\n", re.S | re.M)


def drawing(source: str) -> str:
    """One YAML example drawn as an ``<img>`` with the diagram's own alt text."""

    diagram = parse_diagram(source)
    svg = scene_to_svg(build_scene(diagram))
    data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    alt = getattr(diagram, "alt", None) or getattr(diagram, "title", None) or "Diagram"
    return (
        f'<figure class="diagram-example"><img src="data:image/svg+xml;base64,{data}" '
        f'alt="{escape(str(alt), quote=True)}" loading="lazy"></figure>\n\n'
    )


def draw_examples(markdown: str) -> str:
    """Put the drawing of every complete YAML example above its source block."""

    drawn = _EXAMPLE.sub(lambda match: drawing(match.group(1)) + match.group(0), markdown)
    return _EMBEDDED.sub(lambda match: drawing(match.group(1)) + match.group(0), drawn)


def write_pages(out: Path, guides: Path = GUIDES) -> list[Path]:
    """Write every guide, with its examples drawn, into ``out``; return the files written."""

    out.mkdir(parents=True, exist_ok=True)
    written = []
    for source in sorted(guides.glob("*.md")):
        target = out / source.name
        target.write_text(draw_examples(source.read_text(encoding="utf-8")), encoding="utf-8")
        written.append(target)
    return written


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m diagramforge.sitepages", description=__doc__.split("\n")[0])
    parser.add_argument("out", type=Path, help="folder for the generated pages, such as docs/site")
    parser.add_argument("--guides", type=Path, default=GUIDES, help="folder of the guides (default: docs/diagrams)")
    args = parser.parse_args(argv)
    written = write_pages(args.out, args.guides)
    print(f"sitepages: {len(written)} page(s) in {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
