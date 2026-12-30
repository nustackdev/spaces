"""``every``: something is done again and again, once for all windows that show it."""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.time as time
from nucell_std.state import state


__all__ = ["every"]


class Ticks(nu.Shape):
    """What the Cell keeps of it."""

    #: When it was done last.
    ticked_at = kv.FloatRef.slot()


def every(seconds: float, body: nu.Nu) -> nu.Nu:
    """Do ``body`` every so many seconds, for as long as a window shows the Cell this is in.

    Each window runs the program, so each one asks whether it is time. The first to ask does it, and
    the others find that it is done.
    """
    at = state(Ticks).ticked_at

    def tick(now: nu.Ref, mine: nu.Ref) -> nu.Nu:
        due = nu.Float(now) - at.fallback(0.0) >= seconds * 0.9
        return kv.atomic(mine.set(due) >> nu.IfDo(mine, at.set(now))) >> nu.IfDo(mine, body)

    return nu.ForeverDo(nu.DelayedDo(seconds, nu.let(tick, now=time.time(), mine=False)))
