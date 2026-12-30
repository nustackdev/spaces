"""How the store does, in one line at the top of every Page."""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.ui as ui
from nucell.cell import Cell
from nucell.run import Here
from nucell.spec import Spec
from nucell_std.state import state

from .. import reads, shown
from ..opening import with_store
from ..settings import Log


__all__ = ["STATUS"]


class Line(ui.Row):
    """What it draws, side by side."""

    dot = ui.StatusDotRef.slot(tone="neutral")
    pill = ui.StatusPillRef.slot()
    line = ui.TextRef.slot(tone="muted", size="sm")
    config = ui.LinkRef.slot(icon="settings")


class View(nu.Shape):
    """Its place on the Page."""

    status = Line.slot(gap=3, align="center", grow={2: 1})


def _show(at: nu.Dict, streams: nu.IntArg, series: nu.IntArg, every: nu.FloatArg) -> nu.Nu:
    line = View.status

    def draw(said: nu.Ref) -> nu.Nu:
        said = nu.Dict(said)
        dot = line.dot.set(said["tone"], pulse=said["live"])
        return dot >> line.pill.set(said["pill"], tone=said["tone"]) >> line.line.set(said["line"])

    return nu.let(draw, said=shown.Status(at, streams, series, every))


def status(log: str) -> nu.Nu:
    """Whether the store is read, what is in it, and a link to the Config Page, except on that one."""

    def follow(at: nu.Dict, every: nu.Float) -> nu.Nu:
        now = _show(at, reads.streams().len(), reads.series().len(), every)
        return nu.ForeverDo(now >> nu.Delay(every))

    config = kv.atomic(state(Log, log).pages.get_item("config", ""))
    here = Cell.from_id(Here.cell).parent()
    to_config = View.status.config.set_href(nu.Str("/id/") + config)
    link = nu.IfDo(here.id == config, View.status.config.erase(), to_config)
    named = View.status.config.set_label("Config")
    return (
        ui.boot(View.status)
        >> named
        >> link
        >> with_store(log, follow, lambda at: _show(at, 0, 0, 0.0))
    )


STATUS = Spec("status", "0.1.0", status)
