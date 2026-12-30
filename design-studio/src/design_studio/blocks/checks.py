"""The checks: how many pass, and each of them."""

from __future__ import annotations

import nu
import nustd.ui as ui
from design_studio.design import checks
from design_studio.design.tokens import THEMES
from design_studio.studio import in_studio, live
from nucell.spec import Spec

from ._pill import pill


__all__ = ["CHECK_SUMMARY", "PAIRS", "RULES"]


class SummaryBar(ui.Row):
    """The verdict and the counts."""

    verdict = ui.StatusPillRef.slot()
    passing = ui.StatRef.slot(label="Passing")
    under = ui.StatRef.slot(label="Under target")
    failing = ui.StatRef.slot(label="Failing")
    lowest = ui.StatRef.slot(label="Lowest pair")


class PairCard(ui.Card):
    """The contrast of every pair."""

    table = ui.DataTableRef.slot(
        columns=[
            {"key": "verdict", "label": "Verdict", "width": 140, "cell": ui.StatusPillRef},
            {"key": "pair", "label": "Pair"},
            {"key": "what", "label": "What it is", "hide_below": 640},
            {"key": "dusk", "label": "Dusk", "kind": "number", "width": 80, "align": "end"},
            {"key": "dawn", "label": "Dawn", "kind": "number", "width": 80, "align": "end"},
            {"key": "min", "label": "Needs", "kind": "number", "width": 80, "align": "end"},
        ],
        row_key="key",
        density="compact",
        label="Contrast",
    )


class RuleCard(ui.Card):
    """The other rules."""

    table = ui.DataTableRef.slot(
        columns=[
            {"key": "verdict", "label": "Verdict", "width": 140, "cell": ui.StatusPillRef},
            {"key": "rule", "label": "Rule"},
            {"key": "seen", "label": "Now"},
        ],
        row_key="key",
        density="compact",
        label="Rules",
    )


class View(nu.Shape):
    """What the Blocks of the checks draw, one of these each."""

    bar = SummaryBar.slot(gap=4, align="center", wrap=True)
    pairs = PairCard.slot(
        title="Contrast", subtitle="Every pair that must read, in both themes, by WCAG 2"
    )
    rules = RuleCard.slot(title="Rules", subtitle="What else the system promises")


@nu.host
def _Summary(tokens: dict[str, str]) -> dict[str, str]:  # noqa: N802
    said = checks.summary(tokens)
    if said["fail"]:
        tone, verdict = "danger", f"{said['fail']} failing"
    elif said["under"]:
        tone, verdict = "warn", "Passing, some under target"
    else:
        tone, verdict = "ok", "Every check passes"
    both = [(row, theme) for row in checks.run(tokens)["pairs"] for theme in THEMES]
    row, theme = min(both, key=lambda one: one[0][one[1]] / one[0]["min"])
    return {
        "tone": tone,
        "verdict": verdict,
        "pass": str(said["pass"]),
        "under": str(said["under"]),
        "fail": str(said["fail"]),
        "lowest": str(row[theme]),
        "of": f"Lowest: {row['pair']}, {theme}",
    }


@nu.host
def _Rows(tokens: dict[str, str], kind: str) -> list[dict]:  # noqa: N802
    """The rows of ``pairs`` or ``rules``, the worst first."""
    worst = ("fail", "under target", "pass")
    rows = sorted(checks.run(tokens)[kind], key=lambda row: worst.index(row["verdict"]))
    return [{**row, "verdict": pill(row["verdict"])} for row in rows]


def check_summary() -> nu.Nu:
    """The verdict on the system as it is now."""
    bar = View.bar

    def draw(seen: nu.Ref) -> nu.Nu:
        return (
            bar.verdict.set(seen["verdict"], tone=seen["tone"])
            >> bar.passing.set_value(seen["pass"])
            >> bar.under.set_value(seen["under"])
            >> bar.failing.set_value(seen["fail"])
            >> bar.lowest.set(seen["lowest"], label=seen["of"])
        )

    return in_studio(
        lambda studio: ui.boot(bar) >> live(draw, _Summary(studio.tokens), studio.tokens)
    )


def pairs() -> nu.Nu:
    """The contrast of every pair, in both themes."""
    card = View.pairs
    return in_studio(
        lambda studio: (
            ui.boot(card) >> live(card.table.set_rows, _Rows(studio.tokens, "pairs"), studio.tokens)
        )
    )


def rules() -> nu.Nu:
    """The rules, and what each sees."""
    card = View.rules
    return in_studio(
        lambda studio: (
            ui.boot(card) >> live(card.table.set_rows, _Rows(studio.tokens, "rules"), studio.tokens)
        )
    )


CHECK_SUMMARY = Spec("check-summary", "0.1.0", check_summary)
PAIRS = Spec("pairs", "0.1.0", pairs)
RULES = Spec("rules", "0.1.0", rules)
