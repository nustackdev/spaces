"""A verdict as a pill in a table."""

from __future__ import annotations


__all__ = ["pill"]


TONES = {"pass": "ok", "clean": "ok", "accepted": "ok", "declined": "neutral"}


def pill(verdict: str) -> dict[str, str]:
    """What a cell of the kind ``StatusPillRef`` takes, for ``pass``, ``declined`` or ``2 under target``."""
    tone = TONES.get(verdict) or ("warn" if verdict.endswith("under target") else "danger")
    return {"label": verdict, "tone": tone}
