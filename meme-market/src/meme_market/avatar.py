"""A picture for every coin, painted from its mint: the same coin looks the same everywhere.

A coin's own picture shows only when that is turned on in the settings.
"""

from __future__ import annotations

import colorsys
import hashlib
from html import escape
from urllib.parse import quote


__all__ = ["picture_of"]


def _color(hue: float, saturation: float, lightness: float) -> str:
    rgb = colorsys.hls_to_rgb(hue % 360 / 360, lightness, saturation)
    return "#" + "".join(f"{int(part * 255):02x}" for part in rgb)


def _avatar(mint: str, symbol: str) -> str:
    """An SVG: a gradient, three circles and the ticker."""
    seed = hashlib.blake2b(mint.encode(), digest_size=16).digest()
    hue = seed[0] * 360 / 256
    top, bottom = _color(hue, 0.7, 0.55), _color(hue + 40 + seed[1] % 80, 0.65, 0.32)
    circles = "".join(
        f'<circle cx="{10 + seed[2 + i] % 80}" cy="{10 + seed[5 + i] % 80}" r="{14 + seed[8 + i] % 22}" '
        f'fill="{_color(hue + 120 + 60 * i + seed[11 + i] % 40, 0.8, 0.62)}" opacity=".55"/>'
        for i in range(3)
    )
    letters = (symbol or mint[:4]).upper()[:5]
    size = {4: 26, 5: 20}.get(len(letters), 34)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" font-family="Inter, Helvetica, Arial, sans-serif">'
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{top}"/>'
        f'<stop offset="1" stop-color="{bottom}"/></linearGradient></defs>'
        f'<rect width="100" height="100" rx="22" fill="url(#g)"/>{circles}'
        f'<text x="50" y="50" dy=".35em" text-anchor="middle" font-size="{size}" font-weight="800" '
        f'fill="#fff" letter-spacing="-0.5">{escape(letters)}</text></svg>'
    )


def picture_of(coin: dict, own: bool) -> str:
    """The address of a coin's picture: its ``own`` if that is asked for and known, else the painted one."""
    painted = "data:image/svg+xml;charset=utf-8," + quote(_avatar(coin["mint"], coin["symbol"]))
    return (own and coin["picture"]) or painted
