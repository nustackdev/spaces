"""The Block ``sync.state``: what the sync says of itself, word for word."""

from __future__ import annotations

import nu
import nustd.ui as ui
from nucell.spec import Spec
from nucell_std.state import state

from ..state import Market
from .follow import follow


__all__ = ["SYNC_STATE"]


class Said(ui.Card):
    json = ui.JsonViewRef.slot(expand_depth=2, max_height=420)


class View(nu.Shape):
    card = Said.slot(title="What the sync says", subtitle="as it writes it")


def sync_state(sync: nu.StrArg) -> nu.Nu:
    """The ``stats`` of the sync with this id."""
    stats = state(Market, sync).stats
    return ui.boot(View.card) >> follow(
        stats.on_change(), stats.fallback({}), View.card.json.set_value
    )


SYNC_STATE = Spec("sync.state", "0.1.0", sync_state)
