"""The one door between DiagramForge and the program that embeds it.

Every other module imports what it needs from its host through this module, so the coupling is one
short list (``tests/test_host_boundary.py`` keeps it that way): the design tokens (the active set,
the default set, the key palette and the platform layer) and a way to give a PDF honest,
reproducible properties.

Standalone, DiagramForge answers with its own packaged tokens (``tokens/platform.json`` over
``tokens/builtin.json``, the look DocForge documents had when the package moved out of DocForge) and writes
PDF properties with ``pypdf``. A host such as DocForge gives its own answers, so a document's
brand reaches its diagrams, in one of three ways (the first that applies wins):

1. :func:`use_host` for one block (one request, one test);
2. :func:`set_host` for the whole process;
3. an installed distribution that declares an entry point in the ``diagramforge.host`` group,
   naming a function that returns a :class:`Host`. It is looked up once, the first time a token or
   a PDF property is needed, so module constants computed at import already see the caller's
   tokens. Two such entry points are an error: the caller must choose with :func:`set_host`.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime
from functools import cache
from importlib import resources
from importlib.metadata import entry_points
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Protocol

__all__ = [
    "ENTRY_POINT_GROUP",
    "Host",
    "Tokens",
    "TokenSet",
    "builtin_data",
    "current_tokens",
    "default_host",
    "finalize_pdf",
    "load_tokens",
    "packaged_tokens_path",
    "platform_data",
    "set_host",
    "use_host",
]


class TokenSet(Protocol):
    """What the diagrams read from a token set; DocForge's ``Tokens`` model has the same shape."""

    diagram: dict[str, Any]
    type: Any

    def color_value(self, role: str, scheme: str = "print") -> str: ...


def _deep_merge(base: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(base)
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = deepcopy(value)
    return merged


@dataclass(frozen=True)
class Tokens:
    """The packaged token set: ``color``, ``type``, ``space``, ``diagram`` and ``contrast``."""

    data: dict[str, Any] = field(repr=False)

    @property
    def color(self) -> dict[str, dict[str, str]]:
        return self.data["color"]

    @property
    def type(self) -> SimpleNamespace:
        return SimpleNamespace(**self.data["type"])

    @property
    def diagram(self) -> dict[str, Any]:
        return self.data["diagram"]

    def color_value(self, role: str, scheme: str = "print") -> str:
        value = self.color[role].get(scheme)
        if value is None:
            raise ValueError(f"color.{role}.{scheme}: scheme is not defined")
        return value


def packaged_tokens_path(name: str = "builtin.json") -> Path:
    """The packaged token file ``name`` (``builtin.json``, the key palette, or ``platform.json``).

    The one copy of the document token model: DocForge reads its key palette here instead of
    keeping its own file (extraction plan, wave 2). A host must not answer :func:`builtin_data`
    through :func:`builtin_data` (it would ask itself); it reads this file.
    """
    if name not in ("builtin.json", "platform.json"):
        raise ValueError(f"no packaged token file {name!r}")
    return Path(str(resources.files("diagramforge").joinpath("tokens", name)))


def _packaged(name: str) -> dict[str, Any]:
    text = resources.files("diagramforge").joinpath("tokens", name).read_text(encoding="utf-8")
    data: dict[str, Any] = json.loads(text)
    return data


@cache
def _builtin() -> dict[str, Any]:
    return _packaged("builtin.json")


@cache
def _platform() -> dict[str, Any]:
    return _packaged("platform.json")


def _standalone_load(path: Path | str | None = None) -> Tokens:
    data = deepcopy(_platform())
    if path is not None:
        patch = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(patch, dict):
            raise ValueError(f"{path}: expected a JSON object")
        data = _deep_merge(data, patch)
    return Tokens(data)


@cache
def _standalone_default() -> Tokens:
    return _standalone_load()


def _standalone_finalize(path: Path, *, title: str, author: str, date: datetime) -> int:
    """Rebuild the PDF information dictionary: no tool name, a fixed date."""
    from pypdf import PdfReader, PdfWriter

    stamp = date.strftime("D:%Y%m%d%H%M%S") + "Z"
    writer = PdfWriter(clone_from=PdfReader(str(path)))
    info = writer._info.get_object()  # noqa: SLF001 - pypdf has no public eraser
    for key in ("/Creator", "/Producer"):
        if key in info:
            del info[key]
    metadata = {"/Author": author, "/CreationDate": stamp, "/ModDate": stamp}
    if title.strip():
        metadata["/Title"] = title.strip()
    writer.add_metadata(metadata)
    with open(path, "wb") as handle:
        writer.write(handle)
    return 0


@dataclass(frozen=True)
class Host:
    """Answers DiagramForge asks of the program that embeds it."""

    current_tokens: Callable[[], TokenSet]
    load_tokens: Callable[..., TokenSet]
    builtin_data: Callable[[], dict[str, Any]]
    platform_data: Callable[[], dict[str, Any]]
    finalize_pdf: Callable[..., int]


def default_host() -> Host:
    """DiagramForge on its own: packaged tokens and ``pypdf`` properties."""
    return Host(
        current_tokens=_standalone_default,
        load_tokens=_standalone_load,
        builtin_data=lambda: deepcopy(_builtin()),
        platform_data=lambda: deepcopy(_platform()),
        finalize_pdf=_standalone_finalize,
    )


ENTRY_POINT_GROUP = "diagramforge.host"

_DEFAULT = default_host()
_INSTALLED: Host | None = None
_ACTIVE: ContextVar[Host | None] = ContextVar("diagramforge_host", default=None)
_UNSEARCHED = object()
_discovered: object = _UNSEARCHED


def _discover() -> Host | None:
    found = sorted(entry_points(group=ENTRY_POINT_GROUP), key=lambda point: point.name)
    if not found:
        return None
    if len(found) > 1:
        names = ", ".join(f"{point.name} ({point.value})" for point in found)
        raise RuntimeError(
            f"several {ENTRY_POINT_GROUP} entry points are installed: {names}; "
            "choose one with diagramforge.host.set_host"
        )
    host = found[0].load()()
    if not isinstance(host, Host):
        raise TypeError(f"{found[0].value} returned {type(host).__name__}, not a diagramforge Host")
    return host


def _host() -> Host:
    global _discovered
    active = _ACTIVE.get() or _INSTALLED
    if active is not None:
        return active
    if _discovered is _UNSEARCHED:
        # While the host's own module loads, any question gets the standalone answer.
        _discovered = None
        _discovered = _discover()
    return _discovered if isinstance(_discovered, Host) else _DEFAULT


def set_host(host: Host | None) -> None:
    """Install a host for the whole process; ``None`` goes back to the standalone answers."""
    global _INSTALLED
    _INSTALLED = host


@contextmanager
def use_host(host: Host) -> Iterator[Host]:
    """Use ``host`` inside one block only (one request, one test)."""
    marker = _ACTIVE.set(host)
    try:
        yield host
    finally:
        _ACTIVE.reset(marker)


def current_tokens() -> TokenSet:
    """The active token set: a document's brand when the host scopes one."""
    return _host().current_tokens()


def load_tokens(path: Path | str | None = None) -> TokenSet:
    """The default token set, or the default with the brand patch at ``path``."""
    return _host().load_tokens(path) if path is not None else _host().load_tokens()


def builtin_data() -> dict[str, Any]:
    """The key palette as plain data, before any platform look."""
    return _host().builtin_data()


def platform_data() -> dict[str, Any]:
    """The default tokens as plain data: the key palette with the platform look applied."""
    return _host().platform_data()


def finalize_pdf(path: Path, *, title: str, author: str, date: datetime) -> int:
    """No tool name and a fixed date in a diagram PDF."""
    return _host().finalize_pdf(path, title=title, author=author, date=date)
