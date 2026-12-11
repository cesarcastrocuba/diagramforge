"""The one door between DiagramForge and the program that embeds it.

Every other module imports what it needs from its host through this module, so the coupling is one
short list (``tests/test_host_boundary.py`` keeps it that way): the design tokens (the active set,
the default set, the key palette and the platform layer) and a way to give a PDF honest,
reproducible properties.

Standalone, DiagramForge answers with its own packaged tokens (``tokens/platform.json`` over
``tokens/builtin.json``, the look DocForge documents had when the package moved here) and writes
PDF properties with ``pypdf``. A host such as DocForge installs its own answers once with
:func:`set_host`, or for one block with :func:`use_host`, so a document's brand reaches its
diagrams.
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
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Protocol

__all__ = [
    "Host",
    "Tokens",
    "TokenSet",
    "builtin_data",
    "current_tokens",
    "default_host",
    "finalize_pdf",
    "load_tokens",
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


_DEFAULT = default_host()
_INSTALLED: Host | None = None
_ACTIVE: ContextVar[Host | None] = ContextVar("diagramforge_host", default=None)


def _host() -> Host:
    return _ACTIVE.get() or _INSTALLED or _DEFAULT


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
