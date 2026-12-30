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
from collections.abc import Callable
from html import escape

from diagramforge.layout import build_scene
from diagramforge.model import parse_diagram
from diagramforge.svg import scene_to_svg

_EXAMPLE = re.compile(r"^```yaml\n(type:.*?)^```\n", re.S | re.M)
_EMBEDDED = re.compile(r"^````markdown\n```diagram\n(type:.*?)^```\n````\n", re.S | re.M)


Render = Callable[[str, str, str, str], str]
"""How a site shows an example: ``(image, source, block, kind) -> text``, where ``image`` is the
``<img>``, ``source`` what the reader copies, ``block`` the example's Markdown and ``kind``
``yaml`` or ``markdown`` (a ``diagram`` block inside a draft)."""


def image(source: str) -> str:
    """One YAML example drawn as an ``<img>`` (an SVG data URL) with the diagram's own alt text."""

    diagram = parse_diagram(source)
    svg = scene_to_svg(build_scene(diagram))
    data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    alt = getattr(diagram, "alt", None) or getattr(diagram, "title", None) or "Diagram"
    return f'<img src="data:image/svg+xml;base64,{data}" alt="{escape(str(alt), quote=True)}" loading="lazy">'


def drawing(source: str) -> str:
    """One YAML example drawn as a figure."""

    return f'<figure class="diagram-example">{image(source)}</figure>\n\n'


def _above(img: str, source: str, block: str, kind: str) -> str:
    return f'<figure class="diagram-example">{img}</figure>\n\n' + block


def example_sources(markdown: str) -> list[str]:
    """The YAML of every complete example of a page, in page order."""

    found = [(m.start(), m.group(1)) for m in _EXAMPLE.finditer(markdown)]
    found += [(m.start(), m.group(1)) for m in _EMBEDDED.finditer(markdown)]
    return [source for _, source in sorted(found)]


def draw_examples(markdown: str, render: Render = _above) -> str:
    """Draw every complete YAML example: by default the drawing above its source block; ``render``
    lets a site show the drawing and its source its own way (tabs on the documentation site)."""

    drawn = _EXAMPLE.sub(lambda m: render(image(m.group(1)), m.group(1), m.group(0), "yaml"), markdown)
    return _EMBEDDED.sub(
        lambda m: render(image(m.group(1)), f"```diagram\n{m.group(1)}```\n", m.group(0), "markdown"), drawn
    )
