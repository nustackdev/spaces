"""Posters, painted as SVG from the facts of a film. Nothing is fetched, so it all works offline."""

from __future__ import annotations

import colorsys
import hashlib
from urllib.parse import quote


__all__ = ["poster_url"]


#: A base hue and a motif per genre: the poster's look before the title's own jitter.
LOOKS = {
    "Sci-Fi": (212, "planet"),
    "Crime": (8, "blinds"),
    "Drama": (276, "faces"),
    "Horror": (350, "corridor"),
    "Thriller": (38, "rings"),
    "Western": (24, "sun"),
    "Animation": (158, "stars"),
    "Fantasy": (172, "stars"),
    "Action": (16, "bolt"),
    "Adventure": (32, "peaks"),
}


def _hex(h: float, s: float, light: float) -> str:
    r, g, b = colorsys.hls_to_rgb((h % 360) / 360, light, s)
    return f"#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}"


def _motif(kind: str, ink: str, rnd: int) -> str:
    """The shapes behind the title, in ``ink``, varied by ``rnd``."""
    if kind == "planet":
        cx, cy, r, tilt = (
            50 + rnd % 110,
            70 + (rnd >> 4) % 60,
            30 + (rnd >> 8) % 46,
            (rnd >> 12) % 50 - 25,
        )
        ring = (
            f'<ellipse cx="{cx}" cy="{cy}" rx="{r * 1.6:.0f}" ry="{r * 0.26:.0f}" fill="none" stroke="{ink}" stroke-width="3" opacity=".7" transform="rotate({tilt} {cx} {cy})"/>'
            if rnd % 3
            else f'<circle cx="{cx + r}" cy="{cy - r}" r="{r // 4}" fill="{ink}" opacity=".8"/>'
        )
        return (
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{ink}" opacity=".55"/>'
            + ring
            + "".join(
                f'<circle cx="{(rnd * (i + 3) * 37) % 200}" cy="{(rnd * (i + 7) * 53) % 170}" r="1.2" fill="#fff" opacity=".7"/>'
                for i in range(14)
            )
        )
    if kind == "blinds":
        step, angle = 16 + rnd % 14, (rnd >> 5) % 40 - 28
        return "".join(
            f'<rect x="-80" y="{i * step}" width="360" height="{step * 0.4:.0f}" fill="{ink}" opacity=".45" transform="rotate({angle} 100 100)"/>'
            for i in range(-2, 200 // step + 2)
        )
    if kind == "faces":
        return (
            f'<circle cx="78" cy="104" r="58" fill="{ink}" opacity=".5"/>'
            f'<circle cx="124" cy="104" r="58" fill="none" stroke="{ink}" stroke-width="4" opacity=".75"/>'
        )
    if kind == "corridor":
        lines = "".join(
            f'<line x1="100" y1="96" x2="{x}" y2="{y}" stroke="{ink}" stroke-width="2" opacity=".6"/>'
            for x, y in ((0, 0), (200, 0), (0, 200), (200, 200), (0, 96), (200, 96))
        )
        return lines + f'<rect x="84" y="74" width="32" height="46" fill="{ink}" opacity=".85"/>'
    if kind == "rings":
        return "".join(
            f'<circle cx="100" cy="98" r="{14 + i * 18}" fill="none" stroke="{ink}" stroke-width="{5 - i * 0.7:.1f}" opacity="{0.85 - i * 0.13:.2f}"/>'
            for i in range(5)
        )
    if kind == "sun":
        return (
            f'<circle cx="100" cy="128" r="54" fill="{ink}" opacity=".7"/>'
            '<rect x="0" y="128" width="200" height="80" fill="#000" opacity=".45"/>'
        )
    if kind == "bolt":
        return f'<polygon points="112,10 58,118 98,118 82,196 148,78 106,78" fill="{ink}" opacity=".6"/>'
    if kind == "peaks":
        return (
            f'<polygon points="-10,170 62,60 130,170" fill="{ink}" opacity=".55"/>'
            f'<polygon points="70,170 140,40 214,170" fill="{ink}" opacity=".8"/>'
        )
    return "".join(
        f'<circle cx="{(rnd * (i + 2) * 41) % 200}" cy="{(rnd * (i + 5) * 29) % 180}" r="{2 + (rnd >> i) % 5}" fill="{ink}" opacity=".7"/>'
        for i in range(22)
    )


def _lines(title: str, width: int = 11) -> list[str]:
    """The title in lines of about ``width`` characters, word by word."""
    out: list[str] = []
    for word in title.upper().split():
        if out and len(out[-1]) + 1 + len(word) <= width:
            out[-1] += " " + word
        else:
            out.append(word)
    return out[:4]


def _esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def paint(title: str, year: int, director: str, genres: list[str]) -> str:
    """A 2:3 poster as SVG text: a genre motif, the title set large, year and director small."""
    rnd = int(hashlib.blake2b(title.encode()).hexdigest()[:6], 16)
    hue, kind = LOOKS.get(next(iter(genres or []), ""), (rnd % 360, "stars"))
    hue += rnd % 24 - 12
    top, bottom, ink = _hex(hue, 0.55, 0.32), _hex(hue + 18, 0.6, 0.08), _hex(hue - 10, 0.85, 0.62)
    lines = _lines(title)
    size = min(30, int(176 / max(len(line) for line in lines) / 0.62))
    y0 = 262 - (len(lines) - 1) * size * 1.02 - 18
    text = "".join(
        f'<text x="14" y="{y0 + i * size * 1.02:.0f}" font-size="{size}" font-weight="800" fill="#fff" letter-spacing="-0.5">{_esc(line)}</text>'
        for i, line in enumerate(lines)
    )
    by = f"A FILM BY {director.upper()}" if director else "A FILM"
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 300" font-family="Inter, Helvetica, Arial, sans-serif">'
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient></defs>'
        '<rect width="200" height="300" fill="url(#g)"/>'
        f"{_motif(kind, ink, rnd)}"
        '<rect y="180" width="200" height="120" fill="#000" opacity=".25"/>'
        f'<text x="14" y="24" font-size="11" font-weight="600" fill="#fff" opacity=".8" letter-spacing="3">{year or ""}</text>'
        f"{text}"
        f'<text x="14" y="284" font-size="7.5" font-weight="600" fill="#fff" opacity=".7" letter-spacing="1.4">{_esc(by[:42])}</text>'
        "</svg>"
    )


def poster_url(film: dict) -> str:
    """A film's poster as a ``data:`` url, for a ``ui.ImageRef``."""
    svg = paint(
        film.get("title") or "",
        film.get("year") or 0,
        film.get("director") or "",
        film.get("genres") or [],
    )
    return "data:image/svg+xml;charset=utf-8," + quote(svg)
