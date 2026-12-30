"""The store at a glance: every stream with its newest entry, every series with its latest point."""

from __future__ import annotations

import nu
import nustd.ui as ui
from nucell.spec import Spec

from .. import reads, shown
from ..opening import with_store


__all__ = ["OVERVIEW"]


_AGO = {"width": 110, "cell": ui.RelativeTimeRef, "sortable": False}

_STREAMS = [
    {"key": "stream", "label": "Stream", "wrap": "nowrap", "sortable": False},
    {"key": "newest", "label": "Newest", **_AGO},
    {
        "key": "level",
        "label": "Level",
        "width": 90,
        "cell": ui.BadgeRef.slot(size="sm"),
        "sortable": False,
    },
    {"key": "message", "label": "Message", "wrap": "truncate", "sortable": False},
]

_SERIES = [
    {"key": "series", "label": "Series", "wrap": "nowrap", "sortable": False},
    {"key": "latest", "label": "Latest", "kind": "number", "align": "end", "sortable": False},
    {"key": "at", "label": "At", **_AGO},
]


class Streams(ui.Card):
    """The streams."""

    table = ui.DataTableRef.slot(
        columns=_STREAMS, row_key="stream", density="compact", label="Streams"
    )


class Series(ui.Card):
    """The series."""

    table = ui.DataTableRef.slot(
        columns=_SERIES, row_key="series", density="compact", label="Series"
    )


class Body(ui.Column):
    """What it draws: one of the two."""

    empty = ui.EmptyStateRef.slot()
    tables = ui.GridRef.slot(cols="3fr 2fr", gap=4, stack_below=900)


class View(nu.Shape):
    """Its place on the Page."""

    body = Body.slot(gap=4)


_body = View.body


_CARD = {"max_height": 480, "scroll": "y"}
_streams = _body.tables[0, 0].to(
    Streams.slot(title="Streams", subtitle="Each with its newest entry", **_CARD)
)
_series = _body.tables[0, 1].to(
    Series.slot(title="Series", subtitle="Each with its latest point", **_CARD)
)


def _without(at: nu.Dict) -> nu.Nu:
    return _body.tables.erase() >> _body.empty.set(at["title"], at["note"])


def _follow(at: nu.Dict, every: nu.Float) -> nu.Nu:
    def draw(now: nu.Ref, drawn: nu.Ref) -> nu.Nu:
        rows = nu.Dict(now)
        both = _streams.table.set_rows(rows["streams"]) >> _series.table.set_rows(rows["series"])
        return nu.IfDo(nu.Object(now) != drawn, both >> drawn.set(now))

    def look(drawn: nu.Ref) -> nu.Nu:
        def shape(read: nu.Ref) -> nu.Dict:
            return shown.Overview(nu.List(read)[0], nu.List(read)[1])

        now = nu.let(shape, read=reads.glance())
        return nu.ForeverDo(nu.let(lambda now: draw(now, drawn), now=now) >> nu.Delay(every))

    return _body.empty.erase() >> nu.let(look, drawn=None)


def overview(log: str) -> nu.Nu:
    """Both tables, drawn again when something in them changed."""
    return ui.boot(_body) >> with_store(log, _follow, _without)


OVERVIEW = Spec("overview", "0.1.0", overview)
