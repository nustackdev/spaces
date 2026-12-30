"""One stream, from either end, filtered, live."""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.time
import nustd.ui as ui
from nucell.spec import Spec
from nucell_std.state import state
from nuspace.std.blocks.editor import both_ways

from ...messages import LEVELS
from .. import reads, shown
from ..opening import with_store
from ..settings import COUNT, Log, settings


__all__ = ["MESSAGES", "Filters"]


class Filters(nu.Shape):
    """What it keeps: what of the store is shown."""

    #: Nothing for the first one there is.
    stream = kv.StrRef.slot()
    #: :data:`~..reads.NEWEST` or :data:`~..reads.OLDEST`.
    end = kv.StrRef.slot()
    #: ``all`` or one of the levels.
    level = kv.StrRef.slot()
    text = kv.StrRef.slot()


class Drawn(nu.Shape):
    """What this window shows by now, to draw again only what changed."""

    names = nu.ObjectRef.slot()
    rows = nu.ObjectRef.slot()


# --- the view ---------------------------------------------------------------

_ALL = "all"

_ENDS = [
    {"value": reads.NEWEST, "label": "Newest"},
    {"value": reads.OLDEST, "label": "Oldest"},
]

_COLUMNS = [
    {
        "key": "time",
        "label": "Time",
        "width": 150,
        "wrap": "nowrap",
        "sortable": False,
        "cell": ui.TextRef.slot(mono=True, size="sm"),
    },
    {
        "key": "level",
        "label": "Level",
        "width": 96,
        "sortable": False,
        "cell": ui.BadgeRef.slot(size="sm"),
    },
    {"key": "message", "label": "Message", "wrap": "truncate", "sortable": False},
    {
        "key": "fields",
        "label": "Fields",
        "wrap": "truncate",
        "hide_below": 720,
        "sortable": False,
        "cell": ui.TextRef.slot(mono=True, size="sm", tone="muted"),
    },
]


class Entries(ui.Card):
    """The rows."""

    table = ui.DataTableRef.slot(
        columns=_COLUMNS, row_key="key", clickable_rows=True, density="compact", label="Messages"
    )


class Results(ui.Column):
    """What was read."""

    tiles = ui.GridRef.slot(max_columns=4, min_cell_width=130, gap=3)
    entries = Entries.slot(title="Entries", max_height=640, scroll="y")


class Whole(ui.Drawer):
    """One entry, whole."""

    json = ui.JsonViewRef.slot(expand_depth=3, copyable=True)


class Body(ui.Column):
    """What it draws: the filters, and below them the rows or why there are none."""

    filters = ui.RowRef.slot(
        gap=3, align="end", stack_below=720, grow={0: 3, 1: 2, 2: 2, 3: 2, 4: 3}
    )
    empty = ui.EmptyStateRef.slot()
    results = Results.slot(gap=4)


class View(nu.Shape):
    """Its place on the Page."""

    body = Body.slot(gap=4)
    entry = Whole.slot(title="Entry", side="right", width=560)


_body = View.body


def _filter(at: int, label: str, control: nu.shape.Slot) -> ui.Ref:
    return _body.filters[at].to(ui.FieldRef.slot(label=label)).control.to(control)


_stream = _filter(0, "Stream", ui.SelectRef.slot(placeholder="No streams yet", searchable=True))
_end = _filter(1, "Read from", ui.RadioGroupRef.slot(options=_ENDS, orientation="horizontal"))
_count = _filter(2, "How many", ui.NumberInputRef.slot(min=COUNT[0], max=COUNT[1], step=50))
_level = _filter(3, "Level", ui.SelectRef.slot(options=[_ALL, *LEVELS]))
_text = _filter(4, "Filter", ui.InputRef.slot(placeholder="Text in the message, then Enter"))

_tiles = [
    _body.results.tiles[at].to(ui.CardRef.slot(size="sm"))[0].to(ui.StatRef.slot(label=label))
    for at, label in enumerate(("Shown", "Warnings", "Errors", "Newest"))
]


# --- the program ------------------------------------------------------------


def _draw(rows: nu.Dict) -> nu.Nu:
    entries, tiles = _body.results.entries, nu.List(rows["tiles"])
    each = [tile.set(tiles[i]["value"], delta=tiles[i]["delta"]) for i, tile in enumerate(_tiles)]
    return nu.Sequential(
        *each, entries.set_caption(rows["empty"]), entries.table.set_rows(rows["rows"])
    )


def _look(log: str) -> nu.Nu:
    """One look at the store. The rows are read only when there is something new to them."""
    kept = state(Filters)

    def show_names(names: nu.Ref, stream: nu.Ref) -> nu.Nu:
        now = nu.Tuple.of(names, stream)
        picker = _stream.set_options(shown.Options(names)) >> _stream.set(stream)
        return nu.IfDo(Drawn.names != now, picker >> Drawn.names.set(now))

    def show_rows(ask: nu.Ref) -> nu.Nu:
        stream, _, end, count, level, text = (nu.Tuple(ask)[i] for i in range(6))
        read = nu.If(nu.Str(stream) == "", nu.List.of(), reads.entries(stream, end, count))
        level = nu.If(nu.Str(level) == _ALL, "", level)
        rows = shown.Rows(read, level, text, nustd.time.time())
        draw = nu.let(lambda rows: _draw(nu.Dict(rows)), rows=rows)
        return nu.IfDo(Drawn.rows != ask, draw >> Drawn.rows.set(ask))

    def of(names: nu.Ref, stream: nu.Ref) -> nu.Nu:
        ask = nu.Tuple.of(
            stream,
            reads.newest_key(stream),
            kv.atomic(kept.end.fallback(reads.NEWEST)),
            settings(log)["count"],
            kv.atomic(kept.level.fallback(_ALL)),
            kv.atomic(kept.text.fallback("")),
        )
        return show_names(names, stream) >> nu.let(show_rows, ask=ask)

    def pick(names: nu.Ref) -> nu.Nu:
        stream = shown.Picked(names, kv.atomic(kept.stream.fallback("")))
        return nu.let(lambda stream: of(names, stream), stream=stream)

    return nu.let(pick, names=reads.streams())


def _open_entry(key: nu.StrArg) -> nu.Nu:
    """Show one entry whole, however far it has gone down since."""
    stream = nu.Str(nu.Tuple(Drawn.names)[1])

    def draw(it: nu.Ref) -> nu.Nu:
        it = nu.Dict(it)
        return View.entry.json.set_value(it["value"]) >> View.entry.set(
            open=True, title=it["title"]
        )

    def show(one: nu.Ref) -> nu.Nu:
        whole = nu.let(draw, it=shown.Entry(one, nustd.time.time()))
        return nu.IfDo(nu.Not(nu.Is(one, None)), whole)

    return nu.let(show, one=reads.entry(stream, key))


def messages(log: str) -> nu.Nu:
    """The filters over what is kept, and the rows of the store that they leave."""
    kept, count = state(Filters), state(Log, log).count

    def filters() -> nu.Nu:
        def over(ref: kv.Ref, control: ui.Ref, usual: str) -> nu.Nu:
            return both_ways(ref, control, control.set(kv.atomic(ref.fallback(usual))))

        return nu.ParallelAsync(
            # The one that shows is set as the store is read, which knows the streams there are.
            both_ways(kept.stream, _stream, nu.Noop()),
            over(kept.end, _end, reads.NEWEST),
            both_ways(count, _count, _count.set(settings(log)["count"])),
            over(kept.level, _level, _ALL),
            over(kept.text, _text, ""),
        )

    def follow(at: nu.Dict, every: nu.Float) -> nu.Nu:
        change = kv.atomic(nu.OnAny(kept.on_change(), count.on_change()))
        table = _body.results.entries.table
        going = nu.ParallelAsync(
            nu.Reconcile(change, _look(log), every=every),
            nu.ReactEvery(table.on_row_click(), lambda said: _open_entry(said["key"])),
        )
        return _body.empty.erase() >> nu.let(Drawn, going, names=None, rows=None)

    def without(at: nu.Dict) -> nu.Nu:
        return _body.results.erase() >> _body.empty.set(at["title"], at["note"])

    return ui.boot(_body, View.entry) >> nu.ParallelAsync(
        filters(),
        with_store(log, follow, without),
        # Closed by a person, and shut for good only when it is told so.
        nu.ReactEvery(View.entry.on_change(), View.entry.set_open(False)),
    )


MESSAGES = Spec("messages", "0.1.0", messages)
