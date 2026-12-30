"""The proposals: those that wait, the one that is open, and those that are decided."""

from __future__ import annotations

import nu
import nustd.kv as kv
import nustd.time
import nustd.ui as ui
from design_studio.design.proposals import verdict
from design_studio.drawings.review import proposal
from design_studio.edits import edit
from design_studio.studio import Studio, in_studio, live
from nucell.spec import Spec

from ._pill import pill


__all__ = ["DECIDED", "INBOX", "OPEN_PROPOSAL"]


class TeamBar(ui.Row):
    """Whether new ones come, and how often."""

    live = ui.SwitchRef.slot(label="New proposals come by themselves")
    pace = ui.SliderRef.slot(min=6, max=90, step=2, label="Seconds between two")


class InboxCard(ui.Card):
    """Those that wait. A click opens one."""

    table = ui.DataTableRef.slot(
        columns=[
            {"key": "who", "label": "From", "width": 150},
            {"key": "title", "label": "Proposal"},
            {"key": "checks", "label": "Checks", "width": 150, "cell": ui.StatusPillRef},
            {
                "key": "when",
                "label": "Came",
                "width": 110,
                "cell": ui.RelativeTimeRef,
                "hide_below": 560,
            },
        ],
        row_key="id",
        clickable_rows=True,
        density="compact",
        label="Inbox",
    )
    footer = TeamBar.slot(gap=6, align="center", wrap=True)


class DecisionBar(ui.Row):
    """The two buttons."""

    accept = ui.ButtonRef.slot(label="Accept", icon="check")
    decline = ui.ButtonRef.slot(label="Decline", icon="x", variant="secondary")


class ByLine(ui.Line):
    """Who sent it, and when."""

    who = ui.TextRef.slot(weight="medium")
    role = ui.TextRef.slot(tone="muted")
    at = ui.RelativeTimeRef.slot()


class ProposalCard(ui.Card):
    """The one that is open."""

    actions = DecisionBar.slot(gap=2)
    by = ByLine.slot()
    why = ui.TextRef.slot()
    footer = ui.TextRef.slot(tone="muted", size="sm")


class DecidedCard(ui.Card):
    """Those that are decided."""

    table = ui.DataTableRef.slot(
        columns=[
            {"key": "verdict", "label": "Decision", "width": 120, "cell": ui.StatusPillRef},
            {"key": "who", "label": "From", "width": 150},
            {"key": "title", "label": "Proposal"},
            {
                "key": "when",
                "label": "When",
                "width": 110,
                "cell": ui.RelativeTimeRef,
                "hide_below": 560,
            },
        ],
        row_key="nr",
        density="compact",
        label="Decided",
    )


class View(nu.Shape):
    """What the Blocks of the proposals draw, one of these each."""

    inbox = InboxCard.slot(
        title="Inbox", subtitle="Waiting for a decision. Pick one to open it below."
    )
    proposal = ProposalCard.slot(title="Proposal")
    nothing = ui.EmptyStateRef.slot(
        label="Nothing waiting", description="What the team proposes is opened here as it comes in."
    )
    decided = DecidedCard.slot(title="Decided", subtitle="The last ones, newest first")


@nu.host
def _Waiting(proposals: list[dict], tokens: dict[str, str]) -> list[dict]:  # noqa: N802
    return [
        {
            "id": one["id"],
            "who": one["who"],
            "title": one["title"],
            "checks": pill(verdict(tokens, one["changes"])),
            "when": one["at"] * 1000,
        }
        for one in proposals
    ]


@nu.host
def _Open(proposals: list[dict], picked: str) -> dict | None:  # noqa: N802
    """The one that was picked, else the oldest. ``None`` when none waits."""
    first = proposals[0] if proposals else None
    return next((one for one in proposals if one["id"] == picked), first)


@nu.host
def _Drawn(tokens: dict[str, str], one: dict, theme: str) -> str:  # noqa: N802
    return proposal(tokens, one, theme)


@nu.host
def _Decided(decided: list[dict]) -> list[dict]:  # noqa: N802
    return [
        {
            "nr": str(nr),
            "verdict": pill(one["verdict"]),
            "who": one["who"],
            "title": one["title"],
            "when": one["at"] * 1000,
        }
        for nr, one in reversed(list(enumerate(decided))[-8:])
    ]


def inbox() -> nu.Nu:
    """The proposals that wait, and how often new ones come."""
    card = View.inbox
    bar = card.footer

    def program(studio: Studio) -> nu.Nu:
        rows = _Waiting(studio.proposals, studio.tokens)
        return ui.boot(card) >> nu.ParallelAsync(
            live(card.table.set_rows, rows, studio.proposals, studio.tokens),
            live(bar.live.set, nu.Bool(studio.paused).not_(), studio.paused),
            live(bar.pace.set, studio.pace, studio.pace),
            nu.ReactEvery(card.table.on_row_click(), lambda said: studio.picked.set(said["key"])),
            nu.ReactEvery(
                bar.live.on_change(), lambda said: studio.paused.set(nu.Bool(said["value"]).not_())
            ),
            nu.ReactEvery(bar.pace.on_change(), lambda said: studio.pace.set(said["value"])),
        )

    return in_studio(program)


def open_proposal() -> nu.Nu:
    """One proposal: what it changes, before and after, and what the checks say."""
    card = View.proposal
    # No slot of the card, as it has to come with its first document. One that is put up empty may stay so.
    drawn = card["drawn"].to(ui.HtmlRef.slot(title="The proposal", bordered=False))

    def program(studio: Studio) -> nu.Nu:
        def decide(said: str) -> nu.Nu:
            def move(one: nu.Ref) -> nu.Nu:
                done = nu.Dict(one).merge(nu.Dict.of(verdict=said, at=nustd.time.time()))
                changed = edit(studio, one["changes"], one["who"], one["title"])
                left = nu.List(studio.proposals).iter().filter(lambda p: p["id"] != one["id"])
                return (
                    (changed if said == "accepted" else nu.Noop())
                    >> studio.decided.append(done)
                    >> studio.proposals.set(left.to_list())
                )

            # In one commit, so that of two people who press at once the second finds the next one.
            return kv.atomic(nu.let(move, one=_Open(studio.proposals, studio.picked)))

        def draw(seen: nu.Ref) -> nu.Nu:
            one, tokens, theme, waiting = (seen[nr] for nr in range(4))
            shown = (
                card.set_title(one["title"])
                >> card.by.who.set(one["who"])
                >> card.by.role.set(one["role"])
                >> card.by.at.set(nu.Float(one["at"]) * 1000)
                >> card.why.set(one["why"])
                >> drawn.set_html(_Drawn(tokens, one, theme))
                >> card.footer.set(nu.str(waiting) + " waiting")
            )
            none, some = (
                card.hide() >> View.nothing.display(),
                View.nothing.hide() >> card.display(),
            )
            return nu.IfDo(nu.Is(one, None), none, some >> shown)

        buttons = card.actions
        kept = (studio.proposals, studio.picked, studio.tokens, studio.theme)
        read = nu.Tuple.of(
            _Open(studio.proposals, studio.picked),
            studio.tokens,
            studio.theme,
            nu.List(studio.proposals).len(),
        )
        return ui.boot(card) >> nu.ParallelAsync(
            live(draw, read, *kept),
            nu.ReactEvery(buttons.accept.on_click(), lambda _: decide("accepted")),
            nu.ReactEvery(buttons.decline.on_click(), lambda _: decide("declined")),
        )

    return in_studio(program)


def decided() -> nu.Nu:
    """How the last ones were decided."""
    card = View.decided
    return in_studio(
        lambda studio: (
            ui.boot(card) >> live(card.table.set_rows, _Decided(studio.decided), studio.decided)
        )
    )


INBOX = Spec("inbox", "0.1.0", inbox)
OPEN_PROPOSAL = Spec("open-proposal", "0.1.0", open_proposal)
DECIDED = Spec("decided", "0.1.0", decided)
