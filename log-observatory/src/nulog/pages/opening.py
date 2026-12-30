"""From the path in the settings to an open store, read only.

The store is opened as a RocksDB secondary, so the program that writes it goes
on writing. A secondary catches up with the writer as a read begins, and nobody
tells it of a change: whoever wants to follow a store looks again and again.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import nu
import nustd.kv as kv
from nucell_std.state import state

from ..presets import store_ro
from .settings import Log, settings


if TYPE_CHECKING:
    from collections.abc import Callable


__all__ = ["Look", "look", "with_store"]


#: Seconds until a path with no store at it is looked at again.
_AGAIN = 2.0


def look(path: str) -> dict[str, str]:
    """What is at ``path``: ``{state, path, title, note}``, with the path made absolute.

    ``state`` is ``ok``, or ``unset`` for no path, ``missing`` for nothing
    there, and ``other`` for something that is no store. Looked at first, as
    RocksDB makes a store where there is none.
    """
    if not path:
        note = "Set the path of a nulog store on the Config page."
        return {"state": "unset", "path": "", "title": "No store picked", "note": note}
    where = Path(path).expanduser().resolve()
    if not where.exists():
        state, title = "missing", "Nothing at this path"
        note = f"{where} does not exist. Check the path on the Config page."
    elif not (where / "CURRENT").is_file():
        state, title = "other", "Not a nulog store"
        note = f"{where} is not a store. The path is the directory that nulog.store(path) writes."
    else:
        state, title, note = "ok", "Open, read only", str(where)
    return {"state": state, "path": str(where), "title": title, "note": note}


#: :func:`look`, as a term.
Look = nu.host(look, name="Look")


def with_store(
    log: nu.StrArg,
    body: Callable[[nu.Dict, nu.Float], nu.Nu],
    without: Callable[[nu.Dict], nu.Nu],
) -> nu.Nu:
    """Run ``body`` with the store of ``log`` open, and begin again when its settings say another.

    While there is none to open, ``without`` runs, and the path is looked at
    again and again: a store that is made later shows up. It never ends by itself.

    Args:
        log: The id of the Log Page.
        body: What reads the store, for as long as it can. It gets what :func:`look` says of
            it, and the seconds between two reads.
        without: From what :func:`look` says to what is shown instead. Also when a read
            fails, with the error as its ``note``.
    """
    kept = state(Log, log)

    def failed(error: nu.Ref, at: nu.Dict) -> nu.Nu:
        why = nu.Dict.of(state="failed", title="Could not read the store", note=nu.str(error))
        return without(at.merge(why))

    def once(at: nu.Dict, every: nu.Float) -> nu.Nu:
        opened = nu.With(store_ro(nu.Str(at["path"])), body=body(at, every))
        read = nu.TryCatch(opened, catch=lambda error: failed(error, at))
        return nu.IfDo(at["state"] == "ok", read, without(at))

    def follow(now: nu.Ref) -> nu.Nu:
        path, every = nu.Tuple(now)[0], nu.Float(nu.Tuple(now)[1])
        looked = nu.let(lambda at: once(nu.Dict(at), every), at=Look(path))
        return nu.ForeverDo(looked >> nu.Delay(_AGAIN))

    # The others are read where they are needed, and are no reason to open the store again.
    now = nu.let(
        lambda held: nu.Tuple.of(nu.Dict(held)["path"], nu.Dict(held)["every"]),
        held=settings(log),
    )
    change = kv.atomic(nu.OnAny(kept.path.on_change(), kept.every.on_change()))
    return nu.ReconcileLatest(now, change, follow)
