"""The cells validate, and the build script does what it says to a space."""

import importlib

import nu
import nuspace
import pytest
from nuspace.shapes import ROOT, Space
from nuspace.web.shapes import Web
from nuverse.plane import BoardPlane

from tilinglab import build as B
from tilinglab.plan import PLANES
from tilinglab.shapes import desk

QUIET = dict(say=lambda *_: None)
MODULES = [m for p in PLANES.values() for m in p.cells()]


@pytest.mark.parametrize("module", MODULES)
def test_every_cell_validates(module):
    ids = dict.fromkeys(PLANES, "some-plane-abc123")
    nu.validate(nu.compile(importlib.import_module(f"tilinglab.cells.{module}").cell(**ids)()))


@pytest.fixture
def space(tmp_path, monkeypatch):
    monkeypatch.setenv("NUSPACE_TELEMETRY", "0")
    return str(tmp_path / "space")


def names(space):
    at = lambda i: nuspace.cell.title(nuspace.Cell.from_id(nu.Str(i)))
    return B.read(space, nuspace.plane.children(ROOT).iter().map(at).to_list())


def test_build_then_build_again(space):
    ids = B.build(space, examples=False, **QUIET)
    assert sorted(ids) == sorted(PLANES)
    found = B.find(space)
    assert {k: sorted(f.cells) for k, f in found.items()} == {k: sorted(p.cells()) for k, p in PLANES.items()}
    before = names(space)
    assert B.build(space, examples=False, **QUIET) == ids and names(space) == before


def test_home_stays_home_and_strangers_are_left_alone(space):
    B.ready(space)
    mine = B.run(space, nuspace.atomic(nuspace.plane.add(ROOT, BoardPlane.SOURCE, name="workbench", classes=["web"], id_into=B.Out.v)))
    ids = B.build(space, examples=False, **QUIET)
    assert ids["workbench"] != mine
    assert B.read(space, nuspace.plane.children(mine)) == []
    roles = B.read(space, nu.If(Web.roles.exists(), Web.roles.extract(), nu.Literal({}))) or {}
    assert roles.get("home") not in ids.values()


def test_a_renamed_plane_is_found_and_what_is_kept_stays(space):
    ids = B.build(space, examples=False, **QUIET)
    d = desk(ids["workbench"])
    B.run(space, nuspace.atomic(d.notes.set("mine")) >> nuspace.atomic(nuspace.cell.rename(nuspace.Cell.from_id(ids["workbench"]), "atelier")))
    assert B.build(space, arrange=True, **QUIET) == ids
    assert "atelier" in names(space) and "workbench" not in names(space)
    assert B.read(space, d.notes) == "mine"


def test_the_first_experiments(space):
    ids = B.build(space, **QUIET)
    d = desk(ids["workbench"])
    kept = B.read(space, d.experiments.extract())
    assert len(kept) == 8 and all('"valid": true' in e["facts"] for e in kept.values())
    assert B.read(space, d.questions.len()) == 4
