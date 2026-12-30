"""The Block ``settings``: where the sync reads from, how fast and from where, and whether pictures show."""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.ui as ui
from nucell.spec import Spec
from nucell_std.state import state
from nucell_std.sys import ctl

from ..market import PUBLIC_RPC, host_of
from ..state import RATE, Settings
from .follow import follow


__all__ = ["SETTINGS"]


class Fields(ui.Grid):
    rpc = ui.InputRef.slot(label="RPC endpoint", placeholder=f"empty for {host_of(PUBLIC_RPC)}")
    rate = ui.NumberInputRef.slot(label="Blocks a second, at most", min=0.2, max=20, step=0.5)
    start = ui.NumberInputRef.slot(label="Start from slot, 0 for the tip", min=0, step=1)


class Buttons(ui.Row):
    save = ui.ButtonRef.slot(label="Save", icon="save", variant="secondary")
    again = ui.ButtonRef.slot(
        label="Start over from that slot", icon="rotate-ccw", variant="secondary"
    )


class Pictures(ui.Row):
    show = ui.SwitchRef.slot(label="Show pictures")
    note = ui.TextRef.slot(
        value="Those the coins come with, read from IPFS. Anyone can launch a coin, and some are explicit.",
        tone="muted",
        size="sm",
    )


class Form(ui.Card):
    fields = Fields.slot(max_columns=3, min_cell_width=220, gap=3)
    buttons = Buttons.slot(gap=3, wrap=True)
    pictures = Pictures.slot(gap=3, align="center", wrap=True)


class View(nu.Shape):
    form = Form.slot(title="Settings", subtitle="they count from the next block on")


def settings(sync: nu.StrArg) -> nu.Nu:
    """The settings of the sync with this id."""
    kept, form = state(Settings, sync), View.form
    fields, buttons, show = form.fields, form.buttons, form.pictures.show

    names = ("rpc", "rate", "start")

    def fill(now: nu.Ref) -> nu.Nu:
        return nu.Sequential(*(getattr(fields, name).set(now[name]) for name in names))

    def write(rpc: nu.Ref, rate: nu.Ref, start: nu.Ref) -> nu.Nu:
        return kept.rpc.set(rpc) >> kept.rate.set(nu.float(rate)) >> kept.start.set(nu.int(start))

    now = nu.Dict.of(
        rpc=kept.rpc.fallback(""), rate=kept.rate.fallback(RATE), start=kept.start.fallback(0)
    )
    # The browser is asked first, so the commit doesn't wait for it. A field that is empty is as nobody set it.
    said = {
        "rpc": nu.Str(fields.rpc).strip(),
        "rate": nu.Fallback(fields.rate, RATE),
        "start": nu.Fallback(fields.start, 0),
    }
    save = nu.let(lambda rpc, rate, start: kv.atomic(write(rpc, rate, start)), **said)
    again = kv.atomic(kept.restarts.set(kept.restarts.fallback(0) + 1)) >> ctl.start(sync)
    return ui.boot(form) >> nu.ParallelAsync(
        # Apart, so that the switch leaves alone what is typed and not saved.
        follow(nu.OnAny(*(getattr(kept, name).on_change() for name in names)), now, fill, rest=0),
        follow(kept.pictures.on_change(), kept.pictures.fallback(False), show.set, rest=0),
        nu.ReactEvery(buttons.save.on_click(), save),
        nu.ReactEvery(buttons.again.on_click(), save >> again),
        nu.ReactEvery(show.on_change(), lambda said: kv.atomic(kept.pictures.set(said["value"]))),
    )


SETTINGS = Spec("settings", "0.1.0", settings)
