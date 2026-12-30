"""From what was read to what is shown: rows, tiles and points. Plain functions over plain values.

At the end each is there once more as a term with a big first letter, for the
programs to call on what they read.
"""

from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path

import nu

from .reads import POINTS


__all__ = [
    "Chart",
    "Entry",
    "Options",
    "Overview",
    "Picked",
    "Rows",
    "Status",
    "chart",
    "clock",
    "entry",
    "options",
    "overview",
    "picked",
    "rows",
    "status",
]


#: The badge of each level. Info is the quiet one.
_BADGES = {
    "debug": "neutral",
    "info": "secondary",
    "warning": "warn",
    "error": "danger",
    "critical": "danger",
}


# --- words ------------------------------------------------------------------


def clock(ts_us: int, now: float) -> str:
    """The time of day, with the day in front when that is not the one of ``now``."""
    at = datetime.fromtimestamp(ts_us / 1_000_000)
    shown = at.strftime("%H:%M:%S.") + f"{at.microsecond // 1000:03d}"
    today = at.date() == datetime.fromtimestamp(now).date()
    return shown if today else at.strftime("%b %d ") + shown


def _badge(level: str) -> dict[str, str]:
    return {"label": level, "variant": _BADGES.get(level, "neutral")}


def _fields(fields: dict) -> str:
    """The fields on one line, ``port=8080 user="Ann Lee"``."""

    def text(value: object) -> str:
        if isinstance(value, str) and value and " " not in value:
            return value
        return json.dumps(value, separators=(",", ":"), default=str)

    return " ".join(f"{name}={text(value)}" for name, value in fields.items())


def _number(value: float) -> str:
    """Four digits that say something."""
    if not math.isfinite(value):
        return str(value)
    if value != 0 and not 1e-3 <= abs(value) < 1e6:
        return f"{value:.3e}"
    return f"{value:,.4g}" if abs(value) < 1e4 else f"{value:,.0f}"


# --- pickers ----------------------------------------------------------------


def options(names: list[str]) -> list[dict[str, str]]:
    """Names as the options of a select."""
    return [{"value": name, "label": name} for name in names]


def picked(names: list[str], kept: str) -> str:
    """The name that was picked if it is there, else the first one, and ``""`` when there are none."""
    return kept if kept in names else next(iter(names), "")


# --- the store --------------------------------------------------------------


def status(seen: dict, streams: int, series: int, every: float) -> dict:
    """The line over every Page: ``{tone, pill, line, live}``."""
    if seen["state"] != "ok":
        tone = "neutral" if seen["state"] == "unset" else "danger"
        return {"tone": tone, "pill": seen["title"], "line": seen["note"], "live": False}
    where, home = Path(seen["path"]), Path.home()
    if where.is_relative_to(home):
        where = "~" / where.relative_to(home)
    streams = f"{streams} stream{'' if streams == 1 else 's'}"
    line = f"{streams}, {series} series, read every {every:g}s from {where}"
    return {"tone": "ok", "pill": "reading", "line": line, "live": True}


def overview(streams: list, series: list) -> dict[str, list]:
    """The rows of the two tables, from what :func:`~.reads.glance` yields.

    Times and values stay numbers: the browser says how long ago it was, and goes on counting.
    """

    def stream(name: str, last: list) -> dict:
        if not last:
            return {"stream": name, "newest": None, "level": "", "message": ""}
        one = last[0]
        at, level = one["ts_us"] // 1000, _badge(one["level"])
        return {"stream": name, "newest": at, "level": level, "message": one["msg"]}

    def point(name: str, recent: list) -> dict:
        if not recent:
            return {"series": name, "latest": None, "at": None}
        last = max(recent, key=lambda one: one["ts_us"])
        value = float(f"{last['value']:.6g}")
        return {"series": name, "latest": value, "at": last["ts_us"] // 1000}

    return {
        "streams": [stream(name, last) for name, last in streams],
        "series": [point(name, recent) for name, recent in series],
    }


# --- messages ---------------------------------------------------------------


def rows(entries: list[dict], level: str, text: str, now: float) -> dict:
    """One read of a stream: ``{rows, tiles, empty}``.

    ``level`` and ``text`` keep rows of this read, ``""`` for all of them.
    ``empty`` says why there are none.
    """
    text = text.strip().lower()
    kept = [
        one
        for one in entries
        if level in ("", one["level"]) and (not text or text in one["msg"].lower())
    ]
    levels = [one["level"] for one in entries]
    failed = levels.count("error") + levels.count("critical")
    newest = max((one["ts_us"] for one in entries), default=None)
    empty = ""
    if not entries:
        empty = "This stream has no entries yet."
    elif not kept:
        empty = f"None of the {len(entries):,} entries read match the filters."
    return {
        "rows": [
            {
                "key": one["key"],
                "time": clock(one["ts_us"], now),
                "level": _badge(one["level"]),
                "message": one["msg"],
                "fields": _fields(one["fields"]),
            }
            for one in kept
        ],
        "tiles": [
            {"value": f"{len(kept):,}", "delta": f"of {len(entries):,} read"},
            {"value": f"{levels.count('warning'):,}", "delta": "in this read"},
            {"value": f"{failed:,}", "delta": "in this read"},
            {"value": clock(newest, now) if newest else "-", "delta": "newest entry"},
        ],
        "empty": empty,
    }


def entry(one: dict, now: float) -> dict:
    """One entry, whole: ``{title, value}``."""
    at = datetime.fromtimestamp(one["ts_us"] / 1_000_000).isoformat(timespec="microseconds")
    value = {
        "time": at,
        "ts_us": one["ts_us"],
        "level": one["level"],
        "message": one["msg"],
        "fields": one["fields"],
    }
    return {"title": f"{one['level']} at {clock(one['ts_us'], now)}", "value": value}


# --- metrics ----------------------------------------------------------------


def chart(points: list[dict], now: float) -> dict:
    """One sample of a series: ``{points, tiles, empty}``. The tiles are of the sample, not of all there is."""
    drawn = sorted((one["ts_us"], one["value"]) for one in points)
    if not drawn:
        none = {"value": "-", "delta": "", "trend": "flat"}
        return {"points": [], "tiles": [none] * 5, "empty": "No points in this window."}
    values = [value for _, value in drawn]
    at, latest = drawn[-1]
    trend = "up" if latest > values[0] else "down" if latest < values[0] else "flat"

    def tile(value: str, delta: str = "", trend: str = "flat") -> dict[str, str]:
        return {"value": value, "delta": delta, "trend": trend}

    return {
        "points": [[ts // 1000, value] for ts, value in drawn],
        "tiles": [
            tile(_number(latest), clock(at, now), trend),
            tile(_number(min(values))),
            tile(_number(max(values))),
            tile(_number(sum(values) / len(values))),
            tile(f"{len(values):,}", f"of up to {POINTS}"),
        ],
        "empty": "",
    }


# --- as terms ---------------------------------------------------------------

Options = nu.host(options, name="Options")
Picked = nu.host(picked, name="Picked")
Status = nu.host(status, name="Status")
Overview = nu.host(overview, name="Overview")
Rows = nu.host(rows, name="Rows")
Entry = nu.host(entry, name="Entry")
Chart = nu.host(chart, name="Chart")
