"""Meridian, a made-up network of small observatories: what the pages of :mod:`.site` are about.

All of it is fixed, so a page that is drawn twice is the same. :func:`sky` draws a picture of a night
sky as SVG, so there is nothing to fetch.
"""

from __future__ import annotations

import datetime
import math
import random
from urllib.parse import quote


__all__ = [
    "INSTRUMENTS",
    "NIGHTS",
    "SITES",
    "instrument",
    "night_labels",
    "night_series",
    "plan",
    "sky",
]


#: The observing sites, west to east.
SITES = ("Atacama", "La Palma", "Namibia", "Siding Spring")

#: Nights the dashboard charts, oldest first, up to and with :data:`TONIGHT`.
NIGHTS = 30

#: The night every page is drawn on.
TONIGHT = datetime.date(2026, 10, 25)


#: What there is to observe with. ``seed`` and ``hue`` pick the picture, and ``targets`` are for tonight:
#: what, for which program, and how it is exposed.
INSTRUMENTS = (
    {
        "id": "kestrel",
        "name": "Kestrel 2",
        "kind": "Reflector",
        "aperture": "0.6 m",
        "site": "Atacama",
        "status": "open",
        "queue": 12,
        "seeing": 0.7,
        "summary": "Wide field CMOS reflector for transients and variable stars.",
        "seed": 7,
        "hue": "violet",
        "facts": {
            "Focal ratio": "f/6.5",
            "Camera": "IMX455 mono",
            "Field of view": "1.4 deg",
            "Altitude": "2,400 m",
        },
        "targets": (
            ("SN 2026xk", "Transients", "12 x 180 s, r"),
            ("WASP-121 b", "Exoplanets", "Transit, 2.5 h"),
            ("M83", "Deep sky", "24 x 300 s, L R G B"),
            ("RR Lyrae field 4", "Variable stars", "60 x 60 s, V"),
        ),
    },
    {
        "id": "osprey",
        "name": "Osprey",
        "kind": "Refractor",
        "aperture": "0.2 m",
        "site": "La Palma",
        "status": "open",
        "queue": 5,
        "seeing": 0.9,
        "summary": "Fast apochromat for nebulae and narrowband imaging.",
        "seed": 11,
        "hue": "blue",
        "facts": {
            "Focal ratio": "f/4.8",
            "Camera": "IMX571 mono",
            "Field of view": "2.9 deg",
            "Altitude": "2,370 m",
        },
        "targets": (
            ("NGC 7000", "Deep sky", "36 x 300 s, H alpha"),
            ("IC 1396", "Deep sky", "24 x 300 s, S II"),
            ("M33", "Outreach", "20 x 180 s, L R G B"),
            ("NGC 1499", "Deep sky", "30 x 300 s, H alpha"),
        ),
    },
    {
        "id": "harrier",
        "name": "Harrier",
        "kind": "Spectrograph",
        "aperture": "1.0 m",
        "site": "Namibia",
        "status": "busy",
        "queue": 21,
        "seeing": 1.1,
        "summary": "Echelle spectrograph on a meter class mount, for radial velocities.",
        "seed": 23,
        "hue": "teal",
        "facts": {
            "Focal ratio": "f/8",
            "Camera": "CCD231, 4k",
            "Resolution": "R 48,000",
            "Altitude": "1,820 m",
        },
        "targets": (
            ("HD 209458", "Exoplanets", "6 x 1200 s"),
            ("Proxima Centauri", "Exoplanets", "4 x 1800 s"),
            ("Beta Pictoris", "Transients", "8 x 900 s"),
            ("AU Microscopii", "Variable stars", "6 x 1200 s"),
        ),
    },
    {
        "id": "merlin",
        "name": "Merlin",
        "kind": "Reflector",
        "aperture": "0.4 m",
        "site": "Siding Spring",
        "status": "closed",
        "queue": 0,
        "seeing": 1.3,
        "summary": "Southern sky survey scope, down for a mirror recoat until Friday.",
        "seed": 31,
        "hue": "rose",
        "facts": {
            "Focal ratio": "f/3.8",
            "Camera": "KAF-16803",
            "Field of view": "1.9 deg",
            "Altitude": "1,165 m",
        },
        "targets": (),
    },
    {
        "id": "kite",
        "name": "Kite",
        "kind": "Solar",
        "aperture": "0.15 m",
        "site": "La Palma",
        "status": "open",
        "queue": 3,
        "seeing": 1.4,
        "summary": "Hydrogen alpha solar telescope, on the Moon and the planets after dusk.",
        "seed": 43,
        "hue": "amber",
        "facts": {
            "Focal ratio": "f/7",
            "Camera": "IMX174 mono",
            "Field of view": "0.6 deg",
            "Altitude": "2,370 m",
        },
        "targets": (
            ("Saturn", "Outreach", "2 min of video"),
            ("The Moon, Tycho", "Outreach", "90 s of video"),
            ("Jupiter", "Outreach", "2 min of video"),
        ),
    },
    {
        "id": "falcon",
        "name": "Falcon",
        "kind": "Reflector",
        "aperture": "0.8 m",
        "site": "Atacama",
        "status": "open",
        "queue": 9,
        "seeing": 0.6,
        "summary": "Photometry workhorse with a filter wheel of twelve.",
        "seed": 53,
        "hue": "blue",
        "facts": {
            "Focal ratio": "f/8",
            "Camera": "CCD47, 1k",
            "Field of view": "0.3 deg",
            "Altitude": "2,400 m",
        },
        "targets": (
            ("HD 209458 b", "Exoplanets", "Transit, 3 h"),
            ("AM Herculis", "Variable stars", "120 x 30 s, B"),
            ("GRB 261024A", "Transients", "20 x 120 s, i"),
            ("Eros", "Outreach", "40 x 60 s, V"),
        ),
    },
)


def instrument(id: str) -> dict:
    """One by its id, the first when there is none with it."""
    return next((one for one in INSTRUMENTS if one["id"] == id), INSTRUMENTS[0])


def plan(scope: dict) -> list[dict]:
    """Tonight on this instrument: a row for each target, from dusk to dawn."""
    times, states = ("21:05", "22:10", "00:45", "03:20"), ("Running", "Queued", "Queued", "Queued")
    rows = [
        (time, *target, state)
        for time, target, state in zip(times, scope["targets"], states, strict=False)
    ]
    if rows:
        rows.insert(0, ("20:41", "Astronomical dusk", "Calibration", "Flats, 30 x 2 s", "Done"))
        rows.append(("05:52", "Astronomical dawn", "Calibration", "Darks, 20 x 300 s", "Queued"))
    keys = ("time", "target", "program", "exposure", "status")
    return [dict(zip(keys, row, strict=True)) for row in rows]


def night_labels(n: int = NIGHTS) -> list[str]:
    """The last ``n`` nights as axis labels, "Sep 26" to "Oct 25"."""
    days = [TONIGHT - datetime.timedelta(days=k) for k in range(n - 1, -1, -1)]
    return [f"{d:%b} {d.day}" for d in days]


def night_series(
    seed: int, base: float, swing: float, n: int = NIGHTS, places: int = 1
) -> list[float]:
    """``n`` nights of a value wandering around ``base`` by up to ``swing``, rounded to ``places``."""
    rng = random.Random(seed)  # noqa: S311 -- seeded on purpose: a chart, not a secret
    out = []
    for i in range(n):
        wave = math.sin(i / 4.2 + seed) * 0.5 + math.sin(i / 1.7 + seed * 0.3) * 0.25
        out.append(round(base + swing * (wave + rng.uniform(-0.35, 0.35)), places))
    return out


# The nebula colors per hue: a deep ground, then two glows. Fixed hex rather
# than kit tokens, since a data URI image never sees the page's CSS.
_HUES = {
    "violet": ("#0b0820", "#8946db", "#1e63b8"),
    "blue": ("#060b1d", "#1e63b8", "#2aa3a0"),
    "teal": ("#04110f", "#1f8f7a", "#1e63b8"),
    "rose": ("#13060f", "#c2417a", "#8946db"),
    "amber": ("#140b04", "#d1782a", "#c2417a"),
}


def sky(seed: int, hue: str = "violet", width: int = 800, height: int = 450) -> str:
    """A night sky as an SVG data URI: a ground, two soft glows and a field of stars.

    Args:
        seed: picks the stars and where the glows sit. The same seed is the
            same picture.
        hue: one of violet, blue, teal, rose, amber.
        width: the picture's width in px; with ``height``, its aspect too.
        height: the picture's height in px.
    """
    rng = random.Random(seed)  # noqa: S311 -- seeded on purpose: a picture, not a secret
    ground, glow, second = _HUES[hue]
    gx, gy = rng.uniform(0.25, 0.75) * width, rng.uniform(0.3, 0.7) * height
    sx, sy = rng.uniform(0.1, 0.9) * width, rng.uniform(0.2, 0.8) * height
    stars = []
    for _ in range(110):
        x, y = rng.uniform(0, width), rng.uniform(0, height)
        r = rng.choice((0.5, 0.6, 0.7, 0.8, 1.0, 1.0, 1.3, 1.8))
        stars.append(
            f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" opacity="{rng.uniform(0.35, 1):.2f}"/>'
        )
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}">'
        "<defs>"
        f'<radialGradient id="a" cx="{gx / width:.2f}" cy="{gy / height:.2f}" r="0.6">'
        f'<stop offset="0" stop-color="{glow}" stop-opacity="0.75"/>'
        f'<stop offset="1" stop-color="{glow}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="b" cx="{sx / width:.2f}" cy="{sy / height:.2f}" r="0.45">'
        f'<stop offset="0" stop-color="{second}" stop-opacity="0.55"/>'
        f'<stop offset="1" stop-color="{second}" stop-opacity="0"/></radialGradient>'
        "</defs>"
        f'<rect width="{width}" height="{height}" fill="{ground}"/>'
        f'<rect width="{width}" height="{height}" fill="url(#a)"/>'
        f'<rect width="{width}" height="{height}" fill="url(#b)"/>'
        f'<g fill="#fff">{"".join(stars)}</g>'
        "</svg>"
    )
    # Only what a data URI cannot carry as is gets escaped, which keeps it small.
    return "data:image/svg+xml;charset=utf-8," + quote(svg, safe=" =:/'\".,-")
