"""The Block ``status``: how the sync is doing, and the button that starts and stops it."""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.ui as ui
from nucell.spec import Spec
from nucell_std.state import state
from nucell_std.sys import ctl

from ..state import Market
from ..text import ago
from .follow import follow


__all__ = ["STATUS"]


TONES = {
    "live": "ok",
    "behind": "warn",
    "waiting": "warn",
    "starting": "info",
    "stopped": "neutral",
}

PUBLIC = (
    "The public RPC endpoint is rate limited, so this view falls behind. In the settings, "
    "set an endpoint of your own to keep up, or start over from the tip."
)
LIMITED = (
    "Your RPC endpoint limits the sync, so this view is behind the chain. "
    "Lower the pace in the settings, or use an endpoint with a higher limit."
)
SLOW = "The sync reads every block in order and is behind the chain. Raise the pace in the settings to catch up."


class Bar(ui.Row):
    dot = ui.StatusDotRef.slot()
    status = ui.StatusPillRef.slot()
    line = ui.TextRef.slot()
    toggle = ui.ButtonRef.slot(size="sm")


class BarAndNotice(ui.Column):
    bar = Bar.slot(gap=3, align="center", grow={"line": 1}, basis={"line": 240}, wrap=True)
    notice = ui.TextRef.slot(tone="muted", size="sm")


class View(nu.Shape):
    sync = BarAndNotice.slot(gap=2)


@nu.host
def Status(stats: dict, runs: bool) -> dict:  # noqa: N802
    """What the bar says, from what the sync wrote last and whether it is to run."""
    status = stats.get("status", "starting") if runs else "stopped"
    parts, notice = [], ""
    if stats.get("tip"):
        parts.append(f"slot {stats['slot']:,}")
    if status in ("live", "behind"):
        behind = f"{stats['lag']:,} slots behind the tip"
        if stats["lag"] and status == "behind":
            behind += f", {ago(stats['seconds_behind'])} ago"
        parts += [behind, f"{stats['rates'].get('blocks', 0):.1f} blocks a second"]
    if status == "waiting":
        parts.append(f"trying again within {stats['wait']:.0f}s")
    if stats:
        parts.append(stats["rpc"] + (" (public)" if stats["public"] else ""))
    if status == "behind":
        notice = PUBLIC if stats["public"] else LIMITED if stats["limited"] else SLOW
    return {
        "status": status,
        "tone": TONES[status],
        "pulse": status in ("live", "behind"),
        "line": "  ·  ".join(parts),
        "notice": notice,
        "runs": runs,
    }


def status(sync: nu.StrArg) -> nu.Nu:
    """The bar of the sync with this id."""
    market, bar = state(Market, sync), View.sync.bar
    runs = nu.List(["running", "waiting"]).contains(ctl.status(sync).fallback("stopped"))

    def draw(now: nu.Ref) -> nu.Nu:
        stops = nu.If(now["runs"], "Stop", "Start")
        look = {
            "variant": nu.If(now["runs"], "secondary", "primary"),
            "icon": nu.If(now["runs"], "square", "play"),
        }
        return (
            bar.dot.set(now["tone"], pulse=now["pulse"])
            >> bar.status.set(now["status"], tone=now["tone"])
            >> bar.line.set(now["line"])
            >> bar.toggle.set(stops, **look)
            >> View.sync.notice.set(now["notice"])
        )

    change = nu.OnAny(market.stats.on_change(), ctl.ticket(sync).on_change())
    toggled = nu.IfDo(kv.atomic(runs), ctl.stop(sync), ctl.start(sync))
    return ui.boot(View.sync) >> nu.ParallelAsync(
        follow(change, Status(market.stats.fallback({}), runs), draw, rest=0.5),
        nu.ReactEvery(bar.toggle.on_click(), lambda _: toggled),
    )


STATUS = Spec("status", "0.1.0", status)
