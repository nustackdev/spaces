"""What is read of a store. Each read costs what it yields, however much the store holds.

They run inside :func:`~.opening.with_store`. Each is one snapshot, and sees
what the writer has committed by then.
"""

from __future__ import annotations

import nu
import nustd.itertools
import nustd.kv as kv
import nustd.time

from .. import messages, metrics
from ..messages import Messages
from ..metrics import Metrics


__all__ = [
    "NEWEST",
    "OLDEST",
    "POINTS",
    "entries",
    "entry",
    "glance",
    "newest_key",
    "points",
    "series",
    "streams",
]


#: From which end of a stream it is read.
NEWEST, OLDEST = "newest", "oldest"

#: Points in a chart at most, whatever the window holds.
POINTS = 500

#: Names of streams, and of series, that a picker offers at most.
_NAMES = 1_000
#: Those that the overview shows at most, as it reads something of each.
_GLANCED = 50
#: Where the overview looks for the latest point of a series: some out of the last seconds, and some
#: out of the last minutes for one that is slower. It is close to the latest of a very fast one.
_RECENT_POINTS, _RECENT_SECONDS = 32, (10, 300)


def _names(held: kv.DictRef, limit: int) -> nu.Nu:
    """The first keys of ``held``, in order. None for one that was never written."""
    keys = nu.Collect(nustd.itertools.islice(held.iter(), limit))
    return nu.If(held.exists(), keys, nu.List.of())


def _since(seconds: nu.IntArg) -> nu.Int:
    return nu.Int(nustd.time.time_ns() // 1000) - nu.Int(seconds) * 1_000_000


def streams() -> nu.List:
    """The names of the streams."""
    return nu.List(kv.atomic(_names(Messages.streams, _NAMES)))


def series() -> nu.List:
    """The names of the series."""
    return nu.List(kv.atomic(_names(Metrics.series, _NAMES)))


def newest_key(stream: nu.StrArg) -> nu.Str:
    """The key of the newest entry, ``""`` for none. The same key says that nothing was added."""
    held = Messages.streams[stream].entries
    last = nu.Iterator(nustd.itertools.islice(held.reversed_keys(), 1)).first("")
    return nu.Str(kv.atomic(nu.If(held.exists(), last, "")))


def _entry(key: nu.Nu, held: nu.Nu) -> nu.Dict:
    fields = {name: held[name] for name in ("ts_us", "level", "msg", "fields")}
    return nu.Dict.of(key=key, **fields)


def entries(stream: nu.StrArg, end: nu.StrArg, count: nu.IntArg) -> nu.List:
    """``count`` entries from one end of a stream, that end first: ``{key, ts_us, level, msg, fields}`` each."""
    held = Messages.streams[stream].entries

    def first(items: nu.Nu) -> nu.List:
        taken = nu.Iterator(nustd.itertools.islice(items, count))
        return taken.map(lambda item: _entry(item[0], item[1])).to_list()

    read = nu.If(nu.Str(end) == OLDEST, first(held.items()), first(held.reversed_items()))
    return nu.List(kv.atomic(nu.If(held.exists(), read, nu.List.of())))


def entry(stream: nu.StrArg, key: nu.StrArg) -> nu.Nu:
    """One entry by its key, ``None`` when there is no such one."""
    held = Messages.streams[stream].entries
    there = nu.And(held.exists(), held.contains(key))
    return kv.atomic(nu.If(there, _entry(nu.Str(key), held[key]), None))


def points(name: nu.StrArg, window: nu.IntArg) -> nu.List:
    """A sample of a series over the last ``window`` seconds, 0 for all of it. In no order."""
    begin = nu.If(nu.Int(window) > 0, _since(window), 0)
    return nu.List(kv.atomic(metrics.sample(name, POINTS, begin)))


def glance() -> nu.List:
    """Something of everything: ``[[stream, [entry]], ...]`` and ``[[series, [point, ...]], ...]``."""

    def last(name: nu.Nu) -> nu.List:
        return nu.List.of(name, messages.tail(nu.Str(name), 1))

    def recent(name: nu.Nu) -> nu.List:
        near, far = (
            metrics.sample(nu.Str(name), _RECENT_POINTS, _since(seconds))
            for seconds in _RECENT_SECONDS
        )
        return nu.List.of(name, near + far)

    return nu.List(
        kv.atomic(
            nu.List.of(
                nu.List(_names(Messages.streams, _GLANCED)).iter().map(last).to_list(),
                nu.List(_names(Metrics.series, _GLANCED)).iter().map(recent).to_list(),
            )
        )
    )
