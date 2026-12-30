"""The jobs of a studio: what goes on while nobody has a Page open.

- ``build`` draws the files of one release, in a process of its own.
- ``team`` sends proposals.
"""

from __future__ import annotations

import random
import time

import nu
import nustd.kv as kv
import nustd.time
from nucell.cell import Cell
from nucell.run import Here
from nucell.spec import Spec
from nucell_std.blob import Blobs
from nucell_std.state import state

from .design.files import MIMES, make, plan
from .design.proposals import PEOPLE, POOL
from .studio import Release, Studio, in_studio


__all__ = ["BUILD", "TEAM"]


# --- drawing a release ---


@nu.host
def _Left(files: list[dict]) -> list[dict]:  # noqa: N802
    """What is still to be drawn."""
    done = {file["name"] for file in files}
    return [file for file in plan() if file["name"] not in done]


@nu.host
def _Made(tokens: dict[str, str], file: dict, version: str) -> dict:  # noqa: N802
    began = time.perf_counter()
    content = make(tokens, file, version)
    return {
        "content": content,
        "mime": MIMES[file["kind"]],
        "bytes": len(content),
        "ms": round((time.perf_counter() - began) * 1000),
    }


def build() -> nu.Nu:
    """Draw every file of the release that this Cell is in, and add it to those of the studio.

    One that was cut off goes on with the files that are left.
    """
    page = Cell.from_id(Here.cell).parent()
    release = state(Release, page)
    studio = state(Studio, release.studio)

    def one(file: nu.Ref) -> nu.Nu:
        def store(made: nu.Ref) -> nu.Nu:
            def note(blob: nu.Ref) -> nu.Nu:
                line = nu.Dict.of(
                    name=file["name"],
                    kind=file["kind"],
                    blob=blob,
                    bytes=made["bytes"],
                    ms=made["ms"],
                )
                return release.files.append(line)

            put = Blobs.put(made["content"], mime=made["mime"], name=file["name"])
            return nu.let(note, blob=put)

        drawn = _Made(release.tokens, file, release.version)
        return release.current.set(file["name"]) >> nu.let(store, made=drawn)

    files = nu.List(release.files)
    done = nu.Dict.of(
        page=page,
        version=release.version,
        at=nustd.time.time(),
        files=files.len(),
        bytes=files.iter().map(lambda file: file["bytes"]).sum(),
        tokens=release.tokens,
    )
    listed = nu.let(lambda done: studio.releases.append(done), done=done)
    ended = kv.atomic(release.current.set("") >> release.finished.set(nustd.time.time()) >> listed)
    draw = nu.ForEachDo(_Left(release.files), one)
    begun = release.started.init(nustd.time.time())
    return kv.atomic_steps(nu.IfDo(release.finished.exists().not_(), begun >> draw >> ended))


# --- the team ---

#: How many proposals wait at most.
ROOM = 4


@nu.host
def _Proposal(nr: int, now: float) -> dict:  # noqa: N802
    """The proposal that comes after ``nr`` others."""
    who, title, why, changes = POOL[nr % len(POOL)]
    about = {"who": who, "role": PEOPLE[who], "title": title, "why": why, "changes": changes}
    return {"id": f"p{nr}", "at": now, **about}


@nu.host
def _Wait(pace: float) -> float:  # noqa: N802
    """About ``pace`` seconds, never on the beat."""
    return pace * random.uniform(0.8, 1.2)  # noqa: S311


def team() -> nu.Nu:
    """Send a proposal every so often, as long as there is room for one and nobody paused it."""

    def program(studio: Studio) -> nu.Nu:
        come = studio.proposals.append(_Proposal(studio.arrived, nustd.time.time()))
        counted = studio.arrived.set(studio.arrived + 1)
        room = nu.List(studio.proposals).len() < ROOM
        send = kv.atomic(nu.IfDo(room, come >> counted))

        def sending(pace: nu.Ref) -> nu.Nu:
            return nu.ForeverDo(nu.Delay(_Wait(pace)) >> send)

        # Another pace counts at once, and not only after the wait that is going on.
        pace = nu.If(studio.paused, None, studio.pace)
        changes = nu.OnAny(studio.pace.on_change(), studio.paused.on_change())
        return nu.ReconcileLatest(pace, changes, sending)

    return in_studio(program)


BUILD = Spec("build", "0.1.0", build)
TEAM = Spec("team", "0.1.0", team)
