"""Write the DiagramForge site (a Quarto website) from ``docs/`` and the package.

The site follows the common template of the forge sites (CoreForge ``CF-DEC-017``, DesignForge
``DF-DEC-014``): six sections in the top bar and the sidebar (Get started, Packs, Guides, Examples,
Reference, Project), the template's look and page parts, and Project pages generated from data.

The pages mirror ``docs/`` (``docs/specs/`` stays off the site). Around them the build writes:

- one page per diagram type, cut from its pack page at the type's ``##`` section (the table of
  ``docs/packs/types.md`` names each type's section), and the pack page with the list of its types;
- Packs (the packs and every type in one filterable table, with ``docs/packs/types.md``'s text) and
  Samples (every type's first example in a gallery that opens it beside its YAML), from
  ``diagramforge.packs``;
- Commands, from the ``diagramforge`` command's own argument parser;
- the Project pages and Dependencies and versions (``coreforge.projectsite``);
- a page at every address the site had before, which sends the reader to the new page.

Every complete YAML example is drawn with its source in tabs, with *Copy* and full screen
(``diagramforge.sitepages`` draws it, DesignForge ``figure_block`` shows it, ``DF-DEC-017``). Nothing
is counted or listed by hand: the packs, types, commands and versions are read at build time.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from html import escape
from pathlib import Path
from typing import Any

from coreforge import projectsite as ps
from coreforge import quartosite as qs
from coreforge import sitebuild as sb
from coreforge.sitebuild import demote, first_sentence, header, page_description, slug, split_sections
from coreforge.site import Link as LlmsLink
from coreforge.site import llms_txt, robots_txt

from diagramforge import sitepages
from diagramforge.packs import MOVED, PACKS

REPO = Path(__file__).resolve().parents[1]
DOCS = REPO / "docs"
OUT = REPO / "_docsite"
SITE_URL = "https://cesarcastrocuba.github.io/diagramforge/"
OWNER_REPO = "cesarcastrocuba/diagramforge"
REPOSITORY = f"https://github.com/{OWNER_REPO}"
RAW = f"https://raw.githubusercontent.com/{OWNER_REPO}/main/"
THEME = "_theme"
LAYER = "diagramforge.css"
SOCIAL = "og-diagramforge.png"
DESCRIPTION = (
    "DiagramForge draws architecture diagrams written as YAML: laid out once, drawn the same way "
    "as SVG, PDF, PNG, draw.io, Mermaid, PlantUML and native Word and PowerPoint shapes."
)

PROJECT = ps.Project(
    repo="diagramforge",
    title="DiagramForge",
    root=REPO,
    package="diagramforge",
    stack_page="../get-started/what-is-diagramforge.md#tech-stack",
)

ROOT_PAGES = {"README.md": "getting-started.md", "CONTRIBUTING.md": "contributing.md"}
"""Repository files outside ``docs/`` that are pages of the site."""
GENERATED = {
    "docs/decisions.md": "project/decisions.qmd",
    "STATUS.md": "project/status.qmd",
    "CHANGELOG.md": "project/changelog.qmd",
    "SECURITY.md": "project/security.qmd",
    "NOTICE.md": "project/licences.qmd",
    "docs/packs/types.md": "packs/index.qmd",
}
"""Repository files the generated Project pages show: a link to one goes to its page."""
INTERNAL = ("docs/specs/",)
GENERATED_PAGES = frozenset({
    "packs/index.qmd", "examples/samples.qmd", "reference/commands.qmd", ps.DEPENDENCIES,
    *(f"project/{name}.qmd" for name in ("status", "roadmap", "releases", "changelog", "decisions",
                                          "security", "licences")),
})
"""Pages the build writes, which a docs page links by their site path (``../project/status.qmd``)."""
PACK_NAMES = tuple(pack.name for pack in PACKS)

Page = tuple[str, str, str]

GET_STARTED: list[tuple[str, list[Page]]] = [
    ("", [("getting-started.md", "Overview", "signpost")]),
    ("First steps", [
        ("get-started/what-is-diagramforge.md", "What is DiagramForge", "info-circle"),
        ("get-started/install.md", "Install", "download"),
        ("get-started/quickstart.md", "Quickstart", "lightning"),
    ]),
    ("How it works", [
        ("concepts/writing.md", "Writing a diagram", "pencil"),
        ("concepts/layout.md", "Layout and routing", "bezier2"),
        ("concepts/look-and-host.md", "Look and the host", "palette"),
    ]),
    ("Help", [
        ("get-started/faq.md", "FAQ", "question-circle"),
        ("get-started/troubleshooting.md", "Troubleshooting", "wrench"),
    ]),
]
"""Get started, as on DocForge's site: the overview, then First steps, How it works and Help."""

GUIDES: list[Page] = [
    ("guides/which-type.md", "Which type to use", "signpost-split"),
    ("guides/in-documents.md", "Diagrams in documents", "file-earmark-richtext"),
    ("guides/office.md", "Word and PowerPoint", "file-earmark-slides"),
    ("guides/import.md", "Import a diagram", "box-arrow-in-down"),
    ("guides/icons.md", "Icons", "images"),
    ("guides/quality.md", "Quality report and checks", "clipboard-check"),
    ("guides/book-figures.md", "Book figures (Graphviz)", "book"),
    ("guides/reveal.md", "Step-by-step reveal", "collection-play"),
    ("guides/scaled-drawings.md", "Drawings to scale", "rulers"),
]
EXAMPLES: list[Page] = [
    ("examples/index.md", "Overview", "info-circle"),
    ("examples/samples.qmd", "Samples", "images"),
]
DESCRIBED = frozenset({
    "contributing.md", "onboarding.md", "architecture.md", "codebase-guide.md", "reference/python-api.md",
})
"""Docs pages of the Project and Reference sections: they open with a Description heading over their
lead, as the platform's Engineering and Project pages do (the generated ones get it from CoreForge)."""
FAQ = "get-started/faq.md"

REFERENCE: list[Page] = [
    ("reference/commands.qmd", "Commands", "terminal"),
    ("reference/python-api.md", "Python API", "code-slash"),
    (ps.DEPENDENCIES, "Dependencies and versions", "diagram-3"),
    ("glossary.md", "Glossary", "alphabet"),
]


# --------------------------------------------------------------------------- packs and types


TYPE_LINK = re.compile(r"\[`([a-z0-9-]+)`\]\(([a-z-]+)\.md#([a-z0-9-]+)\)")


def type_sections() -> dict[tuple[str, str], str]:
    """``(pack, section id) -> type``, from the table of ``docs/packs/types.md``."""
    table = (DOCS / "packs" / "types.md").read_text(encoding="utf-8")
    return {(pack, anchor): name for name, pack, anchor in TYPE_LINK.findall(table)}


def type_page(pack: str, name: str) -> str:
    return f"packs/{pack}/{name}.md"


# --------------------------------------------------------------------------- links


def _pack_page(relative: str) -> str | None:
    """A pack page (``docs/packs/<pack>.md``) is the pack's index; its type sections are pages."""
    match = re.fullmatch(r"packs/([a-z-]+)\.md", relative)
    return f"packs/{match.group(1)}/index.md" if match and match.group(1) in PACK_NAMES else None


SITE = sb.Docs(
    root=REPO,
    repository=REPOSITORY,
    root_pages=ROOT_PAGES,
    generated=GENERATED,
    generated_pages=GENERATED_PAGES,
    internal=INTERNAL,
    special=_pack_page,
)
published = SITE.published


def rewrite(text: str, source: str, here: str, sections: dict[tuple[str, str], str] | None = None) -> str:
    """Rewrite the links of ``source`` for the page at ``here``; a link to a type's section of a
    pack page goes to the type's page."""
    sections = type_sections() if sections is None else sections

    def target(path: str, anchor: str) -> tuple[str | None, str] | None:
        match = re.fullmatch(r"docs/packs/([a-z-]+)\.md", path)
        if match and anchor and (match.group(1), anchor) in sections:
            return type_page(match.group(1), sections[(match.group(1), anchor)]), ""
        return None

    return SITE.rewrite(text, source, here, target)


# --------------------------------------------------------------------------- page parts


BARE_DIAGRAM = re.compile(r"(?<!````markdown\n)^```diagram\n(type:.*?)^```\n", re.S | re.M)


def _figure(image: str, source: str, block: str = "", kind: str = "yaml") -> str:
    """A drawing with its source in tabs (Diagram, YAML or Markdown), Copy and full screen (both
    side by side): DesignForge's ``figure_block`` (``DF-DEC-017``)."""
    from designforge.quartosite import figure_block

    return sb.html_block(figure_block(image, source, source_label="Markdown" if kind == "markdown" else "YAML"))


def draw(markdown: str) -> str:
    """Every example drawn with its YAML in tabs; a bare ``diagram`` block (a figure of the page)
    too, so every drawing on the site shows the YAML that draws it."""
    drawn = sitepages.draw_examples(markdown, _figure)
    return BARE_DIAGRAM.sub(lambda match: _figure(sitepages.image(match.group(1)), match.group(1)), drawn)


def lead(body: str) -> str:
    """A page's lead for its header and meta description: the first sentence when it is short
    enough to show whole, else the first paragraph cut at a word."""
    sentence = first_sentence(body)
    return sentence if 0 < len(sentence) <= 200 else page_description(body)


def described(body: str) -> str:
    """A Description heading over a page's first paragraph."""
    text = body.lstrip()
    return text if text.startswith("## ") else "## Description {#description}\n\n" + text


def docs_page(title: str, body: str, source: str, *, raw: str, extra: dict[str, Any] | None = None) -> str:
    """A docs page: the header, the metadata line, the body with its examples drawn, the tools."""
    from designforge.quartosite import last_changed, page_meta, page_tools

    meta = page_meta(RAW + source, raw, last_changed(REPO, source))
    tools = page_tools(REPOSITORY, source, title)
    description = lead(body)
    return (header(title, description, **(extra or {})) + sb.html_block(meta) + "\n"
            + draw(body).strip() + "\n\n" + sb.html_block(tools))


def pack_and_type_pages(sections_map: dict[tuple[str, str], str]) -> dict[str, str]:
    """Every pack page and type page, by site path."""
    pages: dict[str, str] = {}
    for pack in PACKS:
        source = f"docs/packs/{pack.name}.md"
        raw = (REPO / source).read_text(encoding="utf-8")
        title, intro, sections = split_sections(raw)
        here = f"packs/{pack.name}/index.md"
        rows, kept, names = [], [], []
        for heading, body in sections:
            name = sections_map.get((pack.name, slug(heading)))
            if not name:
                kept.append(f"## {heading}\n{body}")
                continue
            names.append((name, heading))
            type_here = type_page(pack.name, name)
            examples = sitepages.example_sources(body)
            rows.append((f"{name}.html", heading, name, pack.title, first_sentence(body),
                         sitepages.image(examples[0]) if examples else "", examples[0] if examples else ""))
            text = rewrite(demote(body), source, type_here, sections_map)
            chip = (f"Type `{name}` · [{pack.title} pack](index.md) · "
                    f"[All packs and types](../index.qmd#types)")
            pages[type_here] = docs_page(heading, type_body(text, chip), source, raw=body)
        table = "\n## Types {#types}\n" + sb.html_block(types_table(rows, pack_filter=False))
        body = (described(rewrite(intro, source, here, sections_map)) + table + "\n"
                + rewrite("".join(kept), source, here, sections_map))
        pages[here] = docs_page(title, body, source, raw=raw)
        # Each type page ends with the other types of its pack, in reading order.
        for name, heading in names:
            others = " · ".join(f"[{h}]({n}.md)" for n, h in names if n != name)
            path = type_page(pack.name, name)
            pages[path] = pages[path].replace(
                "\n```{=html}\n<footer", f"\n## More in the {pack.title} pack\n\n{others}\n\n```{{=html}}\n<footer", 1)
    return pages


def type_body(text: str, chip: str) -> str:
    """A type's page: Description (what it shows, up to its first example), Example (the first
    example with its YAML), then Fields and checks (the rest of the section)."""
    first, _, rest = text.strip().partition("\n\n")
    match = re.search(r"^(?:```yaml\ntype:|````markdown\n```diagram\n)", rest, re.M)
    if not match:
        return f"## Description {{#description}}\n\n{first}\n\n{chip}\n\n{rest}\n"
    before, example = rest[: match.start()].strip(), rest[match.start():]
    fence = "````" if example.startswith("````") else "```"
    close = re.compile(rf"\n{fence}(?:\n|\Z)").search(example, len(fence))
    end = close.end() if close else len(example)
    block, after = example[:end], example[end:].strip()
    page = f"## Description {{#description}}\n\n{first}\n\n{chip}\n\n"
    page += (before + "\n\n" if before else "") + "## Example {#example}\n\n" + block + "\n"
    if after:
        page += ("\n" if after.startswith("## ") else "\n## Fields and checks {#fields}\n\n") + after + "\n"
    return page


def types_table(rows: list[tuple[str, str, str, str, str, str, str]], *, pack_filter: bool) -> str:
    """The types as a table: a small drawing (a click opens it large beside its YAML, with the
    type's page and the previous and next types), the type's name, the name in the YAML, its pack
    and when to use it. With ``pack_filter``, pack chips above filter the rows."""
    from designforge.quartosite import viewer_thumb

    def thumb(href: str, heading: str, image: str, source: str) -> str:
        return viewer_thumb(href=href, title=heading, drawing=image, source=source) if image else ""

    body = "".join(
        f'<tr data-filter-value="{escape(pack)}"><td class="dg-thumb">{thumb(href, heading, image, source)}</td>'
        f'<td><a href="{escape(href)}"><strong>{escape(heading)}</strong></a></td><td><code>{escape(name)}</code></td>'
        + (f"<td>{escape(pack)}</td>" if pack_filter else "")
        + f"<td>{ps.inline(when)}</td></tr>"
        for href, heading, name, pack, when, image, source in rows
    )
    head = ("<tr><th>Drawing</th><th>Type</th><th>In the YAML</th>" + ("<th>Pack</th>" if pack_filter else "")
            + "<th>When to use it</th></tr>")
    # Quarto would read the table as its own and fold the YAML of each drawing onto one line.
    table = f'<table class="table dg-types" data-quarto-disable-processing="true"><thead>{head}</thead><tbody>{body}</tbody></table>'
    if not pack_filter:
        return table
    counts = [(pack.title, len(pack.types)) for pack in PACKS]
    chips = f'<button type="button" class="site-chip" data-site-filter="" aria-pressed="true">All · {len(rows)}</button>'
    chips += "".join(f'<button type="button" class="site-chip" data-site-filter="{escape(t)}" aria-pressed="false">'
                     f"{escape(t)} · {n}</button>" for t, n in counts)
    return f'<div data-site-filter-scope><div class="site-filter">{chips}</div>{table}</div>'


def packs_index(sections_map: dict[tuple[str, str], str]) -> str:
    """One page for the packs and their types: the text of ``docs/packs/types.md``, a card per
    pack, then every type in one table that the pack chips filter."""
    from designforge.quartosite import cover_hue, shelf, shelf_card

    cards = []
    for index, pack in enumerate(PACKS):
        cards.append(shelf_card(
            href=f"{pack.name}/index.html", kicker="Pack", title=pack.title,
            heading=f"{pack.title} pack", chips=[f"{len(pack.types)} types", pack.name],
            text_line=pack.description,
            links=[("Open the pack", f"{pack.name}/index.html"), ("Samples", f"../examples/samples.html#{pack.name}")],
            colour=cover_hue(index)))
    raw = (DOCS / "packs" / "types.md").read_text(encoding="utf-8")
    _, intro, _ = split_sections(raw)
    # The text before the table: what a pack is, how to list the types; the table is drawn below.
    intro = intro.split("\n| Pack |", 1)[0].strip()
    rows = []
    for pack in PACKS:
        _, _, found = split_sections((DOCS / "packs" / f"{pack.name}.md").read_text(encoding="utf-8"))
        for heading, body in found:
            name = sections_map.get((pack.name, slug(heading)))
            if name:
                examples = sitepages.example_sources(body)
                rows.append((f"{pack.name}/{name}.html", heading, name, pack.title, first_sentence(body),
                             sitepages.image(examples[0]) if examples else "", examples[0] if examples else ""))
    count = len(rows)
    return (header("Packs and types", f"The {len(PACKS)} diagram packs of DiagramForge and their {count} types, "
                   "each with a drawing and when to use it.", **{"page-layout": "full"})
            + described(rewrite(intro, "docs/packs/types.md", "packs/index.qmd", sections_map)) + "\n"
            + "\n## Packs {#packs}\n" + sb.html_block(shelf(cards))
            + f"\n## All {count} types {{#types}}\n\nA chip shows one pack's types; a drawing opens large beside its YAML, "
                     "a name opens the type's page.\n"
            + sb.html_block(types_table(rows, pack_filter=True)))


def sample_cards(sections_map: dict[tuple[str, str], str]) -> list[tuple[Any, list[tuple[str, str, str, str]]]]:
    """Per pack, each type's first example: ``(type, title, page, YAML)``."""
    found = []
    for pack in PACKS:
        _, _, sections = split_sections((DOCS / "packs" / f"{pack.name}.md").read_text(encoding="utf-8"))
        cards = []
        for heading, body in sections:
            name = sections_map.get((pack.name, slug(heading)))
            examples = sitepages.example_sources(body) if name else []
            if examples:
                cards.append((name, heading, f"../packs/{pack.name}/{name}.html", examples[0]))
        found.append((pack, cards))
    return found


def samples_page(sections_map: dict[tuple[str, str], str]) -> str:
    from designforge.quartosite import gallery, gallery_card

    parts = [header("Samples", "Every diagram type drawn from its example, by pack.", **{"page-layout": "full"}),
             "One drawing per diagram type: the first example of its page, drawn by this release of "
             "DiagramForge. Open a drawing to see it large beside its YAML, copy the YAML, or go through "
             "every type with the arrows; its page has what each field means and more examples.\n"]
    for pack, cards in sample_cards(sections_map):
        items = [gallery_card(href=href, title=title, chip=name, drawing=sitepages.image(source), source=source)
                 for name, title, href, source in cards]
        parts.append(f"\n## {pack.title} pack {{#{pack.name}}}\n\n{pack.description}\n" + sb.html_block(gallery(items)))
    return "\n".join(parts)


def commands_page() -> str:
    """Every ``diagramforge`` command, its usage and options, from the command's own parser."""
    from diagramforge import cli

    intro = ("`diagramforge` (or `python -m diagramforge`) draws, checks and imports diagrams. This page is "
             "written from the command's own argument parser when the site is built, so it matches the "
             "release. A Markdown file stands for its fenced `diagram` blocks.")
    return sb.commands_page(cli.parser(), "diagramforge", "## Description {#description}\n\n" + intro,
                            instead={"graphviz": "Its options are in [Book figures (Graphviz)](../guides/book-figures.md)."})


# --------------------------------------------------------------------------- home


def home_page(sections_map: dict[tuple[str, str], str]) -> str:
    from designforge.quartosite import (
        Cover,
        Door,
        cover_hue,
        doors,
        feature_cards,
        front_matter,
        shelf,
        shelf_card,
        site_hero,
    )

    from diagramforge.exports import FORMATS

    types = sum(len(p.types) for p in PACKS)
    covers = []
    for index, pack in enumerate(PACKS[:3]):
        anchor = next(a for (p, a), n in sections_map.items() if p == pack.name and n == pack.types[0])
        covers.append(Cover(f"{pack.title} pack", _heading_of(pack.name, anchor), pack.types[0], cover_hue(index)))
    top = site_hero(
        pill=f"{len(PACKS)} packs · {types} types",
        title="Architecture diagrams",
        accent="written as YAML.",
        lede="Laid out once and drawn the same way everywhere: SVG, PDF, PNG, draw.io, Mermaid, "
             "PlantUML and native Word and PowerPoint shapes.",
        actions=[("Get started", "getting-started.html"), ("Browse the types", "packs/index.html#types")],
        facts=[(str(len(PACKS)), "packs"), (str(types), "diagram types"), (str(len(FORMATS)), "render formats")],
        covers=covers,
    )
    routes = doors([
        Door("get-started/quickstart.html", "Authors", "Draw a diagram",
             "Write a first YAML file, check it and render it.", "Quickstart", "pencil"),
        Door("guides/in-documents.html", "Teams", "Put diagrams in documents",
             "A diagram block in a DocForge draft, in Word, PDF and slides.", "The guide", "editions"),
        Door("examples/samples.html", "Readers", "See every type drawn",
             "One drawing per type, each with its YAML.", "Open the samples", "layout"),
    ])
    band = feature_cards("One engine", "What DiagramForge does", [
        ("layout", "One layout, every format", "The same scene drawn as SVG, PDF, PNG, draw.io, Mermaid, PlantUML, Word and PowerPoint."),
        ("check", "Checked before it is drawn", "Unknown fields, overlaps, crossings and vague labels reported with their rule name."),
        ("design", "The look of its caller", "Colours and fonts come from the host forge; standalone it uses its packaged tokens."),
        ("door", "No forge needed", "The diagramforge command draws a YAML file on its own. MIT licence."),
    ])
    cards = [shelf_card(href=f"packs/{p.name}/index.html", kicker="Pack", title=p.title, heading=f"{p.title} pack",
                        chips=[f"{len(p.types)} types"], text_line=p.description,
                        links=[("Open the pack", f"packs/{p.name}/index.html"),
                               ("Samples", f"examples/samples.html#{p.name}")],
                        colour=cover_hue(i)) for i, p in enumerate(PACKS)]
    return "\n".join([
        front_matter("DiagramForge", DESCRIPTION, body_classes="portal-home site-portal"),
        sb.html_block(top + routes),
        "## Packs {#packs}\n",
        sb.html_block(shelf(cards)),
        sb.html_block(band),
    ])


def _heading_of(pack: str, anchor: str) -> str:
    _, _, sections = split_sections((DOCS / "packs" / f"{pack}.md").read_text(encoding="utf-8"))
    return next((h for h, _ in sections if slug(h) == anchor), anchor)


# --------------------------------------------------------------------------- sections and config


def _have(path: str) -> bool:
    return path.endswith(".qmd") or (DOCS / path).is_file() or path in ROOT_PAGES.values()


def _links(pages: list[Page]) -> tuple[qs.Link, ...]:
    return tuple(qs.Link(path, text, icon) for path, text, icon in pages if _have(path))


def sections(sections_map: dict[tuple[str, str], str]) -> list[qs.Section]:
    get_started = qs.Section("Get started", "rocket-takeoff",
                             tuple(qs.Group(title, _links(pages)) for title, pages in GET_STARTED))
    catalogue = (qs.Link("packs/index.qmd", "All packs and types", "grid-3x3-gap"),)
    each = tuple(qs.Link(f"packs/{p.name}/index.md", f"{p.title} pack", "box") for p in PACKS)
    by_pack = []
    for pack in PACKS:
        _, _, found = split_sections((DOCS / "packs" / f"{pack.name}.md").read_text(encoding="utf-8"))
        types = [{"href": type_page(pack.name, n), "text": h} for h, _ in found
                 for n in [sections_map.get((pack.name, slug(h)))] if n]
        by_pack.append({"section": f"{pack.title} pack",
                        "contents": [{"href": f"packs/{pack.name}/index.md", "text": "Overview"}, *types]})
    packs = qs.Section("Packs", "boxes", (qs.Group("", catalogue), qs.Group("", each)),
                       sidebar_contents=(*({"href": link.href, "text": link.text} for link in catalogue), *by_pack))
    guides = qs.Section("Guides", "book", (qs.Group("", _links(GUIDES)),))
    examples = qs.Section("Examples", "collection", (qs.Group("", _links(EXAMPLES)),))
    reference = qs.Section("Reference", "journal-code", (qs.Group("", _links(REFERENCE)),))
    project = qs.project_section(lambda p: p if _have(p) else None)
    return [get_started, packs, guides, examples, reference, project]


def footer() -> str:
    from designforge.sitechrome import family_footer

    from diagramforge import __version__

    fonts = ('<a href="https://github.com/rsms/inter/blob/master/LICENSE.txt">Inter OFL</a>, '
             '<a href="https://github.com/JetBrains/JetBrainsMono/blob/master/OFL.txt">JetBrains Mono OFL</a>')
    links = [f"DiagramForge {escape(__version__)}", "Code: MIT", f"Fonts: {fonts}",
             f'<a href="{REPOSITORY}">Source</a>', f'<a href="{REPOSITORY}/issues">Report an issue</a>']
    return ('<strong class="footer-lead">DiagramForge: architecture diagrams written as YAML.</strong><br>'
            + " · ".join(links) + family_footer(SITE_URL))


def site_config(sections_map: dict[tuple[str, str], str], facts: dict[str, Any]) -> str:
    from designforge.quartosite import theme_format, theme_resources
    from designforge.sitechrome import family_menu, source_item

    html = theme_format(THEME, layer_name=LAYER)
    html.update(ps.giscus(PROJECT, facts))
    site = qs.Site(
        title="DiagramForge",
        url=SITE_URL,
        description=DESCRIPTION,
        repository=REPOSITORY,
        favicon=f"{THEME}/favicon.svg",
        social_image=f"{THEME}/{SOCIAL}",
        footer=footer(),
        post_render=("chrome.py",),
    )
    config = qs.quarto_config(
        site,
        sections(sections_map),
        html=html,
        after=[family_menu(), source_item(REPOSITORY)],
        resources=[*theme_resources(THEME), "robots.txt", "llms.txt", *redirects(sections_map)],
    )
    return qs.to_yaml(config)


# --------------------------------------------------------------------------- old addresses


REDIRECTS: dict[str, tuple[str, dict[str, str]]] = {
    "writing.html": ("concepts/writing.html", {
        "quality-report": "guides/quality.html#quality-report",
        "notation-checks": "guides/quality.html#checks-and-notation-warnings",
        "themes": "concepts/look-and-host.html#themes",
    }),
    "types.html": ("packs/index.html", {}),
    "packs/types.html": ("packs/index.html", {}),
    "embedding-and-layout.html": ("guides/office.html", {
        "two-way-relations": "concepts/layout.html#two-way-relations",
        "automatic-layout": "concepts/layout.html#automatic-layout",
        "flow-arrangement": "concepts/layout.html#flow-arrangement",
        "import-from-mermaid-or-d2": "guides/import.html#from-mermaid-or-d2",
        "import-from-drawio-plantuml-or-an-image": "guides/import.html#from-drawio-plantuml-or-an-image",
    }),
    "icons.html": ("guides/icons.html", {}),
    "in-documents.html": ("guides/in-documents.html", {}),
    "decisions.html": ("project/decisions.html", {}),
    "status.html": ("project/status.html", {}),
    "changelog.html": ("project/changelog.html", {}),
    "security.html": ("project/security.html", {}),
    "notice.html": ("project/licences.html", {}),
}
"""Every address of the site before the template (``site.toml``, until 0.7.0): the new page, and
the sections that moved to another page. The pack pages are added by :func:`redirects`."""


def redirects(sections_map: dict[tuple[str, str], str]) -> dict[str, str]:
    """A page at each old address that sends the reader on, keeping the section (``#id``)."""
    table = dict(REDIRECTS)
    for pack in PACKS:
        anchors = {a: f"packs/{pack.name}/{n}.html" for (p, a), n in sections_map.items() if p == pack.name}
        table[f"pack-{pack.name}.html"] = (f"packs/{pack.name}/index.html", anchors)
    # A type that moved to another pack keeps its old address and its old section of the old pack.
    for name, (old, new) in MOVED.items():
        table[f"packs/{old}/{name}.html"] = (f"packs/{new}/{name}.html", {})
        anchor = next(a for (p, a), n in sections_map.items() if p == new and n == name)
        table[f"pack-{old}.html"][1][anchor] = f"packs/{new}/{name}.html"
    return sb.redirect_pages(SITE_URL, table)


# --------------------------------------------------------------------------- the build


LAYER_CSS = """/* DiagramForge's layer on the template: the drawn examples and the types table. The drawing with its
   YAML, the gallery and its viewer are DesignForge's (DF-DEC-017). */
.dg-types td { vertical-align: middle; }
.dg-types td code { white-space: nowrap; }
.dg-types .dg-thumb { width: 7.5rem; }
.dg-types .dg-thumb img { display: block; max-width: 7rem; max-height: 3.6rem; width: auto; height: auto; margin: 0 auto; }
body.quarto-dark .dg-types .dg-thumb img { filter: invert(1) hue-rotate(180deg); }
@media (prefers-color-scheme: dark) { body:not(.quarto-light) .dg-types .dg-thumb img { filter: invert(1) hue-rotate(180deg); } }
.diagram-example { margin: 1.2rem 0 .6rem; padding: 1rem; background: transparent; border: 1px solid var(--border); border-radius: 12px; overflow-x: auto; }
/* Dark scheme: the drawing is inverted with its hues kept, so text and lines turn light (as in the books). */
body.quarto-dark .diagram-example img { filter: invert(1) hue-rotate(180deg); }
@media (prefers-color-scheme: dark) { body:not(.quarto-light) .diagram-example img { filter: invert(1) hue-rotate(180deg); } }
.diagram-example img { display: block; max-width: 100%; height: auto; margin: 0 auto; }
"""

CHROME = sb.chrome_script("docsite.build")
NOT_FOUND = sb.not_found_page("DiagramForge")


def _has_hero(html: str) -> bool:
    """A docs page's title becomes the hero; the home draws its own."""
    return "portal-home" not in html


def apply_chrome(site: Path) -> int:
    from designforge.quartosite import apply_chrome as chrome

    return chrome(Path(site), hero=_has_hero)


def llms() -> str:
    base = SITE_URL.rstrip("/")
    packs = [LlmsLink(f"{p.title} pack", f"{base}/packs/{p.name}/", p.description) for p in PACKS]
    guides = [LlmsLink(text, f"{base}/{path[:-3]}.html") for path, text, _ in GUIDES if _have(path)]
    start = [LlmsLink(text, f"{base}/{path[:-3]}.html") for _, pages in GET_STARTED for path, text, _ in pages if _have(path)]
    return llms_txt("DiagramForge", DESCRIPTION, [
        ("Start", start),
        ("Packs", packs),
        ("Guides", guides),
        ("Reference", [LlmsLink("Commands", f"{base}/reference/commands.html"),
                       LlmsLink("Python API", f"{base}/reference/python-api.html")]),
        ("Optional", [LlmsLink("Samples", f"{base}/examples/samples.html", "every diagram type drawn"),
                      LlmsLink("Source", REPOSITORY)]),
    ])


def build_site(out: Path = OUT, log: Callable[[str], None] = print) -> dict[str, int]:
    from designforge.quartosite import write_theme

    out = Path(out)
    sections_map = type_sections()
    from designforge.design import favicon_svg

    images = [p for p in [DOCS / "assets" / SOCIAL] if p.is_file()]
    write_theme(out / THEME, layer=LAYER_CSS, layer_name=LAYER, images=images)
    # The asset is a template ({{accent_solid}}, {{viewbox}}); the rendered mark carries the colours.
    (out / THEME / "favicon.svg").write_text(favicon_svg(), encoding="utf-8")
    pages: dict[str, str] = {}
    for source in sorted([*DOCS.rglob("*.md"), *(REPO / p for p in ROOT_PAGES)]):
        path = source.relative_to(REPO).as_posix()
        target = published(path)
        # Pack pages are cut into type pages; the Project pages are generated.
        if target is None or path in GENERATED or (path.startswith("docs/packs/") and path != "docs/packs/types.md"):
            continue
        raw = source.read_text(encoding="utf-8")
        title, _, _ = split_sections(raw)
        body = re.sub(r"\A#\s+.+?\n+", "", raw)
        if path == "README.md":
            title = "Overview"
        body = rewrite(body, path, target, sections_map)
        if target == FAQ:
            body = sb.faq_cards(body)
        elif target in DESCRIBED:
            body = described(body)
        pages[target] = docs_page(title or "DiagramForge", body, path, raw=raw)
    pages.update(pack_and_type_pages(sections_map))
    pages["packs/index.qmd"] = packs_index(sections_map)
    pages["examples/samples.qmd"] = samples_page(sections_map)
    pages["reference/commands.qmd"] = commands_page()
    pages["index.qmd"] = home_page(sections_map)
    pages["404.qmd"] = NOT_FOUND
    project = {p.relative_to(out).as_posix(): text for p, text in ps.project_pages(PROJECT, out).items()}
    # The licence section is README's, so its links are README's.
    project["project/licences.qmd"] = rewrite(project["project/licences.qmd"], "README.md", "project/licences.qmd", sections_map)
    pages.update(project)
    pages.update(redirects(sections_map))
    pages["_quarto.yml"] = site_config(sections_map, ps.load_facts(out))
    pages["chrome.py"] = CHROME
    pages["robots.txt"] = robots_txt(SITE_URL)
    pages["llms.txt"] = llms()
    for path, text in pages.items():
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    log(f"Wrote {len(pages)} files in {out}")
    return {"pages": len(pages), "types": sum(len(p.types) for p in PACKS)}


def check_site(out: Path = OUT) -> list[str]:
    """Every relative link of the generated pages resolves to a page or file of the site, and every
    diagram type has its page."""
    out = Path(out)
    problems = sb.check_links(out)
    for pack in PACKS:
        for name in pack.types:
            if not (out / type_page(pack.name, name)).is_file():
                problems.append(f"no page for the type {name}")
    return problems


def fetch_project(out: Path = OUT) -> dict[str, Any]:
    return ps.fetch_project(PROJECT, out)
