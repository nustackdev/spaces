"""``follow``: how every Block here stays in step with the sync."""

from __future__ import annotations

from typing import TYPE_CHECKING

import nu
import nustd.kv as kv


if TYPE_CHECKING:
    from collections.abc import Callable


__all__ = ["follow"]


def follow(
    change: nu.Nu,
    read: nu.Nu,
    draw: Callable[[nu.Ref], nu.Nu],
    *,
    rest: nu.FloatArg = 2.0,
) -> nu.Nu:
    """Draw what ``read`` gives, now and when it is another. It never ends by itself.

    The sync writes about once a second. So that a page stays calm, what is the same is not drawn
    again, and after each drawing it rests: what comes meanwhile is drawn once, at the end of it.

    Args:
        change: Tells that ``read`` may give something else.
        read: Plain data. ``None`` when there is nothing to draw.
        draw: From that data to what draws it.
        rest: Seconds between two drawings at least.
    """

    def step(now: nu.Ref, shown: nu.Ref) -> nu.Nu:
        is_new = nu.And(nu.Object(now).is_(None).not_(), nu.Object(now) != shown)
        return nu.IfDo(is_new, draw(now) >> shown.set(now) >> nu.Delay(rest))

    def steps(shown: nu.Ref) -> nu.Nu:
        looked = nu.let(lambda now: step(now, shown), now=kv.atomic(read))
        return nu.Reconcile(kv.atomic(change), looked)

    return nu.let(steps, shown=None)
