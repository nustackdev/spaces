"""The planes and what is on them, row by row. ``build.py`` lays this out."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Plan:
    name: str  # in the sidebar, when it is made
    icon: str
    mark: str  # the cell that tells this plane from any other
    rows: tuple  # a row is a cell, or columns of (cells, share)

    def cells(self) -> list[str]:
        return [c for row in self.rows for c in ([row] if isinstance(row, str) else [c for cells, _ in row for c in cells])]


#: By the key the cells know a plane by.
PLANES = {
    "home": Plan("tilings", "lucide:hexagon", "masthead", (
        "masthead",
        "map",
        [(["working"], 0.5), (["open_questions"], 0.5)],
    )),
    "symmetry": Plan("symmetry", "lucide:snowflake", "symmetry_pattern", (
        [(["symmetry_pattern"], 0.66), (["symmetry_facts"], 0.34)],
        "symmetry_groups",
    )),
    "substitution": Plan("substitution", "lucide:git-fork", "known_shown", (
        [(["known_shown"], 0.62), (["known_facts"], 0.38)],
        "known_atlas",
    )),
    "aperiodic": Plan("aperiodic", "lucide:infinity", "monotile", ("monotile", "wang_lab", "aperiodic_sets")),
    "projection": Plan("projection", "lucide:sparkles", "grid_lab", ("grid_lab", "compare")),
    "workbench": Plan("workbench", "lucide:pencil-ruler", "bar", (
        "bar",
        [(["editor"], 0.4), (["view"], 0.6)],
        [(["rule"], 0.4), (["measures"], 0.6)],
        "finder",
        [(["stars"], 0.5), (["spectrum"], 0.5)],
        "experiments",
        [(["questions"], 0.5), (["notes"], 0.5)],
    )),
}
