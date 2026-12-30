"""What is on every page, and where it sits. Plain data, which the Recipe makes into Cells."""

from __future__ import annotations


__all__ = ["HOME", "PAGES"]


def _beside(*columns: tuple[float, tuple[str, ...]]) -> dict:
    """A row of columns: the part of the width each takes, and the Blocks in it."""
    return {
        "kind": "strip",
        "columns": [{"share": share, "blocks": list(blocks)} for share, blocks in columns],
    }


def _alone(block: str) -> dict:
    """A row with one Block."""
    return {"kind": "block", "block": block}


def _page(name: str, icon: str, *rows: dict, searches: bool = False) -> dict:
    """A page. The Spec of a Block is called ``<name>.<block>``.

    One that ``searches`` has a Cell for long searches too, see :mod:`.search`.
    """
    columns = [
        column for row in rows for column in row.get("columns", [{"blocks": [row.get("block")]}])
    ]
    return {
        "name": name,
        "icon": f"lucide:{icon}",
        "blocks": [block for column in columns for block in column["blocks"]],
        "rows": list(rows),
        "searches": searches,
    }


HOME = _page(
    "home",
    "hexagon",
    _alone("now"),
    _alone("pages"),
    _beside((0.5, ("latest",)), (0.5, ("questions",))),
)

PAGES = [
    _page(
        "symmetry",
        "snowflake",
        _beside((0.66, ("pattern",)), (0.34, ("facts", "motif"))),
        _alone("groups"),
    ),
    _page(
        "substitution",
        "git-fork",
        _beside((0.62, ("tiling",)), (0.38, ("rule",))),
        _alone("atlas"),
    ),
    _page(
        "aperiodic",
        "infinity",
        _alone("spectre"),
        _alone("wang"),
        _alone("sets"),
        searches=True,
    ),
    _page("projection", "sparkles", _alone("multigrid"), _alone("compare")),
    _page(
        "workbench",
        "pencil-ruler",
        _alone("head"),
        _beside((0.4, ("text",)), (0.6, ("patch",))),
        _beside((0.4, ("rule",)), (0.6, ("measures",))),
        _alone("rules"),
        _beside((0.5, ("corners",)), (0.5, ("diffraction",))),
        _alone("experiments"),
        _beside((0.5, ("questions",)), (0.5, ("notes",))),
        searches=True,
    ),
]
