"""The releases: a form that cuts one, the list, and what the Page of one shows while its job draws."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import nu
import nuspace
import nustd.kv as kv
import nustd.time
import nustd.ui as ui
from design_studio.design.files import make, plan
from design_studio.design.tokens import changed, counted, difference
from design_studio.drawings.release import images
from design_studio.studio import Release, Studio, in_studio, live, studio_page
from nucell.cell import Cell
from nucell.run import Here
from nucell.spec import Spec
from nucell_std.blob import blobs
from nucell_std.state import state


if TYPE_CHECKING:
    from collections.abc import Callable


__all__ = [
    "BUILD_PROGRESS",
    "NEW_RELEASE",
    "RELEASE_CSS",
    "RELEASE_FILES",
    "RELEASE_IMAGES",
    "RELEASE_TABLE",
]


_PAGE = Cell.from_id(Here.cell).parent()


# --- on the Page of all releases ---


class VersionGroup(ui.InputGroup):
    """The version, and the button."""

    version = ui.InputRef.slot(label="Version")
    cut = ui.ButtonRef.slot(label="Cut release", icon="package")


class NewCard(ui.Card):
    """What moved since the last one, and the form."""

    moved = ui.MarkdownRef.slot(readonly=True)
    form = VersionGroup.slot()


class ReleaseCard(ui.Card):
    """All releases."""

    table = ui.DataTableRef.slot(
        columns=[
            {
                "key": "version",
                "label": "Release",
                "width": 110,
                "cell": ui.PageLinkRef.slot(variant="inline"),
            },
            {"key": "files", "label": "Files", "kind": "number", "width": 80, "align": "end"},
            {"key": "size", "label": "Size", "width": 100, "align": "end"},
            {"key": "moved", "label": "From the defaults", "hide_below": 560},
            {"key": "when", "label": "Cut", "width": 110, "cell": ui.RelativeTimeRef},
        ],
        row_key="page",
        density="compact",
        label="Releases",
    )


# --- on the Page of one ---


class ProgressCard(ui.Card):
    """How far the job is."""

    actions = ui.StatusPillRef.slot()
    progress = ui.ProgressRef.slot()
    stats = ui.GridRef.slot(ui.StatRef, max_columns=4, min_cell_width=140, gap=3)


class FileCard(ui.Card):
    """The files, each to be downloaded."""

    table = ui.DataTableRef.slot(
        columns=[
            {
                "key": "name",
                "label": "File",
                # In a tab of its own, which the download closes. In this one it would be a path of the space.
                "cell": ui.LinkRef.slot(target="_blank", external=False),
            },
            {
                "key": "kind",
                "label": "Kind",
                "width": 80,
                "cell": ui.BadgeRef.slot(variant="neutral", size="sm"),
            },
            {"key": "size", "label": "Size", "width": 100, "align": "end"},
            {"key": "took", "label": "Drawn in", "width": 100, "align": "end"},
        ],
        row_key="key",
        density="compact",
        label="Files",
    )


class View(nu.Shape):
    """What the Blocks of the releases draw, one of these each."""

    history = ui.HistoryRef.slot()
    new = NewCard.slot(
        title="New release", subtitle="A page of its own, and a job that draws every file"
    )
    releases = ReleaseCard.slot(title="Releases", subtitle="Newest first. Each opens its page.")
    progress = ProgressCard.slot(title="Build", subtitle="A job in a process of its own")
    images = ui.HtmlRef.slot(title="PNGs", bordered=False)
    files = FileCard.slot(
        title="Files", subtitle="As the job draws them. Click one to download it."
    )
    css = ui.CodeRef.slot(language="css", max_height=320)


@nu.host
def _Moved(tokens: dict[str, str], releases: list[dict]) -> str:  # noqa: N802
    """What the next release would bring, as markdown."""
    if not releases:
        return "#### Nothing released yet\n\nThe first release has every token as it is now."
    last = releases[-1]
    keys = difference(tokens, last["tokens"])
    if not keys:
        return f"#### Nothing new since {last['version']}\n\nEvery token is as it was released."
    more = f" and {len(keys) - 10} more" if len(keys) > 10 else ""
    listed = ", ".join(f"`{key}`" for key in keys[:10])
    return f"#### {counted(keys)} changed since {last['version']}\n\n{listed}{more}"


@nu.host
def _Next(releases: list[dict]) -> str:  # noqa: N802
    """The version after the last one."""
    last = releases[-1]["version"] if releases else "v0.9.0"
    found = re.match(r"v?(\d+)\.(\d+)", last)
    return f"v{found[1]}.{int(found[2]) + 1}.0" if found else f"{last}-next"


@nu.host
def _Name(version: str) -> str:  # noqa: N802
    """The name of the Page of a version, as a Cell can have it."""
    return re.sub(r"[^a-z0-9]+", "-", version.lower()).strip("-") or "release"


@nu.host
def _Releases(releases: list[dict], paths: dict[str, str]) -> list[dict]:  # noqa: N802
    """The rows, newest first, of those whose Page is still there."""
    return [
        {
            "page": one["page"],
            "version": {"href": f"/c{paths[one['page']]}", "title": one["version"]},
            "files": one["files"],
            "size": f"{one['bytes'] / 1024:.0f} KB",
            "moved": counted(changed(one["tokens"])),
            "when": one["at"] * 1000,
        }
        for one in reversed(releases)
        if paths[one["page"]]
    ]


def new_release() -> nu.Nu:
    """Cut a release of the tokens as they are, and open its Page."""
    card, history = View.new, View.history
    form = card.form

    def program(studio: Studio) -> nu.Nu:
        def cut(version: nu.Ref) -> nu.Nu:
            page = _PAGE / _Name(version)
            made = nuspace.add(
                "design_studio.release",
                _PAGE,
                name=_Name(version),
                studio=kv.atomic(studio_page()),
                version=version,
                tokens=kv.atomic(studio.tokens),
            )
            there = nu.If(kv.atomic(page.exists()), nu.List.of(page), made)
            href = lambda ids: nu.Str("/c") + Cell.from_id(ids[0]).path()  # noqa: E731
            return nu.IfDo(
                nu.Str(version) != "", nu.let(lambda ids: history.push(href(ids)), ids=there)
            )

        asked = nu.OnAny(form.cut.on_click(), form.version.on_submit())
        moved = _Moved(studio.tokens, studio.releases)
        return ui.boot(history, card) >> nu.ParallelAsync(
            live(card.moved.set, moved, studio.tokens, studio.releases),
            live(form.version.set, _Next(studio.releases), studio.releases),
            nu.ReactEvery(asked, lambda _: nu.let(cut, version=nu.Str(form.version).strip())),
        )

    return in_studio(program)


def release_table() -> nu.Nu:
    """Every release that is done."""
    card = View.releases

    def program(studio: Studio) -> nu.Nu:
        ids = nu.List(studio.releases).iter().map(lambda one: one["page"])
        paths = ids.map(lambda id: nu.Tuple.of(id, Cell.from_id(id).path().fallback("")))
        rows = _Releases(studio.releases, nu.dict(paths.to_list()))
        change = nu.OnAny(studio.releases.on_change(), _PAGE.on_children_change())
        return ui.boot(card) >> nu.Reconcile(
            change, nu.let(lambda rows: card.table.set_rows(rows), rows=rows)
        )

    return in_studio(program)


# --- on the Page of one ---

_RELEASE = state(Release, _PAGE)

STATS = {"files": "Files", "size": "Size", "took": "Took", "now": "Drawing"}


@nu.host
def _Progress(  # noqa: N802
    files: list[dict], current: str, started: float | None, finished: float | None, now: float
) -> dict[str, object]:
    total = len(plan())
    if finished:
        tone, verdict = "ok", "Released"
    elif started:
        tone, verdict = "info", "Building"
    else:
        tone, verdict = "neutral", "Starting"
    return {
        "tone": tone,
        "verdict": verdict,
        "share": len(files) / total,
        "caption": f"{len(files)} of {total} files",
        "files": str(len(files)),
        "size": f"{sum(file['bytes'] for file in files) / 1024:.0f} KB",
        "took": f"{(finished or now) - started:.1f}s" if started else "-",
        "now": current or ("All done" if finished else "-"),
    }


@nu.host
def _Files(files: list[dict]) -> list[dict]:  # noqa: N802
    def size(count: int) -> str:
        return f"{count / 1024:.1f} KB" if count >= 1024 else f"{count} B"

    return [
        {
            "key": file["name"],
            "name": {"label": file["name"], "href": file["url"]},
            "kind": file["kind"],
            "size": size(file["bytes"]),
            "took": f"{file['ms']} ms",
        }
        for file in files
    ]


@nu.host
def _Css(tokens: dict[str, str], version: str) -> str:  # noqa: N802
    return make(tokens, plan()[0], version).decode()


_Images = nu.host(images, name="Images")


def build_progress() -> nu.Nu:
    """How far the job is, and what it draws."""
    card, kept = View.progress, _RELEASE

    def draw(seen: nu.Ref) -> nu.Nu:
        numbers = (card.stats[key].set(seen[key], label=label) for key, label in STATS.items())
        return (
            card.actions.set(seen["verdict"], tone=seen["tone"])
            >> card.progress.set(seen["share"], caption=seen["caption"])
            >> nu.Sequential(*numbers)
        )

    read = _Progress(
        kept.files,
        kept.current,
        kept.started.fallback(None),
        kept.finished.fallback(None),
        nustd.time.time(),
    )
    return kv.atomic_steps(ui.boot(card) >> live(draw, read, kept))


def _of_files(draw: Callable[[nu.Ref], nu.Nu], read: Callable[[nu.Nu], nu.Nu]) -> nu.Nu:
    """``draw`` what ``read`` makes of the files, each with the ``url`` it is served at, as they come."""

    def served(file: nu.Ref) -> nu.Nu:
        return nu.Dict(file).merge(nu.Dict.of(url=blobs.url(file["blob"], download=True)))

    files = nu.List(_RELEASE.files).iter().map(served).to_list()
    return kv.atomic_steps(live(draw, read(files), _RELEASE.files))


def release_images() -> nu.Nu:
    """The PNGs at their sizes."""
    frame = View.images
    return _of_files(frame.set_html, lambda files: _Images(_RELEASE.tokens, files))


def release_files() -> nu.Nu:
    """Every file, with a link that downloads it."""
    card = View.files
    return ui.boot(card) >> _of_files(card.table.set_rows, _Files)


def release_css() -> nu.Nu:
    """The tokens as CSS, as ``tokens.css`` has them."""
    code = View.css
    css = kv.atomic(_Css(_RELEASE.tokens, _RELEASE.version))
    return ui.boot(code) >> code.set(css) >> nu.Park()


NEW_RELEASE = Spec("new-release", "0.1.0", new_release)
RELEASE_TABLE = Spec("release-table", "0.1.0", release_table)
BUILD_PROGRESS = Spec("build-progress", "0.1.0", build_progress)
RELEASE_IMAGES = Spec("release-images", "0.1.0", release_images)
RELEASE_FILES = Spec("release-files", "0.1.0", release_files)
RELEASE_CSS = Spec("release-css", "0.1.0", release_css)
