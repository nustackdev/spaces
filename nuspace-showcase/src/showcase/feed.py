"""A feed with the newest on top. Posts come in while you read, and older ones load as you scroll down."""

from __future__ import annotations

import nu
import nustd.ui as ui
from nucell.recipe import Recipe
from nucell.run import Here
from nucell.spec import Spec
from nuspace.page import Page, arrangement, blocks, executors, logged, made, spec_args, viewport

from .recipe import page_recipe, put_many, put_new
from .ticking import every


__all__ = ["RECIPES", "SPECS"]


#: How many posts it begins with, and where it stops.
FIRST, MOST = 300, 600


class Feed(Page, arrangement.List, viewport.Virtualize):
    """Posts, a Block each. What you read stays in its place as others come in above it."""

    frame = "bare"
    lazy = True
    newest_first = True
    window = 30
    arrangement_enabled = False
    executor = executors.web.lazy_list()

    @classmethod
    def reactions(cls, ref: nu.Ref) -> list[nu.Nu]:
        """A post every four seconds."""

        def add(count: nu.Ref) -> nu.Nu:
            post = nu.Dict(NextPost(nu.Int(count) + 1))
            new = put_new(
                "showcase.post",
                Here.cell,
                before=blocks().first(),
                who=post["who"],
                text=post["text"],
            )
            return nu.IfDo(count < MOST, new)

        return [every(4.0, logged(nu.let(add, count=blocks().count()), ref))]


FEED = Feed.spec("feed", "0.1.0")


def post(who: str, text: str) -> nu.Nu:
    """One post, on a card."""
    card = ui.CardRef("post", props={"size": "sm"})
    return card["text"].to(ui.MarkdownRef).set(f"**{who}**\n\n{text}")


POST = Spec("post", "0.1.0", post)


def new_post(who: nu.StrArg, text: nu.StrArg) -> nu.Nu:
    """Make one."""
    return made(
        "post",
        cls=["block"],
        spec="showcase.post",
        version=POST.version,
        args=spec_args(who=who, text=text),
    )


# --- what they say ---

PEOPLE = ("Ada Park", "Lin Okafor", "Sam Ruiz", "Noor Haddad", "Theo Lind")
TEXTS = (
    "Shipped the CSV export. Big files stream now, nothing waits on the whole table.",
    "The login test is green ten runs in a row. It was racing the cookie write.",
    "Reading list for the week: three papers on retrieval, one on caching.",
    "Moved the nightly report to a stream. Memory at noon is flat for the first time.",
    "New empty state on billing: one line on what the page is for, one button.",
    "The index on orders by customer is live. The account page loads in a third of the time.",
    "Pairing on the webhook retries this afternoon, come by if you are curious.",
)


def nth_post(nr: int) -> dict[str, str]:
    """A post by its number, the oldest is 1."""
    who, text = PEOPLE[nr % len(PEOPLE)], TEXTS[nr * 3 % len(TEXTS)]
    return {"who": f"{who} · post {nr}", "text": text}


NextPost = nu.host(nth_post, name="NextPost")


def fill(page: nu.Ref) -> nu.Nu:
    """The first posts, the newest on top."""
    posts = [nth_post(nr) for nr in range(FIRST, 0, -1)]
    return put_many(page, posts, lambda one: new_post(one["who"], one["text"]))


SPECS = (FEED, POST)

RECIPES = (
    page_recipe(
        "feed",
        "Posts with the newest on top. What you read stays in place as more come in above it.",
        title="Feed",
        icon="lucide:rss",
        kind=FEED,
        fill=fill,
    ),
    Recipe("post", "One post of a feed.", new_post),
)
