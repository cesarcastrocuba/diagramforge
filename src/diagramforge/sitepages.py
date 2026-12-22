"""The drawn examples of the DiagramForge documentation site.

The site's builder (``docsite/`` at the repository root, which also uses CoreForge and
DesignForge, so it stays outside this package) puts the drawing of each complete example above
its source: a fenced ``yaml`` block that starts with ``type:``, or a ``diagram`` block shown inside
a ``markdown`` fence (how a draft embeds it, as the infographic pack shows). The drawings are SVG
data URLs, so a page needs no extra files and two drawings on one page cannot clash.
"""

from __future__ import annotations

import base64
import re
from html import escape

from diagramforge.layout import build_scene
from diagramforge.model import parse_diagram
from diagramforge.svg import scene_to_svg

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


def example_sources(markdown: str) -> list[str]:
    """The YAML of every complete example of a page, in page order."""

    found = [(m.start(), m.group(1)) for m in _EXAMPLE.finditer(markdown)]
    found += [(m.start(), m.group(1)) for m in _EMBEDDED.finditer(markdown)]
    return [source for _, source in sorted(found)]


def draw_examples(markdown: str) -> str:
    """Put the drawing of every complete YAML example above its source block."""

    drawn = _EXAMPLE.sub(lambda match: drawing(match.group(1)) + match.group(0), markdown)
    return _EMBEDDED.sub(lambda match: drawing(match.group(1)) + match.group(0), drawn)
