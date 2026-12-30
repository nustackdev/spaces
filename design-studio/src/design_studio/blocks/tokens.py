"""The tokens as controls and tables. Each edits them in place, and follows whoever else does."""

from __future__ import annotations

from typing import TYPE_CHECKING

import nu
import nustd.ui as ui
from design_studio.design.tokens import COLORS, RANGES, SCALARS, changed, changes_of, counted
from design_studio.edits import describe, edit, reset, undo
from design_studio.studio import Studio, in_studio, live
from nucell.spec import Spec


if TYPE_CHECKING:
    from collections.abc import Sequence


__all__ = ["COLOR_TABLE", "CONTROLS", "HISTORY", "TOKEN_TABLE", "UNDO"]


# --- controls ---

#: The tokens that are on or off, and what their switch says.
SWITCHES = {"mark.shadow": "Ambient shadow"}


@nu.host
def _Moved(tokens: dict[str, str], key: str, value: float | bool) -> dict[str, str]:  # noqa: N802
    if key in SWITCHES:
        return {key: "on" if value else "off"}
    return changes_of(tokens, key, f"{value:g}")


def controls(tokens: Sequence[str]) -> nu.Nu:
    """A slider for each of these tokens, or a switch for one that is on or off."""
    grid = ui.GridRef("controls").to(
        ui.GridRef.slot(max_columns=len(tokens), min_cell_width=130, gap=5)
    )

    def control(studio: Studio, key: str) -> tuple[nu.Nu, nu.Nu]:
        """What puts it up, and what keeps it live."""
        now = nu.Dict(studio.tokens)[key]
        if key in SWITCHES:
            label = SWITCHES[key]
            one, value = grid[key].to(ui.SwitchRef.slot(label=label)), nu.Str(now) == "on"
        else:
            label, low, high, step = RANGES[key]
            slider = ui.SliderRef.slot(min=low, max=high, step=step, label=label)
            one, value = grid[key].to(slider), nu.float(now)

        def keep(said: nu.Ref) -> nu.Nu:
            return edit(studio, _Moved(studio.tokens, key, said["value"]), "You", label)

        followed = live(one.set, value, studio.tokens)
        return one.init(), nu.ParallelAsync(followed, nu.ReactEvery(one.on_change(), keep))

    def program(studio: Studio) -> nu.Nu:
        shown, kept = zip(*(control(studio, key) for key in tokens), strict=True)
        return ui.boot(grid) >> nu.Sequential(*shown) >> nu.ParallelAsync(*kept)

    return in_studio(program)


# --- undo and reset ---


class UndoBar(ui.Row):
    """The buttons, and how far the tokens are from their defaults."""

    undo = ui.ButtonRef.slot(label="Undo", icon="undo-2", variant="secondary")
    reset = ui.ButtonRef.slot(label="Back to the defaults", icon="rotate-ccw", variant="ghost")
    note = ui.TextRef.slot(tone="muted")


class UndoView(nu.Shape):
    """What the undo Block draws."""

    bar = UndoBar.slot(gap=4, align="center", wrap=True)


@nu.host
def _Note(tokens: dict[str, str], history: list[dict]) -> str:  # noqa: N802
    moved = changed(tokens)
    note = f"{counted(moved)} changed." if moved else "Every token is at its default."
    return f"{note} Last: {history[-1]['who']}, {history[-1]['what']}." if history else note


def undo_bar() -> nu.Nu:
    """Take back the last edit, or all."""
    bar = UndoView.bar
    return in_studio(
        lambda studio: (
            ui.boot(bar)
            >> nu.ParallelAsync(
                live(
                    bar.note.set,
                    _Note(studio.tokens, studio.history),
                    studio.tokens,
                    studio.history,
                ),
                nu.ReactEvery(bar.undo.on_click(), lambda _: undo(studio)),
                nu.ReactEvery(bar.reset.on_click(), lambda _: reset(studio)),
            )
        )
    )


# --- the tables ---


def _fixed(key: str, label: str, **more: object) -> dict[str, object]:
    """A column that nobody edits."""
    return {"key": key, "label": label, "editable": False, **more}


_USE = _fixed("use", "Use", hide_below=640)
_CHANGED = _fixed("changed", "Changed", kind="bool", width=90)


class ColorCard(ui.Card):
    """The colors, all or those of one group."""

    actions = ui.SelectRef.slot(
        options=["all", *dict.fromkeys(group for group, *_ in COLORS)], value="all"
    )
    table = ui.DataTableRef.slot(
        columns=[
            _fixed("token", "Token", width=170),
            _fixed("group", "Group", width=100),
            {"key": "dusk", "label": "Dusk", "width": 110},
            {"key": "dawn", "label": "Dawn", "width": 110},
            _USE,
            _CHANGED,
        ],
        row_key="token",
        editable=True,
        density="compact",
        label="Colors",
    )


class ScaleCard(ui.Card):
    """The tokens that are the same in both themes."""

    table = ui.DataTableRef.slot(
        columns=[
            _fixed("key", "Token", width=190),
            _fixed("group", "Group", width=90),
            {"key": "value", "label": "Value", "width": 150},
            _USE,
            _CHANGED,
        ],
        row_key="key",
        editable=True,
        density="compact",
        label="Scales",
    )


class HistoryCard(ui.Card):
    """The edits."""

    table = ui.DataTableRef.slot(
        columns=[
            {"key": "when", "label": "When", "width": 110, "cell": ui.RelativeTimeRef},
            {"key": "who", "label": "Who", "width": 140},
            {"key": "what", "label": "What"},
            {"key": "change", "label": "Change", "wrap": "truncate"},
        ],
        row_key="nr",
        density="compact",
        label="History",
    )


class Tables(nu.Shape):
    """What the tables draw, one of these each."""

    colors = ColorCard.slot(
        title="Colors", subtitle="Edit a hex value in place, and all that is drawn with it follows."
    )
    scales = ScaleCard.slot(
        title="Scales", subtitle="Type, space, radius, motion and the mark. Edit a value in place."
    )
    history = HistoryCard.slot(title="History", subtitle="The last edits, newest first")


@nu.host
def _Colors(tokens: dict[str, str], group: str) -> list[dict]:  # noqa: N802
    moved = changed(tokens)
    return [
        {
            "token": token,
            "group": of,
            "dusk": tokens[f"dusk:{token}"],
            "dawn": tokens[f"dawn:{token}"],
            "use": use,
            "changed": f"dusk:{token}" in moved or f"dawn:{token}" in moved,
        }
        for of, token, _, _, use in COLORS
        if group in ("all", of)
    ]


@nu.host
def _Scales(tokens: dict[str, str]) -> list[dict]:  # noqa: N802
    moved = changed(tokens)
    return [
        {"key": key, "group": group, "value": tokens[key], "use": use, "changed": key in moved}
        for group, key, _, use in SCALARS
    ]


@nu.host
def _Lines(history: list[dict]) -> list[dict]:  # noqa: N802
    numbered = list(enumerate(history))[-12:]
    return [
        {
            "nr": str(nr),
            "when": line["at"] * 1000,
            "who": line["who"],
            "what": line["what"],
            "change": describe(line["changes"]),
        }
        for nr, line in reversed(numbered)
    ]


def _set(studio: Studio, key: nu.StrArg, said: nu.Ref) -> nu.Nu:
    """Set the token ``key`` to what was typed into a cell."""
    changes = nu.dict(nu.List.of(nu.Tuple.of(key, nu.Str(said["value"]).strip())))
    return edit(studio, changes, "You", nu.Str("Edited ") + key)


def color_table() -> nu.Nu:
    """Every color in both themes."""
    card = Tables.colors

    def program(studio: Studio) -> nu.Nu:
        def show(group: nu.Ref) -> nu.Nu:
            return live(card.table.set_rows, _Colors(studio.tokens, group), studio.tokens)

        def keep(said: nu.Ref) -> nu.Nu:
            return _set(studio, nu.Str(said["column"]) + ":" + said["key"], said)

        # Each window has a group of its own.
        return ui.boot(card) >> nu.ParallelAsync(
            nu.ReconcileLatest(nu.Str(card.actions), card.actions.on_change(), show),
            nu.ReactEvery(card.table.on_edit(), keep),
        )

    return in_studio(program)


def token_table() -> nu.Nu:
    """Every token that is the same in both themes."""
    card = Tables.scales
    return in_studio(
        lambda studio: (
            ui.boot(card)
            >> nu.ParallelAsync(
                live(card.table.set_rows, _Scales(studio.tokens), studio.tokens),
                nu.ReactEvery(card.table.on_edit(), lambda said: _set(studio, said["key"], said)),
            )
        )
    )


def history() -> nu.Nu:
    """Who changed what."""
    card = Tables.history
    return in_studio(
        lambda studio: (
            ui.boot(card) >> live(card.table.set_rows, _Lines(studio.history), studio.history)
        )
    )


CONTROLS = Spec("controls", "0.1.0", controls)
UNDO = Spec("undo", "0.1.0", undo_bar)
COLOR_TABLE = Spec("color-table", "0.1.0", color_table)
TOKEN_TABLE = Spec("token-table", "0.1.0", token_table)
HISTORY = Spec("history", "0.1.0", history)
