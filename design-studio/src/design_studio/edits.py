"""Changing the tokens: every change is a line in the history, and can be undone."""

from __future__ import annotations

from typing import TYPE_CHECKING

import nu
import nustd.kv as kv
import nustd.time

from .design.tokens import DEFAULTS, accepts


if TYPE_CHECKING:
    from .studio import Studio


__all__ = ["describe", "edit", "reset", "undo"]


#: Edits of the same thing by the same person that are this many seconds apart are one line.
TOGETHER = 6.0
#: How many lines are kept.
KEPT = 80


@nu.host
def _Accepted(tokens: dict[str, str], changes: dict[str, str]) -> dict[str, list[str]]:  # noqa: N802
    """What of ``changes`` is one: ``{key: [old, new]}``."""
    return {
        key: [tokens[key], new]
        for key, new in changes.items()
        if new != tokens[key] and accepts(key, new)
    }


@nu.host
def _Noted(history: list[dict], line: dict) -> list[dict]:  # noqa: N802
    """The history with ``line``, as part of the last one when that is of the same edit."""
    last = history[-1] if history else None
    if last and all(last[one] == line[one] for one in ("who", "what")):
        if line["at"] - last["at"] < TOGETHER:
            first = {key: old for key, (old, _) in last["changes"].items()}
            changes = {
                key: [first.get(key, old), new] for key, (old, new) in line["changes"].items()
            }
            line = {**line, "changes": {**last["changes"], **changes}}
            history = history[:-1]
    return [*history, line][-KEPT:]


@nu.host
def _Side(changes: dict[str, list[str]], side: int) -> dict[str, str]:  # noqa: N802
    """The old values of ``changes`` with 0, the new ones with 1."""
    return {key: both[side] for key, both in changes.items()}


def edit(studio: Studio, changes: nu.DictArg[str, str], who: nu.StrArg, what: nu.StrArg) -> nu.Nu:
    """Set some tokens, in one commit. A value that a token can't have is left out."""

    def write(accepted: nu.Ref) -> nu.Nu:
        line = nu.Dict.of(at=nustd.time.time(), who=who, what=what, changes=accepted)
        noted = studio.history.set(_Noted(studio.history, line))
        written = studio.tokens.set(nu.Dict(studio.tokens).merge(_Side(accepted, 1)))
        return nu.IfDo(nu.Dict(accepted).len() > 0, noted >> written)

    return kv.atomic(nu.let(write, accepted=_Accepted(studio.tokens, changes)))


def undo(studio: Studio) -> nu.Nu:
    """Take back the last line of the history."""

    def back(last: nu.Ref) -> nu.Nu:
        before = nu.Dict(studio.tokens).merge(_Side(last["changes"], 0))
        return studio.tokens.set(before) >> studio.history.set(nu.List(studio.history)[:-1])

    some = nu.List(studio.history).len() > 0
    return kv.atomic(nu.IfDo(some, nu.let(back, last=nu.List(studio.history)[-1])))


def reset(studio: Studio) -> nu.Nu:
    """Every token back to its default, as one edit."""
    return edit(studio, DEFAULTS, "You", "Back to the defaults")


def describe(changes: dict[str, list[str]]) -> str:
    """A change on one line: ``afterglow (dusk) #8946db to #9a4fe0, and 5 more``."""
    key, (old, new) = next(iter(changes.items()))
    theme, _, token = key.rpartition(":")
    name = f"{token} ({theme})" if theme else token
    more = f", and {len(changes) - 1} more" if len(changes) > 1 else ""
    return f"{name} {old} to {new}{more}"
