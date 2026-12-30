"""The files of a release: which there are, and the bytes of each."""

from __future__ import annotations

import json
from typing import Any

from design_studio.drawings.document import tokens_css

from . import logo, raster
from .tokens import COLORS, DEFAULTS, SCALARS, THEMES, changed, counted, theme


__all__ = ["MIMES", "make", "plan"]


#: The type of a file by its kind.
MIMES = {
    "css": "text/css",
    "json": "application/json",
    "md": "text/markdown",
    "svg": "image/svg+xml",
    "png": "image/png",
    "ico": "image/x-icon",
}

#: The sizes of the PNGs of each asset.
SIZES = {
    "square": (16, 32, 48, 64, 128, 256, 512, 1024),
    "circle": (64, 128, 256, 512),
    "full-bleed": (256, 512, 1024),
    "text-only": (32, 64, 128, 256),
}


def plan() -> list[dict[str, Any]]:
    """Every file of a release in order: its ``name`` and ``kind``, and what :func:`make` draws it from."""
    marks = [{"name": f"nu-{one}.svg", "kind": "svg", "asset": one} for one in logo.ASSETS]
    lockups = [
        {"name": f"nustack-lockup-{one}.svg", "kind": "svg", "asset": "lockup", "theme": one}
        for one in THEMES
    ]
    pngs = [
        {"name": f"nu-{one}-{size}.png", "kind": "png", "asset": one, "size": size}
        for one, sizes in SIZES.items()
        for size in sizes
    ]
    return [
        {"name": "tokens.css", "kind": "css"},
        {"name": "tokens.json", "kind": "json"},
        {"name": "CHANGES.md", "kind": "md"},
        *marks,
        {"name": "nu-square-small.svg", "kind": "svg", "asset": "square", "small": True},
        *lockups,
        *pngs,
        {"name": "favicon.ico", "kind": "ico"},
    ]


def _css(tokens: dict[str, str], version: str) -> str:
    css = tokens_css(tokens, "auto")
    for mark, spaced in ((";", ";\n  "), ("{", " {\n  "), ("}", "\n}\n")):
        css = css.replace(mark, spaced)
    about = f"nustack design tokens {version}. Dawn on :root, Dusk when the system is dark."
    return f"/* {about} */\n{css}"


def _json(tokens: dict[str, str]) -> str:
    out: dict[str, dict[str, str]] = {
        name: {token: tokens[f"{name}:{token}"] for _, token, *_ in COLORS} for name in THEMES
    }
    for group, key, *_ in SCALARS:
        out.setdefault(group, {})[key.split(".", 1)[1]] = tokens[key]
    return json.dumps(out, indent=2) + "\n"


def _changes(tokens: dict[str, str], version: str) -> str:
    keys = changed(tokens)
    count = f"{counted(keys)} not at the default." if keys else "All tokens at their defaults."
    lines = [f"- `{key}`: {DEFAULTS[key]} -> {tokens[key]}" for key in sorted(keys)]
    return "\n".join([f"# {version}", "", count, "", *lines]) + "\n"


def _svg(tokens: dict[str, str], file: dict[str, Any]) -> str:
    if file["asset"] == "lockup":
        return logo.lockup(tokens, theme(tokens, file["theme"])["ink-1"])
    return logo.asset(tokens, file["asset"], small=file.get("small", False))


def make(tokens: dict[str, str], file: dict[str, Any], version: str) -> bytes:
    """The bytes of one ``file`` of :func:`plan`."""
    match file["kind"]:
        case "png":
            return raster.png(tokens, file["asset"], file["size"])
        case "ico":
            return raster.favicon(tokens)
        case "css":
            text = _css(tokens, version)
        case "json":
            text = _json(tokens)
        case "md":
            text = _changes(tokens, version)
        case _:
            text = _svg(tokens, file)
    return text.encode()
