"""A chat of a thousand messages. The last ones are in view, and older ones load as you scroll up.

Each message is a Block. One Recipe makes them: the first thousand, and what you send. Nobody answers
but a small echo.
"""

from __future__ import annotations

import nu
import nustd.ui as ui
from nucell.cell import Cell
from nucell.recipe import Recipe
from nucell.run import Here
from nucell.spec import Spec
from nuspace.page import Page, arrangement, executors, made, spec_args, viewport

from .recipe import page_recipe, put_many, put_new


__all__ = ["RECIPES", "SPECS"]


class Chat(Page, arrangement.List, viewport.Virtualize, viewport.Follow):
    """A list that is read from its end, and stays there as it grows.

    Only the messages that are loaded run, and only those near the view are drawn.
    """

    frame = "bare"
    gutter = False
    lazy = True
    #: How many more load each time.
    page = 40
    arrangement_enabled = False
    executor = executors.web.lazy_list()


CHAT = Chat.spec("chat", "0.1.0")


# --- a message ---


def message(who: str, text: str) -> nu.Nu:
    """One message, by ``you`` or by somebody else."""
    look = "accent" if who == "you" else "sunken"
    card = ui.CardRef("message", props={"size": "sm", "variant": look})
    return card["text"].to(ui.MarkdownRef).set(text)


MESSAGE = Spec("message", "0.1.0", message)


def new_message(who: nu.StrArg, text: nu.StrArg) -> nu.Nu:
    """Make one."""
    return made(
        "message",
        cls=["block"],
        spec="showcase.message",
        version=MESSAGE.version,
        args=spec_args(who=who, text=text),
    )


# --- the line to write in ---


class Line(ui.InputGroup):
    """The text and its button."""

    text = ui.InputRef.slot(placeholder="Say something", required=True)
    send = ui.ButtonRef.slot(label="Send", icon="send", submit=True)


class Writing(ui.Form):
    """Sent with the button or with Enter."""

    line = Line.slot()


class View(nu.Shape):
    """What the last Block draws."""

    form = Writing.slot(clear_on_submit=True)


def composer() -> nu.Nu:
    """Puts what you send right above itself, and then the echo."""
    page = Cell.from_id(Here.cell).parent()

    def say(who: str, text: nu.StrArg) -> nu.Nu:
        return put_new("showcase.message", page, before=Here.cell, who=who, text=text)

    def sent(form: nu.Ref) -> nu.Nu:
        text = nu.Str(form["values"]["line"]["text"]).strip()
        return say("you", text) >> nu.Delay(0.6) >> say("echo", nu.Str("You said: ") + text)

    return ui.boot(View.form) >> nu.ReactEvery(View.form.on_submit(), sent)


COMPOSER = Spec("composer", "0.1.0", composer)


def new_composer() -> nu.Nu:
    """Make one."""
    return made("composer", cls=["block"], spec="showcase.composer", version=COMPOSER.version)


# --- the chat ---

TOPICS = (
    (
        "the retry loop in the uploader",
        "It backs off twice then gives up. The third attempt never runs.",
    ),
    (
        "why the build is slow",
        "Most of it is the type check. The bundle itself is under ten seconds.",
    ),
    ("the flaky login test", "It races the cookie write. Waiting on the redirect fixes it."),
    (
        "naming the new module",
        "`ledger` reads better than `accounts`: it holds entries, not people.",
    ),
    (
        "the memory spike at noon",
        "The report job loads every row at once. Streaming it keeps us flat.",
    ),
    ("dark mode contrast", "Body text is 4.1:1 on the card. One step lighter gets us past 4.5."),
    ("the migration plan", "Two steps: write both columns for a week, then drop the old one."),
    (
        "caching the search results",
        "Key on the query and the index version, so a reindex clears it for free.",
    ),
    (
        "the empty state copy",
        "Say what the page is for and give one button. No illustration needed.",
    ),
    (
        "splitting the settings page",
        "Account, workspace, billing. Three tabs, each one short form.",
    ),
)


def conversation(rounds: int = 10) -> list[dict[str, str]]:
    """Ten messages on each topic, a hundred in a round."""
    said = []
    for nr, (topic, answer) in enumerate(TOPICS * rounds, 1):
        said += [
            ("you", f"Can you look at {topic}?"),
            ("Ada", f"Sure. Reading through it now. Topic {nr}."),
            ("you", "What did you find?"),
            ("Ada", answer),
            ("you", "Is that the whole story?"),
            ("Ada", "Mostly. There is one edge case when the input is empty, worth a test."),
            ("you", "Write the test first, then the fix."),
            (
                "Ada",
                "Done: the test fails on main and passes with the fix.\n\n```\n1 passed in 0.12s\n```",
            ),
            ("you", "Nice. Next one."),
            ("Ada", f"Closing out {topic}. Ready when you are."),
        ]
    return [{"who": who, "text": text} for who, text in said]


def fill(page: nu.Ref) -> nu.Nu:
    """The conversation so far, and the line to write in."""
    said = put_many(page, conversation(), lambda one: new_message(one["who"], one["text"]))
    return said >> put_new("showcase.composer", page)


SPECS = (CHAT, MESSAGE, COMPOSER)

RECIPES = (
    page_recipe(
        "chat",
        "A thousand messages, a Block each. Older ones load as you scroll up.",
        title="Chat",
        icon="lucide:messages-square",
        kind=CHAT,
        fill=fill,
    ),
    Recipe("message", "One message of a chat.", new_message),
    Recipe("composer", "The line to write a message in, for the end of a chat.", new_composer),
)
