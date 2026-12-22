"""Write the DiagramForge site (a Quarto website) from ``docs/`` and the package.

The site follows the common template of the forge sites (CoreForge ``CF-DEC-017``, DesignForge
``DF-DEC-014``): six sections in the top bar and the sidebar (Get started, Packs, Guides, Examples,
Reference, Project), the template's look and page parts, and Project pages generated from data.

The pages mirror ``docs/`` (``docs/specs/`` stays off the site). Around them the build writes:

- one page per diagram type, cut from its pack page at the type's ``##`` section (the table of
  ``docs/packs/types.md`` names each type's section), and the pack page with the list of its types;
- All packs and Samples (every type's first example, drawn), from ``diagramforge.packs``;
- Commands, from the ``diagramforge`` command's own argument parser;
- the Project pages and Dependencies and versions (``coreforge.projectsite``);
- a page at every address the site had before, which sends the reader to the new page.

Every complete YAML example is drawn above its source (``diagramforge.sitepages``). Nothing is
counted or listed by hand: the packs, types, commands and versions are read at build time.
"""

from __future__ import annotations

import argparse
import json
import posixpath
import re
from collections.abc import Callable
from html import escape
from pathlib import Path
from typing import Any

from coreforge import projectsite as ps
from coreforge import quartosite as qs
from coreforge.site import Link as LlmsLink
from coreforge.site import llms_txt, robots_txt

from diagramforge import sitepages
from diagramforge.packs import PACKS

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
    ("guides/in-documents.md", "Diagrams in documents", "file-earmark-richtext"),
    ("guides/office.md", "Word and PowerPoint", "file-earmark-slides"),
    ("guides/import.md", "Import a diagram", "box-arrow-in-down"),
    ("guides/icons.md", "Icons", "images"),
    ("guides/quality.md", "Quality report and checks", "clipboard-check"),
    ("guides/book-figures.md", "Book figures (Graphviz)", "book"),
    ("guides/reveal.md", "Step-by-step reveal", "collection-play"),
]
EXAMPLES: list[Page] = [
    ("examples/index.md", "Overview", "info-circle"),
    ("examples/samples.qmd", "Samples", "images"),
]
REFERENCE: list[Page] = [
    ("reference/commands.qmd", "Commands", "terminal"),
    ("reference/python-api.md", "Python API", "code-slash"),
    (ps.DEPENDENCIES, "Dependencies and versions", "diagram-3"),
    ("glossary.md", "Glossary", "alphabet"),
]


# --------------------------------------------------------------------------- packs and types


def slug(heading: str) -> str:
    """The id Pandoc gives a heading: lower case, punctuation dropped, spaces as hyphens."""
    text = re.sub(r"[^\w\s-]", "", heading.strip().lower())
    return re.sub(r"\s+", "-", text).lstrip("0123456789-")


TYPE_LINK = re.compile(r"\[`([a-z0-9-]+)`\]\(([a-z-]+)\.md#([a-z0-9-]+)\)")


def type_sections() -> dict[tuple[str, str], str]:
    """``(pack, section id) -> type``, from the table of ``docs/packs/types.md``."""
    table = (DOCS / "packs" / "types.md").read_text(encoding="utf-8")
    return {(pack, anchor): name for name, pack, anchor in TYPE_LINK.findall(table)}


def type_page(pack: str, name: str) -> str:
    return f"packs/{pack}/{name}.md"


def split_sections(markdown: str) -> tuple[str, str, list[tuple[str, str]]]:
    """A page as its title, the text before the first ``##`` and its ``##`` sections
    ``(heading, body)``; a ``##`` inside a code fence is not a heading."""
    lines = markdown.splitlines(keepends=True)
    title = lines[0][2:].strip() if lines and lines[0].startswith("# ") else ""
    intro: list[str] = []
    sections: list[tuple[str, list[str]]] = []
    fence = ""
    for line in lines[1:] if title else lines:
        stripped = line.lstrip()
        match = re.match(r"(`{3,}|~{3,})", stripped)
        if match:
            mark = match.group(1)
            if not fence:
                fence = mark
            elif stripped.rstrip().startswith(fence[0] * len(fence)) and stripped.strip() == stripped.strip()[0] * len(stripped.strip()):
                fence = ""
        if not fence and line.startswith("## "):
            sections.append((line[3:].strip(), []))
            continue
        (sections[-1][1] if sections else intro).append(line)
    return title, "".join(intro), [(heading, "".join(body)) for heading, body in sections]


def first_sentence(markdown: str) -> str:
    """The first sentence of the first paragraph, as plain text."""
    description = page_description(markdown, 400)
    match = re.match(r"(.+?[.!?])(\s|$)", description)
    return match.group(1) if match else description


# --------------------------------------------------------------------------- links


def published(path: str) -> str | None:
    """The site path of the repository file ``path``; None when it is not a page of the site."""
    if path in ROOT_PAGES:
        return ROOT_PAGES[path]
    if path in GENERATED:
        return GENERATED[path]
    if not path.startswith("docs/") or path.startswith(INTERNAL):
        return None
    relative = path[len("docs/"):]
    if relative in GENERATED_PAGES:
        return relative
    if not relative.endswith(".md"):
        return None
    match = re.fullmatch(r"packs/([a-z-]+)\.md", relative)
    if match and match.group(1) in PACK_NAMES:
        return f"packs/{match.group(1)}/index.md"
    return relative if (DOCS / relative).is_file() else None


def github_url(path: str) -> str:
    kind = "tree" if path.endswith("/") or "." not in posixpath.basename(path) else "blob"
    return f"{REPOSITORY}/{kind}/main/{path.strip('/')}"


LINK = re.compile(r"(?<!!)\[([^\]\n]*)\]\(([^)\s]+)\)")
CODE_SPAN = re.compile(r"(`+)(?:(?!\1).)+?\1")


def site_target(path: str, anchor: str, sections: dict[tuple[str, str], str]) -> tuple[str | None, str]:
    """Where a link to ``path#anchor`` goes on the site: a type's section is the type's page."""
    match = re.fullmatch(r"docs/packs/([a-z-]+)\.md", path)
    if match and anchor and (match.group(1), anchor) in sections:
        return type_page(match.group(1), sections[(match.group(1), anchor)]), ""
    return published(path), anchor


def rewrite(text: str, source: str, here: str, sections: dict[tuple[str, str], str] | None = None) -> str:
    """Rewrite the relative links of ``source`` (a repository path) for the page at ``here`` (a
    site path): a page of the site becomes its relative address, any other repository file its
    GitHub address. Code blocks and code spans are left alone."""
    sections = type_sections() if sections is None else sections

    def fix(match: re.Match[str]) -> str:
        label, href = match.group(1), match.group(2)
        if re.match(r"^[a-z][a-z0-9+.-]*:", href) or href.startswith(("#", "{")):
            return match.group(0)
        target, _, anchor = href.partition("#")
        resolved = posixpath.normpath(posixpath.join(posixpath.dirname(source), target))
        if resolved.startswith(".."):
            return match.group(0)
        site, anchor = site_target(resolved, anchor, sections)
        if site is not None:
            new = posixpath.relpath(site, posixpath.dirname(here) or ".")
            return f"[{label}]({new}{'#' + anchor if anchor else ''})"
        return f"[{label}]({github_url(resolved)}{'#' + anchor if anchor else ''})"

    def line_links(line: str) -> str:
        # A link whose text is code (``[`x`](x.md)``) is a link; a link written inside code is not.
        spans = [code.span() for code in CODE_SPAN.finditer(line)]
        return LINK.sub(lambda m: m.group(0) if any(a < m.start() < b for a, b in spans) else fix(m), line)

    out, fence = [], ""
    for line in text.splitlines(keepends=True):
        match = re.match(r"\s*(`{3,}|~{3,})", line)
        if match:
            if not fence:
                fence = match.group(1)
            elif line.strip() == fence:
                fence = ""
            out.append(line)
            continue
        out.append(line if fence else line_links(line))
    return "".join(out)


# --------------------------------------------------------------------------- page parts


def page_description(body: str, limit: int = 160) -> str:
    """The first prose paragraph as plain text, cut at a word near ``limit`` characters."""
    for block in re.split(r"\n\s*\n", body):
        block = block.strip()
        if not block or block.startswith(("#", "|", "```", "~~~", "- ", "* ", ">", "<", "!", ":::", "1.")):
            continue
        text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", block)
        text = re.sub(r"[`*_]", "", " ".join(text.split()))
        if len(text) <= limit:
            return text
        return text[: limit - 1].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return ""


def _html(block: str) -> str:
    return "\n```{=html}\n" + block + "\n```\n"


def header(title: str, description: str = "", **extra: Any) -> str:
    data: dict[str, Any] = {"title": title}
    if description:
        data["description"] = description
    data.update(extra)
    # JSON values are YAML too.
    lines = [f"{key}: {json.dumps(value, ensure_ascii=False)}" for key, value in data.items()]
    return "---\n" + "\n".join(lines) + "\n---\n\n"


BARE_DIAGRAM = re.compile(r"(?<!````markdown\n)^```diagram\n(type:.*?)^```\n", re.S | re.M)


def draw(markdown: str) -> str:
    """Every example drawn above its YAML; a bare ``diagram`` block (a figure of the page, not an
    example) becomes its drawing alone."""
    drawn = sitepages.draw_examples(markdown)
    return BARE_DIAGRAM.sub(lambda match: sitepages.drawing(match.group(1)), drawn)


def docs_page(title: str, body: str, source: str, *, raw: str, extra: dict[str, Any] | None = None) -> str:
    """A docs page: the header, the metadata line, the body with its examples drawn, the tools."""
    from designforge.quartosite import last_changed, page_meta, page_tools

    meta = page_meta(RAW + source, raw, last_changed(REPO, source))
    tools = page_tools(REPOSITORY, source, title)
    description = page_description(body)
    return (header(title, description, **(extra or {})) + _html(meta) + "\n"
            + draw(body).strip() + "\n\n" + _html(tools))


def demote(markdown: str) -> str:
    """``###`` and deeper move up one level (a type section becomes a page)."""
    out, fence = [], False
    for line in markdown.splitlines(keepends=True):
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
        if not fence and re.match(r"#{3,6} ", line):
            line = line[1:]
        out.append(line)
    return "".join(out)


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
            rows.append(f"| [{heading}]({name}.md) | `{name}` | {first_sentence(body)} |")
            text = rewrite(demote(body), source, type_here, sections_map)
            chip = (f"Type `{name}` · [{pack.title} pack](index.md) · "
                    f"[All diagram types](../types.md)")
            first, _, rest = text.strip().partition("\n\n")
            pages[type_here] = docs_page(heading, f"{first}\n\n{chip}\n\n{rest}\n", source, raw=body)
        table = ("\n## Types {#types}\n\n| Type | Name in the YAML | When to use it |\n| --- | --- | --- |\n"
                 + "\n".join(rows) + "\n")
        body = rewrite(intro, source, here, sections_map) + table + "\n" + rewrite("".join(kept), source, here, sections_map)
        pages[here] = docs_page(title, body, source, raw=raw)
        # Each type page ends with the other types of its pack, in reading order.
        for name, heading in names:
            others = " · ".join(f"[{h}]({n}.md)" for n, h in names if n != name)
            path = type_page(pack.name, name)
            pages[path] = pages[path].replace(
                "\n```{=html}\n<footer", f"\n## More in the {pack.title} pack\n\n{others}\n\n```{{=html}}\n<footer", 1)
    return pages


def packs_index() -> str:
    from designforge.quartosite import cover_hue, shelf, shelf_card

    cards = []
    for index, pack in enumerate(PACKS):
        cards.append(shelf_card(
            href=f"{pack.name}/index.html", kicker="Pack", title=pack.title,
            heading=f"{pack.title} pack", chips=[f"{len(pack.types)} types", pack.name],
            text_line=pack.description,
            links=[("Open the pack", f"{pack.name}/index.html"), ("Its types", f"{pack.name}/index.html#types")],
            colour=cover_hue(index)))
    count = sum(len(p.types) for p in PACKS)
    return (header("All packs", f"The {len(PACKS)} diagram packs of DiagramForge and their {count} types.",
                   **{"page-layout": "full"})
            + f"Every diagram type belongs to one of {len(PACKS)} packs, the types of one field. A diagram's "
            "YAML names only its `type`, never its pack; `diagramforge types` lists them. "
            "[All diagram types](types.md) shows every type in one table.\n"
            + _html(shelf(cards)))


def sample_cards(sections_map: dict[tuple[str, str], str]) -> list[tuple[Any, list[tuple[str, str, str, str]]]]:
    """Per pack, each type's first example: ``(type, title, page, drawing)``."""
    found = []
    for pack in PACKS:
        _, _, sections = split_sections((DOCS / "packs" / f"{pack.name}.md").read_text(encoding="utf-8"))
        cards = []
        for heading, body in sections:
            name = sections_map.get((pack.name, slug(heading)))
            examples = sitepages.example_sources(body) if name else []
            if examples:
                cards.append((name, heading, f"../packs/{pack.name}/{name}.html", sitepages.drawing(examples[0])))
        found.append((pack, cards))
    return found


def samples_page(sections_map: dict[tuple[str, str], str]) -> str:
    parts = [header("Samples", "Every diagram type drawn from its example, by pack.", **{"page-layout": "full"}),
             "One drawing per diagram type: the first example of its page, drawn by this release of "
             "DiagramForge. Open a drawing for its YAML, what each field means and more examples.\n"]
    for pack, cards in sample_cards(sections_map):
        items = "".join(
            f'<a class="dg-sample" href="{escape(href)}">{figure.strip()}'
            f'<span class="dg-sample-title">{escape(title)}</span><code>{escape(name)}</code></a>'
            for name, title, href, figure in cards)
        parts.append(f"\n## {pack.title} pack {{#{pack.name}}}\n\n{pack.description}\n"
                     + _html(f'<div class="dg-samples">{items}</div>'))
    return "\n".join(parts)


def commands_page() -> str:
    """Every ``diagramforge`` command, its usage and options, from the command's own parser."""
    from diagramforge import cli

    top = cli.parser()
    parts = [header("Commands", "Every diagramforge command with its usage and options, read from the command itself."),
             "`diagramforge` (or `python -m diagramforge`) draws, checks and imports diagrams. This page is "
             "written from the command's own argument parser when the site is built, so it matches the "
             "release. A Markdown file stands for its fenced `diagram` blocks.\n"]

    def options(parser: argparse.ArgumentParser) -> str:
        rows = []
        for action in parser._actions:  # noqa: SLF001 - argparse has no public list
            if isinstance(action, (argparse._HelpAction, argparse._SubParsersAction)):  # noqa: SLF001
                continue
            name = ", ".join(action.option_strings) or action.dest
            choices = f" One of {', '.join(f'`{c}`' for c in action.choices)}." if action.choices else ""
            default = (f" Default `{action.default}`." if action.default not in (None, False, argparse.SUPPRESS)
                       and action.option_strings else "")
            rows.append(f"| `{name}` | {(action.help or '').replace('|', '\\|')}{choices}{default} |")
        return ("| Argument | What it does |\n| --- | --- |\n" + "\n".join(rows) + "\n") if rows else ""

    def walk(parser: argparse.ArgumentParser, prefix: str) -> None:
        for action in parser._actions:  # noqa: SLF001
            if not isinstance(action, argparse._SubParsersAction):  # noqa: SLF001
                continue
            helps = {choice.dest: choice.help for choice in action._choices_actions}  # noqa: SLF001
            for name, sub in action.choices.items():
                full = f"{prefix} {name}"
                if name == "graphviz":
                    parts.append(f"\n## `{full}`\n\n{helps.get(name, '')}. Its options are in "
                                 "[Book figures (Graphviz)](../guides/book-figures.md).\n")
                    continue
                nested = any(isinstance(a, argparse._SubParsersAction) for a in sub._actions)  # noqa: SLF001
                if nested:
                    parts.append(f"\n## `{full}`\n\n{helps.get(name, '').capitalize()}.\n")
                    walk(sub, full)
                    continue
                usage = " ".join(sub.format_usage().split()).replace("usage: ", "")
                level = "###" if prefix.count(" ") else "##"
                parts.append(f"\n{level} `{full}`\n\n{(helps.get(name) or '').capitalize()}.\n\n"
                             f"```text\n{usage}\n```\n\n" + options(sub))

    walk(top, "diagramforge")
    return "\n".join(parts)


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
        actions=[("Get started", "getting-started.html"), ("Browse the types", "packs/types.html")],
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
        _html(top + routes),
        "## Packs {#packs}\n",
        _html(shelf(cards)),
        _html(band),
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
    catalogue = (qs.Link("packs/index.qmd", "All packs", "grid-3x3-gap"),
                 qs.Link("packs/types.md", "All diagram types", "diagram-3"))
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
    "types.html": ("packs/types.html", {}),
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
    pages = {}
    for old, (new, anchors) in table.items():
        target = SITE_URL + new
        mapping = json.dumps({k: SITE_URL + v for k, v in anchors.items()})
        pages[old] = (
            "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
            f"<title>Moved: {escape(new)}</title>\n<link rel=\"canonical\" href=\"{escape(target)}\">\n"
            "<meta name=\"robots\" content=\"noindex\">\n"
            f"<script>(function(){{var m={mapping};var h=location.hash.slice(1);"
            f"location.replace(m[h]||(\"{target}\"+location.hash));}})();</script>\n"
            f"<noscript><meta http-equiv=\"refresh\" content=\"0; url={escape(target)}\"></noscript>\n"
            "</head>\n<body>\n"
            f"<p>This page moved: <a href=\"{escape(target)}\">{escape(target)}</a>.</p>\n</body>\n</html>\n"
        )
    return pages


# --------------------------------------------------------------------------- the build


LAYER_CSS = """/* DiagramForge's layer on the template: the drawn examples and the samples grid. */
.diagram-example { margin: 1.2rem 0 .6rem; padding: 1rem; background: transparent; border: 1px solid var(--border); border-radius: 12px; overflow-x: auto; }
/* Dark scheme: the drawing is inverted with its hues kept, so text and lines turn light (as in the books). */
body.quarto-dark .diagram-example img { filter: invert(1) hue-rotate(180deg); }
@media (prefers-color-scheme: dark) { body:not(.quarto-light) .diagram-example img { filter: invert(1) hue-rotate(180deg); } }
.diagram-example img { display: block; max-width: 100%; height: auto; margin: 0 auto; }
.dg-samples { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 17rem), 1fr)); gap: 1.2rem; margin: 1rem 0 2rem; }
.dg-sample { display: flex; flex-direction: column; gap: .45rem; padding: .8rem; background: var(--surface); border: 1px solid var(--border); border-radius: 12px; color: inherit; text-decoration: none; }
.dg-sample:hover, .dg-sample:focus-visible { border-color: var(--accent); }
.dg-sample .diagram-example { margin: 0; padding: .5rem; height: 11rem; display: flex; align-items: center; justify-content: center; overflow: hidden; }
.dg-sample .diagram-example img { max-height: 10rem; width: auto; }
.dg-sample-title { font-weight: 700; color: var(--accent); }
.dg-sample code { align-self: flex-start; font-size: .78rem; }
"""

CHROME = """# Quarto's post-render step: the template's chrome on every page (DesignForge DF-DEC-014).
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from docsite.build import apply_chrome  # noqa: E402

apply_chrome(Path(os.environ.get("QUARTO_PROJECT_OUTPUT_DIR", "_site")))
"""

NOT_FOUND = """---
title: "Page not found"
description: "This page is not on the DiagramForge site."
search: false
sitemap: false
---

The address may be old or mistyped. Search the site, or go back to the home page.

::: {.site-actions}
<button class="site-btn" type="button" data-handbook-search>Search the site</button>
[Home](index.qmd){.site-btn .site-btn-ghost}
:::
"""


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
        pages[target] = docs_page(title or "DiagramForge", rewrite(body, path, target, sections_map), path, raw=raw)
    pages.update(pack_and_type_pages(sections_map))
    pages["packs/index.qmd"] = packs_index()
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


HREF = re.compile(r'href="([^"]+)"|src="([^"]+)"')


def check_site(out: Path = OUT) -> list[str]:
    """Every relative link of the generated pages resolves to a page or file of the site, and every
    diagram type has its page."""
    out = Path(out)
    problems = []
    for page in sorted([*out.rglob("*.md"), *out.rglob("*.qmd")]):
        if any(part.startswith(("_", ".")) for part in page.relative_to(out).parts):
            continue
        text = page.read_text(encoding="utf-8")
        text = re.sub(r"```(?!\{=html\}).*?```", "", text, flags=re.S)
        text = re.sub(r"`[^`\n]*`", "", text)
        targets = [m.group(2) for m in LINK.finditer(text)]
        targets += [a or b for a, b in HREF.findall(text)]
        for href in targets:
            if re.match(r"^[a-z][a-z0-9+.-]*:", href) or href.startswith(("#", "{")):
                continue
            path = href.split("#")[0]
            if not path:
                continue
            target = (page.parent / path).resolve()
            candidates = [target]
            if target.suffix == ".html":
                candidates += [target.with_suffix(".qmd"), target.with_suffix(".md")]
            if path.endswith("/"):
                candidates += [target / "index.qmd", target / "index.md"]
            if not any(c.exists() for c in candidates):
                problems.append(f"{page.relative_to(out)}: {href}")
    for pack in PACKS:
        for name in pack.types:
            if not (out / type_page(pack.name, name)).is_file():
                problems.append(f"no page for the type {name}")
    return problems


def fetch_project(out: Path = OUT) -> dict[str, Any]:
    return ps.fetch_project(PROJECT, out)
