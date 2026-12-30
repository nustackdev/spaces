"""The tokens: every one with its default and its use, and the math that moves many at once.

The tokens of a system are one flat ``key -> str`` dict, with all keys always there. A color has
a value for each theme, ``dusk:<token>`` and ``dawn:<token>``. Everything else has one,
``<group>.<name>``, as ``type.base`` or ``mark.size``.

The four of :data:`LEVERS` are tokens too: the hue and the tint of the grounds, the hue of
Afterglow and that of Starlight. Setting one turns every color it governs, and each keeps its
lightness: the palette moves as one.
"""

from __future__ import annotations

import math

from . import color


__all__ = [
    "COLORS",
    "DEFAULTS",
    "LEVERS",
    "RANGES",
    "SCALARS",
    "THEMES",
    "accepts",
    "changed",
    "changes_of",
    "counted",
    "difference",
    "num",
    "theme",
]


THEMES = ("dusk", "dawn")


#: Every color token: ``(group, token, dusk, dawn, use)``, in the order they show.
COLORS: tuple[tuple[str, str, str, str, str], ...] = (
    ("ground", "ground-deep", "#13161d", "#f7f8fa", "sidebars, wells, status bars"),
    ("ground", "ground", "#15181f", "#f9fafc", "the page canvas"),
    ("ground", "ground-raised", "#191c24", "#ffffff", "app main, the page"),
    ("ground", "ground-card", "#1e222a", "#ffffff", "cards, panels"),
    ("ground", "ground-overlay", "#292e37", "#ffffff", "menus, popovers, dialogs"),
    ("ground", "ground-hover", "#2e333d", "#f1f2f4", "an opaque hover step"),
    ("line", "line-subtle", "#232831", "#e5e6e8", "hairlines inside surfaces"),
    ("line", "line", "#2d323d", "#d9dadc", "default borders, dividers"),
    ("line", "line-strong", "#444a57", "#b3b4b6", "control edges, emphasis"),
    ("ink", "ink-1", "#eceef4", "#1a1d24", "primary text"),
    ("ink", "ink-2", "#bcc1cc", "#4e5158", "secondary text"),
    ("ink", "ink-3", "#9ba2ae", "#6a6d74", "labels, metadata"),
    ("ink", "ink-4", "#777d8a", "#8a8e94", "placeholders, disabled"),
    ("ink", "ink-twilight", "#abb2e3", "#5758af", "second tone of headlines"),
    ("afterglow", "afterglow", "#8946db", "#8946db", "primary fills"),
    ("afterglow", "afterglow-hover", "#7f3ccd", "#7f3ccd", "fill hover"),
    ("afterglow", "afterglow-pressed", "#7335bc", "#7335bc", "fill pressed"),
    ("afterglow", "afterglow-text", "#cbaeff", "#7638c0", "Afterglow as text"),
    ("afterglow", "afterglow-focus", "#a274ec", "#7638c0", "the focus ring"),
    ("afterglow", "afterglow-soft", "#3e2a5d", "#ede5fe", "chips, selected items"),
    ("starlight", "starlight", "#8cbcff", "#1e63b8", "data, information, live state"),
    ("starlight", "starlight-soft", "#1e3457", "#ddebfe", "info chips, data fills"),
    ("starlight", "starlight-line", "#305486", "#b1cdf4", "info borders"),
    ("state", "aurora", "#65d391", "#00713f", "good"),
    ("state", "aurora-soft", "#153522", "#ddf6e4", "good, as a fill"),
    ("state", "sunset", "#f4b353", "#8d5401", "careful"),
    ("state", "sunset-soft", "#3f2b0d", "#ffeed4", "careful, as a fill"),
    ("state", "ember", "#ff8781", "#bb262c", "wrong"),
    ("state", "ember-soft", "#47201f", "#fee9e7", "wrong, as a fill"),
    ("state", "ember-solid", "#c72c34", "#bb262c", "destructive fills"),
    ("state", "moonlight", "#87bffe", "#1961aa", "a note, worth knowing"),
    ("state", "moonlight-soft", "#15304d", "#e3f0ff", "a note, as a fill"),
    ("chart", "chart-1", "#a463f2", "#a463f2", "purple"),
    ("chart", "chart-2", "#4269d0", "#4269d0", "blue"),
    ("chart", "chart-3", "#efb118", "#bf8c05", "yellow"),
    ("chart", "chart-4", "#ff725c", "#f46853", "red"),
    ("chart", "chart-5", "#6cc5b0", "#49a490", "cyan"),
    ("chart", "chart-6", "#3ca951", "#3ca951", "green"),
    ("chart", "chart-7", "#ff8ab7", "#e16f9d", "pink"),
    ("chart", "chart-8", "#97bbf5", "#7395cd", "light blue"),
    ("chart", "chart-9", "#9c6b4e", "#9c6b4e", "brown"),
    ("chart", "chart-10", "#9498a0", "#91959d", "gray"),
)


#: Every token with one value for both themes: ``(group, key, value, use)``.
SCALARS: tuple[tuple[str, str, str, str], ...] = (
    ("type", "type.sans", "Inter", "every word"),
    ("type", "type.mono", "JetBrains Mono", "code, ids, figures that align"),
    ("type", "type.xs", "11", "micro labels, badges"),
    ("type", "type.sm", "12", "secondary text, dense tables"),
    ("type", "type.base", "13", "default app text"),
    ("type", "type.lg", "14", "controls"),
    ("type", "type.xl", "16", "reading"),
    ("type", "type.2xl", "20", "small titles, site copy"),
    ("type", "type.3xl", "24", "titles"),
    ("type", "type.display", "32", "headings, heroes"),
    ("type", "type.hero", "56", "the site's hero line"),
    ("type", "type.title-weight", "600", "titles"),
    ("type", "type.tracking", "-0.02", "display tracking, em"),
    ("space", "space.unit", "4", "the grid: everything snaps to it"),
    ("space", "space.control", "32", "control height, app"),
    ("radius", "radius.sm", "4", "badges, small chips"),
    ("radius", "radius.md", "6", "controls"),
    ("radius", "radius.lg", "8", "cards, panels"),
    ("radius", "radius.xl", "12", "large surfaces, frames"),
    ("motion", "motion.fast", "120", "hover, focus, small toggles"),
    ("motion", "motion.base", "180", "menus, popovers, tooltips"),
    ("motion", "motion.slow", "280", "dialogs, sheets"),
    ("motion", "motion.ease-out", "0.2, 0, 0, 1", "enter"),
    ("motion", "motion.ease-in", "0.4, 0, 1, 1", "leave"),
    ("motion", "motion.ease-in-out", "0.4, 0, 0.2, 1", "move"),
    ("mark", "mark.from", "#9a5cec", "tile ground, top left"),
    ("mark", "mark.mid", "#6a49d6", "tile ground, middle"),
    ("mark", "mark.to", "#1e63b8", "tile ground, bottom right"),
    ("mark", "mark.glyph-from", "#ffffff", "glyph, bottom left"),
    ("mark", "mark.glyph-to", "#dfe4f5", "glyph, top right"),
    ("mark", "mark.text-1", "#c7a6ff", "text-only mark, stop 1"),
    ("mark", "mark.text-2", "#9257e3", "text-only mark, stop 2"),
    ("mark", "mark.text-3", "#4f7fe0", "text-only mark, stop 3"),
    ("mark", "mark.text-4", "#1b4f98", "text-only mark, stop 4"),
    ("mark", "mark.size", "560", "glyph height on the 1024 tile"),
    ("mark", "mark.radius", "230", "tile corner radius on 1024"),
    ("mark", "mark.shadow", "on", "ambient shadow under the glyph"),
)


#: The tokens that move others: their defaults.
LEVERS = {
    "palette.ground-hue": "264",
    "palette.ground-tint": "1",
    "palette.afterglow-hue": "300",
    "palette.starlight-hue": "256",
}

#: What each hue turns: groups of colors, and colors of the mark.
_TURNS = {
    "palette.ground-hue": (("ground", "line", "ink"), ()),
    "palette.afterglow-hue": (
        ("afterglow",),
        ("mark.from", "mark.mid", "mark.text-1", "mark.text-2"),
    ),
    "palette.starlight-hue": (("starlight",), ("mark.to", "mark.text-3", "mark.text-4")),
}

DEFAULTS: dict[str, str] = {
    **{f"dusk:{token}": dusk for _, token, dusk, _, _ in COLORS},
    **{f"dawn:{token}": dawn for _, token, _, dawn, _ in COLORS},
    **{key: value for _, key, value, _ in SCALARS},
    **LEVERS,
}

#: What a slider needs: ``key -> (label, min, max, step)``.
RANGES: dict[str, tuple[str, float, float, float]] = {
    "palette.ground-hue": ("Ground hue", 200, 330, 1),
    "palette.ground-tint": ("Ground tint", 0, 3, 0.1),
    "palette.afterglow-hue": ("Afterglow hue", 250, 345, 1),
    "palette.starlight-hue": ("Starlight hue", 200, 290, 1),
    "type.base": ("Base text", 11, 16, 1),
    "type.lg": ("Control text", 12, 17, 1),
    "type.display": ("Display text", 24, 48, 2),
    "type.hero": ("Hero text", 40, 80, 2),
    "type.title-weight": ("Title weight", 400, 700, 100),
    "space.unit": ("Grid unit", 2, 8, 1),
    "space.control": ("Control height", 24, 44, 2),
    "radius.sm": ("Small radius", 0, 12, 1),
    "radius.md": ("Control radius", 0, 16, 1),
    "radius.lg": ("Card radius", 0, 20, 1),
    "radius.xl": ("Frame radius", 0, 28, 1),
    "motion.fast": ("Fast, ms", 60, 400, 10),
    "motion.base": ("Base, ms", 80, 500, 10),
    "motion.slow": ("Slow, ms", 120, 700, 10),
    "mark.size": ("Glyph on the 1024 tile", 360, 760, 10),
    "mark.radius": ("Tile corner", 0, 512, 2),
}


def num(tokens: dict[str, str], key: str) -> float:
    """A token as a number."""
    return float(tokens[key])


def _numbers(value: str) -> list[float]:
    """The numbers in ``value``, with commas between them. ``[]`` when it is something else."""
    try:
        numbers = [float(one) for one in value.split(",")]
    except ValueError:
        return []
    return numbers if all(map(math.isfinite, numbers)) else []


def accepts(key: str, value: str) -> bool:
    """Whether ``value`` is of the sort that the token ``key`` holds, and in its range."""
    default = DEFAULTS[key]
    if color.is_hex(default):
        return color.is_hex(value)
    if default in ("on", "off"):
        return value in ("on", "off")
    if key in RANGES:
        _, low, high, _ = RANGES[key]
        numbers = _numbers(value)
        return len(numbers) == 1 and low <= numbers[0] <= high
    if wanted := _numbers(default):
        return len(_numbers(value)) == len(wanted)
    return value != ""


def difference(tokens: dict[str, str], since: dict[str, str]) -> list[str]:
    """The keys whose values are others than in ``since``. Not the levers, as what they moved is there."""
    return [key for key in DEFAULTS if key not in LEVERS and tokens[key] != since[key]]


def changed(tokens: dict[str, str]) -> list[str]:
    """The keys that are not at their defaults."""
    return difference(tokens, DEFAULTS)


def counted(keys: list[str]) -> str:
    """How many they are: ``no tokens``, ``1 token``, ``5 tokens``."""
    return f"{len(keys) or 'no'} token{'' if len(keys) == 1 else 's'}"


def theme(tokens: dict[str, str], name: str) -> dict[str, str]:
    """The colors of one theme by token, with the washes that are derived from them."""
    out = {token: tokens[f"{name}:{token}"] for _, token, *_ in COLORS}
    dusk, card = name == "dusk", out["ground-card"]
    return out | {
        "hover": color.mix(out["ink-1"], card, 0.07 if dusk else 0.05),
        "press": color.mix(out["ink-1"], card, 0.11 if dusk else 0.09),
        "afterglow-line": color.mix(out["afterglow"], card, 0.44),
        "selection": color.mix(out["starlight"], card, 0.24 if dusk else 0.18),
        "on-afterglow": "#ffffff",
    }


def _turned(key: str, hue: float, tint: float = 1) -> dict[str, str]:
    """All that the hue ``key`` governs, turned from the defaults to ``hue``, with ``tint`` times the chroma."""
    groups, of_mark = _TURNS[key]
    keys = [f"{t}:{token}" for t in THEMES for group, token, *_ in COLORS if group in groups]
    turn = hue - float(LEVERS[key])
    out = {}
    for one in (*keys, *of_mark):
        lightness, chroma, was = color.oklch(DEFAULTS[one])
        # A gray has no hue to turn.
        gray = chroma <= 0.002
        out[one] = DEFAULTS[one] if gray else color.hexof(lightness, chroma * tint, was + turn)
    return out


def changes_of(tokens: dict[str, str], key: str, value: str) -> dict[str, str]:
    """All that setting ``key`` to ``value`` changes: that token, and for a lever what it governs."""
    if key not in LEVERS or not accepts(key, value):
        return {key: value}
    after = {**tokens, key: value}
    if key.startswith("palette.ground"):
        hue, tint = num(after, "palette.ground-hue"), num(after, "palette.ground-tint")
        return {key: value, **_turned("palette.ground-hue", hue, tint)}
    return {key: value, **_turned(key, float(value))}
