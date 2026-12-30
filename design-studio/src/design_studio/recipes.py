"""The Recipes: ``studio`` makes the whole space, ``release`` one release with the job that draws it."""

from __future__ import annotations

from typing import TYPE_CHECKING

import nu
import nustd.kv as kv
import nustd.time
from nucell.cell import Cell, add
from nucell.recipe import Recipe, use
from nucell_std.state import state
from nucell_std.sys.ctl import start
from nuspace.page import made, put
from nuspace.std.blocks import Text
from nuspace.std.pages import BOARD

from . import pages
from .design.proposals import PAST, PEOPLE
from .design.tokens import DEFAULTS
from .studio import STUDIO, Release, Studio


if TYPE_CHECKING:
    from collections.abc import Callable


__all__ = ["RECIPES", "release", "studio"]


# --- Pages ---


def _blocks(page: nu.Ref, blocks: tuple[dict[str, str], ...]) -> nu.Nu:
    """Add these Blocks to the Cell ``page``."""

    def one(block: nu.Ref) -> nu.Nu:
        def add_to(id: nu.Ref) -> nu.Nu:
            content = {part: block[part] for part in ("spec", "version", "args")}
            added = add(page, block["name"], cls=["block"], into=id, **content)
            written = kv.atomic(state(Text, id).text.set(block["text"]))
            return added >> nu.IfDo(block["text"] != "", written)

        return nu.let(add_to, id="")

    return nu.ForEachDo(list(blocks), one)


def _page(
    page: pages.Page,
    name: nu.StrArg,
    keep: Callable[[nu.Ref], nu.Nu] = lambda _: nu.Noop(),
    cls: tuple[str, ...] = (),
) -> nu.List[str]:
    """Make ``page``, called ``name``, with all that is on it. ``keep`` goes from its id to what else it needs."""

    def fill(id: nu.Ref) -> nu.Nu:
        looks = {"icon": f"lucide:{page.icon}", "about": page.about}
        inside = (nu.let(lambda ids: put(ids, id), ids=_page(one, one.name)) for one in page.pages)
        return (
            Cell.from_id(id).set_attributes(looks)
            >> _blocks(id, page.blocks)
            >> nu.Sequential(*inside)
            >> keep(id)
        )

    # Wide, and each open one in a process of its own.
    classes = ["page", "mp-proc", *cls]
    return made(name, cls=classes, spec="nuspace.board", version=BOARD.version, keep=fill)


def _job(id: nu.Ref, name: str, icon: str, cls: tuple[str, ...] = ()) -> nu.Nu:
    """Add a job to the Page ``id``, with the Spec of its name, and have it run from now on."""
    looks = {"icon": f"lucide:{icon}"}
    content = {"spec": f"design_studio.{name}", "version": pages.VERSION}
    added = add(id, name, cls=list(cls), attributes=looks, **content)
    return added >> start(Cell.from_id(id) / name)


# --- a release ---


def release(
    studio: nu.StrArg, name: nu.StrArg, version: nu.StrArg, tokens: nu.DictArg[str, str]
) -> nu.List[str]:
    """The Page of a release, with the job that begins to draw its files at once.

    Args:
        studio: The Page of the studio.
        name: The name of the new Page.
        version: What the release is called.
        tokens: The tokens it is made of.
    """

    def keep(id: nu.Ref) -> nu.Nu:
        kept = state(Release, id)
        written = (
            kept.studio.set(studio)
            >> kept.version.set(version)
            >> kept.tokens.set(tokens)
            >> kept.files.set([])
            >> kept.current.set("")
        )
        # In a process of its own, as drawing is work.
        return kv.atomic(written) >> _job(id, "build", "hammer", cls=("mp-proc",))

    return _page(pages.RELEASE, name, keep)


# --- the whole space ---


@nu.host
def _Past(now: float) -> list[dict]:  # noqa: N802
    """:data:`PAST` as decided proposals."""
    return [
        {
            "id": f"past-{nr}",
            "at": now - days * 86400,
            "who": who,
            "role": PEOPLE[who],
            "title": title,
            "why": "",
            "changes": {},
            "verdict": verdict,
        }
        for nr, (who, title, verdict, days) in enumerate(PAST)
    ]


def _first(studio: Studio) -> nu.Nu:
    """All that a new studio keeps."""
    return kv.atomic(
        studio.tokens.set(DEFAULTS)
        >> studio.history.set([])
        >> studio.theme.set("auto")
        >> studio.proposals.set([])
        >> studio.decided.set(_Past(nustd.time.time()))
        >> studio.picked.set("")
        >> studio.arrived.set(0)
        >> studio.pace.set(24)
        >> studio.paused.set(False)
        >> studio.releases.set([])
    )


def studio() -> nu.List[str]:
    """A design system with its Pages, its first release and its team."""

    def keep(id: nu.Ref) -> nu.Nu:
        # As the form on the Page of the releases makes the next ones.
        first = use(
            "design_studio.release", studio=id, name="v1-0-0", version="v1.0.0", tokens=DEFAULTS
        )
        releases = Cell.from_id(id) / pages.RELEASES.name
        released = nu.let(lambda ids: put(ids, releases), ids=first)
        return _first(state(Studio, id)) >> released >> _job(id, "team", "users")

    return _page(pages.STUDIO, pages.STUDIO.name, keep, cls=(STUDIO,))


RECIPES = (
    Recipe(
        "studio",
        "A design system: tokens, and all that is drawn from them.",
        studio,
        {"title": "Design studio", "icon": "lucide:palette", "menu": "page"},
    ),
    Recipe("release", "A release of a design system, with the job that draws its files.", release),
)
