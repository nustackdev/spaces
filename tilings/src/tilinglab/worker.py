"""Long searches in a process of their own: a job as json on stdin, its answer as json on stdout."""

from __future__ import annotations

import asyncio
import json
import sys


async def run(job: str, **args) -> dict:
    """Run ``job`` elsewhere and wait. Cancelling the wait ends the process."""
    p = await asyncio.create_subprocess_exec(
        sys.executable, "-m", "tilinglab.worker", stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    try:
        out, err = await p.communicate(json.dumps({"job": job, "args": args}).encode())
    finally:
        if p.returncode is None:
            p.kill()
            await p.wait()
    if p.returncode:
        return {"error": err.decode().strip().splitlines()[-1][:300] if err else "the search ended early"}
    return json.loads(out)


def find(text: str, tile: str, flips: bool, seconds: float) -> dict:
    from . import draw
    from .dissect import dissections
    from .lang import parse, spell

    d = parse(text)
    got = dissections(d, tile, max_ways=240, seconds=seconds, flips=flips)
    shown = [{"kids": [spell(k) for k in w], "svg": draw.uri(draw.rule(d, tile, 0, 220, 1.35, numbers=False, kids=w))} for w in got.ways[:24]]
    return {"count": len(got.ways), "complete": got.complete, "tried": got.tried, "seconds": got.seconds, "ways": shown}


def meet(text: str, seconds: float) -> dict:
    from dataclasses import replace

    from . import draw
    from .dissect import alike, edge_to_edge
    from .lang import parse, spell
    from .measure import stars
    from .patch import grow

    d = parse(text)
    got = edge_to_edge(d, seconds=seconds, most=200)
    out = []
    for rules, n in alike(d, got.found)[:24]:
        e = replace(d, rules=rules)
        p = grow(e, 7, 1500)
        out.append({"rules": {t: [spell(k) for k in ks] for t, ks in rules.items()}, "same": n, "stars": stars(p)["kinds"], "svg": draw.uri(draw.svg(p, px=220, aspect=1.35, zoom=1.5))})
    return {"count": len(got.found), "total": got.total, "tried": got.tried, "complete": got.complete, "ways": out}


def period(tiles: list, upto: int) -> dict:
    from .wang import largest_square
    from .wang import period as ask

    side, stuck = largest_square([tuple(t) for t in tiles], 10)
    rows = []
    for p in range(1, upto + 1):
        a = ask([tuple(t) for t in tiles], p)
        rows.append([p, a])
        if a is not False:
            break
    return {"rows": rows, "side": side, "stuck": stuck}


def main():
    job = json.load(sys.stdin)
    json.dump({"find": find, "meet": meet, "period": period}[job["job"]](**job["args"]), sys.stdout)


if __name__ == "__main__":
    main()
