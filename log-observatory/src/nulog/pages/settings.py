"""What the Pages of one log share: the settings, and which Page is which.

They are the State of the Log Page. Each Block gets the id of that Page as an
arg, and reads them there: ``state(Log, log).path``.
"""

from __future__ import annotations

import math

import nu
import nustd.kv as kv
from nucell_std.state import state


__all__ = [
    "COUNT",
    "EVERY",
    "WINDOWS",
    "Checked",
    "Log",
    "checked",
    "settings",
]


#: Seconds between two reads: the least, the most, and what it is until somebody sets it.
EVERY = (0.2, 60.0, 1.0)
#: Entries in one read of a stream, the same three. More than that and a browser falls behind a fast one.
COUNT = (1, 2_000, 200)

#: The windows of a chart, in seconds. They are text, as the options of a select are.
WINDOWS = (
    {"value": "60", "label": "1 min"},
    {"value": "300", "label": "5 min"},
    {"value": "900", "label": "15 min"},
    {"value": "3600", "label": "1 h"},
    {"value": "21600", "label": "6 h"},
    {"value": "86400", "label": "24 h"},
    {"value": "0", "label": "All"},
)
_WINDOW = "300"


class Log(nu.Shape):
    """What the Log Page keeps for itself and the Pages in it."""

    #: The directory of the store. Nothing until one is picked.
    path = kv.StrRef.slot()
    every = kv.FloatRef.slot()
    count = kv.IntRef.slot()
    window = kv.StrRef.slot()
    #: The ids of the Pages in it: ``messages``, ``metrics`` and ``config``.
    pages = kv.PrimitiveDictRef.slot()


def _held(value: object, bounds: tuple[float, float, float]) -> float:
    """``value`` within ``bounds``, and the usual one when it is no number."""
    low, high, usual = bounds
    if not isinstance(value, (int, float)) or not math.isfinite(value):
        return usual
    return min(max(value, low), high)


def checked(path: str | None, every: object, count: object, window: str | None) -> dict:
    """The settings as they count: what is missing or out of bounds is made good."""
    return {
        "path": (path or "").strip(),
        "every": float(_held(every, EVERY)),
        "count": int(_held(count, COUNT)),
        "window": window or _WINDOW,
    }


#: :func:`checked`, as a term.
Checked = nu.host(checked, name="Checked")


def settings(log: nu.StrArg) -> nu.Dict:
    """What the settings of ``log`` are now: ``{path, every, count, window}``."""
    kept = state(Log, log)
    each = (kept.path, kept.every, kept.count, kept.window)
    return nu.Dict(kv.atomic(Checked(*(one.fallback(None) for one in each))))
