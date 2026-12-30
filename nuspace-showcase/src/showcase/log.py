"""A log that grows by a line a second and stays at its end, as ``tail -f`` does."""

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


#: How many lines it begins with, and where it stops, so that a space does not grow for ever.
FIRST, MOST = 200, 1000


class Log(Page, arrangement.List, viewport.Virtualize, viewport.Follow):
    """Lines, a Block each. Only the last ones run, and older ones load as somebody scrolls up."""

    width = "full"
    frame = "bare"
    gutter = False
    lazy = True
    arrangement_enabled = False
    executor = executors.web.lazy_list()

    @classmethod
    def reactions(cls, ref: nu.Ref) -> list[nu.Nu]:
        """A line a second."""

        def add(count: nu.Ref) -> nu.Nu:
            text = LineText(nu.Int(count) + 1)
            return nu.IfDo(count < MOST, put_new("showcase.log-line", Here.cell, text=text))

        return [every(1.0, logged(nu.let(add, count=blocks().count()), ref))]


LOG = Log.spec("log", "0.1.0")


def log_line(text: str) -> nu.Nu:
    """One line."""
    # Only for the air at its sides, as the Page has none.
    row = ui.ContainerRef("line", props={"max_width": "full"})
    return row["text"].to(ui.TextRef.slot(mono=True, size="sm")).set(text)


LINE = Spec("log-line", "0.1.0", log_line)


def new_line(text: nu.StrArg) -> nu.Nu:
    """Make one."""
    return made(
        "line",
        cls=["block"],
        spec="showcase.log-line",
        version=LINE.version,
        args=spec_args(text=text),
    )


# --- what it says ---

SERVICES = ("api", "worker", "auth", "db")
ROUTES = ("GET /orders", "POST /orders", "GET /customers/42", "GET /search?q=mug", "POST /login")
JOBS = ("report.nightly", "mail.digest", "index.orders", "thumbs.resize")


def line_text(nr: int) -> str:
    """The text of a line by its number, a second after the one before."""
    minutes, second = divmod(nr, 60)
    start = f"{9 + minutes // 60:02d}:{minutes % 60:02d}:{second:02d}"
    service = SERVICES[nr % len(SERVICES)]
    if nr % 23 == 0:
        level, what = "ERROR", "upstream timed out after 5000ms, retrying (1/3)"
    elif nr % 7 == 0:
        level, what = "WARN", f"slow query: {40 + nr % 60 * 7}ms on orders_by_day"
    elif service == "worker":
        level, what = "INFO", f"job {JOBS[nr // 4 % len(JOBS)]} done in {nr % 9 + 1}.{nr % 10}s"
    else:
        level, what = "INFO", f"{ROUTES[nr % len(ROUTES)]} 200 {8 + nr * 13 % 90}ms"
    return f"{start} {level:<5} {service:<6} {what}"


LineText = nu.host(line_text, name="LineText")


def fill(page: nu.Ref) -> nu.Nu:
    """The first lines."""
    return put_many(page, [line_text(nr) for nr in range(1, FIRST + 1)], new_line)


SPECS = (LOG, LINE)

RECIPES = (
    page_recipe(
        "log",
        "A log that grows by a line a second and stays at its end.",
        title="Log",
        icon="lucide:scroll-text",
        kind=LOG,
        fill=fill,
    ),
    Recipe("log-line", "One line of a log.", new_line),
)
