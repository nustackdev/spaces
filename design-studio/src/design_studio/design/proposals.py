"""What the team of a new space proposes, and what the checks say of a proposal. The people are fictional."""

from __future__ import annotations

from . import checks
from .tokens import DEFAULTS, changes_of


__all__ = ["PAST", "PEOPLE", "POOL", "verdict"]


#: Who is on the team, and what they look after.
PEOPLE = {
    "Mira Okafor": "brand lead",
    "Tomás Rivera": "product, nuspace",
    "Lena Hartmann": "accessibility",
    "Kofi Mensah": "growth",
    "Ines Duarte": "docs",
    "Yuki Tanaka": "motion",
}


def _turned(key: str, value: str) -> dict[str, str]:
    return changes_of(DEFAULTS, key, value)


#: The proposals, in the order they come: ``(who, title, why, changes)``.
POOL: tuple[tuple[str, str, str, dict[str, str]], ...] = (
    (
        "Kofi Mensah",
        "Brighter Afterglow for the launch",
        "The primary button gets lost in the social card at thumbnail size. A lighter violet pops.",
        {
            "dusk:afterglow": "#a77ff0",
            "dawn:afterglow": "#a77ff0",
            "dusk:afterglow-hover": "#9a70e6",
            "dawn:afterglow-hover": "#9a70e6",
        },
    ),
    (
        "Tomás Rivera",
        "Rounder controls in nuspace",
        "Inputs and buttons read a little sharp next to the new cards. One step rounder, cards follow.",
        {"radius.md": "8", "radius.lg": "10"},
    ),
    (
        "Lena Hartmann",
        "Lift ink-3 on Dawn",
        "Labels in the light sidebar sit at 4.9 on ground-deep. A touch darker clears 5.5 without going loud.",
        {"dawn:ink-3": "#5f626a"},
    ),
    (
        "Yuki Tanaka",
        "Snappier menus",
        "Menus at 180ms feel late when you key through them. 150 still reads as motion, dialogs stay calm.",
        {"motion.base": "150", "motion.slow": "260"},
    ),
    (
        "Mira Okafor",
        "Afterglow, a few degrees warmer",
        "Next to Starlight the violet leans blue on most screens. Six degrees warmer keeps the two lights apart.",
        _turned("palette.afterglow-hue", "306"),
    ),
    (
        "Ines Duarte",
        "Reading text at 14",
        "Docs pages are long; 13 is right for tools and tight for prose. Base and controls up one step.",
        {"type.base": "14", "type.lg": "15"},
    ),
    (
        "Kofi Mensah",
        "Heavier titles",
        "Hero lines at 600 look polite in screenshots. 700 would carry the page.",
        {"type.title-weight": "700"},
    ),
    (
        "Lena Hartmann",
        "Starlight toward cyan",
        "Starlight and the first chart slot are close in hue. Turning Starlight eight degrees apart fixes it at the source.",
        _turned("palette.starlight-hue", "248"),
    ),
    (
        "Tomás Rivera",
        "A 5px grid for the dashboard",
        "The new dashboard packs better on fives. Only the spacing, nothing else moves.",
        {"space.unit": "5"},
    ),
    (
        "Mira Okafor",
        "A larger glyph on the tile",
        "At 32px the glyph looks small inside the tile. 600 of 1024 fills it without touching the edge.",
        {"mark.size": "600"},
    ),
    (
        "Ines Duarte",
        "A bigger hero line",
        "On wide screens the hero line stops short of the window. 64 fills the measure.",
        {"type.hero": "64"},
    ),
    (
        "Yuki Tanaka",
        "A cooler sky",
        "Dusk reads warm under the new violet. Four degrees toward violet sits better under it.",
        _turned("palette.ground-hue", "268"),
    ),
)


#: Decided before the space was made: ``(who, title, verdict, days ago)``.
PAST = (
    ("Lena Hartmann", "One focus ring, in Afterglow", "accepted", 6.2),
    ("Kofi Mensah", "A glow behind the hero", "declined", 4.8),
    ("Ines Duarte", "Figures in tables in the mono voice", "accepted", 3.1),
    ("Tomás Rivera", "Sidebar on ground-deep in both themes", "accepted", 1.7),
    ("Yuki Tanaka", "A spring on the dialog", "declined", 0.9),
)


def verdict(tokens: dict[str, str], changes: dict[str, str]) -> str:
    """What the checks say of ``changes``: ``clean``, ``1 failing`` or ``2 under target``."""
    before = checks.verdicts(tokens)
    after = checks.verdicts({**tokens, **changes})
    fails = sum(now == "fail" != before[key] for key, now in after.items())
    under = sum(now == "under target" and before[key] == "pass" for key, now in after.items())
    if fails:
        return f"{fails} failing"
    return f"{under} under target" if under else "clean"
