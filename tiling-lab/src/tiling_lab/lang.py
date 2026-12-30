"""The little language every tiling in the space is written in.

Five kinds, told apart by one line each:

    inflate 2            a substitution: ``tile`` lines and a ``rule`` for each
    lattice (1,0) (0,1)  a periodic tiling: ``tile`` lines and one ``place`` block
    grid 5               the dual of an n-fold multigrid, with ``offsets``
    wang                 square tiles, each ``tile`` its colours: right top left bottom
    spectre              the spectre hierarchy, with ``edges a b``

A point is ``(x, y)`` or a complex number. Numbers may use ``phi``, ``pi``, ``i``,
``sqrt(x)`` and ``e(d)``, the unit vector at ``d`` degrees. A placed tile is

    NAME at POINT turn DEGREES flip

flipped first (across the x axis), then turned, then moved. ``#`` starts a comment.
``seam NAME: 2`` leaves the tile's second edge undrawn, so two halves look like one tile.
"""

from __future__ import annotations

import ast
import cmath
import math
import re
from dataclasses import dataclass, field

import numpy as np

PHI = (1 + 5**0.5) / 2
NAMES = {"phi": PHI, "pi": math.pi, "i": 1j, "tau": 2 * math.pi}


class Wrong(ValueError):
    """What is wrong with a text, said for a person, with its line."""


def _root(x):
    r = cmath.sqrt(x)
    return r.real if abs(r.imag) < 1e-15 else r


def _unit(d):
    # Exact at the multiples of 90, so squares stay square.
    d = float(d) % 360
    if d % 90 == 0:
        return [1 + 0j, 1j, -1 + 0j, -1j][int(d // 90)]
    return cmath.exp(1j * math.radians(d))


CALLS = {"sqrt": _root, "e": _unit}


def _ev(n):
    if isinstance(n, ast.Constant) and type(n.value) in (int, float):
        return n.value
    if isinstance(n, ast.Name) and n.id in NAMES:
        return NAMES[n.id]
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
        v = _ev(n.operand)
        return -v if isinstance(n.op, ast.USub) else v
    if isinstance(n, ast.BinOp):
        a, b = _ev(n.left), _ev(n.right)
        if isinstance(a, tuple) or isinstance(b, tuple):
            raise Wrong("a point (x, y) cannot be added or multiplied; write x + i*y")
        if isinstance(n.op, ast.Add):
            return a + b
        if isinstance(n.op, ast.Sub):
            return a - b
        if isinstance(n.op, ast.Mult):
            return a * b
        if isinstance(n.op, ast.Div):
            if b == 0:
                raise Wrong("division by zero")
            return a / b
        if isinstance(n.op, ast.Pow):
            if abs(b) > 32 or abs(a) > 1e6:
                raise Wrong("that power is too large")
            return a**b
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in CALLS:
        if len(n.args) != 1:
            raise Wrong(f"{n.func.id}() takes one number")
        return CALLS[n.func.id](_ev(n.args[0]))
    if isinstance(n, ast.Tuple):
        return tuple(_ev(x) for x in n.elts)
    if isinstance(n, ast.Name):
        raise Wrong(f"unknown name {n.id!r}; known are phi, pi, i, sqrt(), e()")
    raise Wrong("only numbers, + - * / **, phi, pi, i, sqrt() and e() here")


def value(text: str):
    text = text.strip()
    if len(text) > 4000:
        raise Wrong("too long")
    try:
        tree = ast.parse(text, mode="eval")
    except (SyntaxError, ValueError, RecursionError):
        raise Wrong(f"cannot read {text[:60]!r}") from None
    try:
        return _ev(tree.body)
    except (OverflowError, ArithmeticError):
        raise Wrong(f"cannot compute {text[:60]!r}") from None


def as_point(v) -> complex:
    if isinstance(v, tuple):
        if len(v) != 2 or any(isinstance(x, tuple) for x in v):
            raise Wrong("a point has two coordinates")
        v = v[0] + 1j * v[1]
    z = complex(v)
    if not (math.isfinite(z.real) and math.isfinite(z.imag)) or abs(z) > 1e6:
        raise Wrong("that point is out of range")
    return z


def points(text: str) -> list[complex]:
    v = value(text)
    if isinstance(v, tuple) and (len(v) != 2 or any(isinstance(x, tuple) for x in v)):
        return [as_point(x) for x in v]
    return [as_point(v)]


def real(text: str) -> float:
    v = value(text)
    if isinstance(v, tuple) or abs(complex(v).imag) > 1e-12:
        raise Wrong(f"{text.strip()!r} should be a real number")
    return float(complex(v).real)


@dataclass
class Tile:
    name: str
    pts: np.ndarray  # corners, counterclockwise
    line: int = 0
    seams: tuple[int, ...] = ()  # edges not drawn, edge i running from corner i
    backwards: bool = False  # written clockwise

    @property
    def area(self) -> float:
        z = self.pts
        return float((np.conj(z) * np.roll(z, -1)).imag.sum() / 2)


@dataclass
class Placed:
    tile: str
    at: complex
    turn: float = 0.0
    flip: bool = False
    line: int = 0


@dataclass
class Definition:
    kind: str
    name: str
    text: str
    tiles: dict[str, Tile] = field(default_factory=dict)
    rules: dict[str, list[Placed]] = field(default_factory=dict)
    rule_lines: dict[str, int] = field(default_factory=dict)
    inflate: complex = 1.0
    inflate_text: str = ""
    lattice: tuple[complex, complex] | None = None
    cell: list[Placed] = field(default_factory=list)
    order: int = 5
    offsets: list[float] = field(default_factory=list)
    wang: list[tuple[str, tuple[str, str, str, str]]] = field(default_factory=list)
    edges: tuple[float, float] = (1.0, 1.0)
    start: str = ""


NAME = r"[A-Za-z][A-Za-z0-9_']*"
PLACED = re.compile(rf"^({NAME})\s+at\s+(.+?)(?:\s+turn\s+(.+?))?(\s+flip)?$")
METAS = ("Gamma", "Delta", "Theta", "Lambda", "Xi", "Pi", "Sigma", "Phi", "Psi")


def placed(line: str, no: int = 0) -> Placed:
    m = PLACED.match(line.strip())
    if not m:
        raise Wrong(f"{line.strip()[:50]!r}: write NAME at POINT turn DEGREES flip")
    at = points(m[2])
    if len(at) != 1:
        raise Wrong("one point after 'at'")
    return Placed(m[1], at[0], real(m[3]) if m[3] else 0.0, bool(m[4]), no)


def parse(text: str) -> Definition:
    """The definition in ``text``. Raises Wrong with the line that is off."""
    if len(text) > 60000:
        raise Wrong("this text is too long")
    d = Definition(kind="", name="Untitled", text=text)
    block: list[Placed] | None = None
    raw_tiles: list[tuple[int, str, str]] = []
    raw_seams: list[tuple[int, str, list[int]]] = []
    no = 0

    def kind(k):
        if d.kind and d.kind != k:
            raise Wrong(f"this is already a {d.kind} tiling; it cannot also be {k}")
        d.kind = k

    try:
        for no, full in enumerate(text.splitlines(), 1):
            line = full.split("#", 1)[0].strip()
            if not line:
                continue
            word, _, rest = line.partition(" ")
            word, rest = word.rstrip(":"), rest.strip()
            if word == "name":
                d.name = rest or "Untitled"
            elif word == "inflate":
                kind("substitution")
                z = as_point(value(rest))
                d.inflate, d.inflate_text = (z.real if abs(z.imag) < 1e-15 else z), rest
                if abs(z) <= 1.0001:
                    raise Wrong("an inflation is larger than 1")
            elif word == "tile":
                name, colon, body = rest.partition(":")
                if not colon:
                    raise Wrong("write: tile NAME: corners")
                raw_tiles.append((no, name.strip(), body.strip()))
                block = None
            elif word == "seam":
                name, _, body = rest.partition(":")
                raw_seams.append((no, name.strip(), [int(real(x)) for x in body.replace(",", " ").split()]))
            elif word == "rule":
                name = rest.rstrip(":").strip()
                if name in d.rules:
                    raise Wrong(f"a second rule for {name}")
                block = d.rules.setdefault(name, [])
                d.rule_lines[name] = no
            elif word == "place":
                block = d.cell
            elif word == "lattice":
                kind("periodic")
                v = points(re.sub(r"\)\s+\(", "), (", rest))
                if len(v) != 2 or abs((v[0].conjugate() * v[1]).imag) < 1e-9:
                    raise Wrong("a lattice has two independent vectors")
                d.lattice = (v[0], v[1])
            elif word == "grid":
                kind("grid")
                d.order = int(real(rest))
                if not 3 <= d.order <= 24:
                    raise Wrong("grid takes 3 to 24 directions")
            elif word == "offsets":
                d.offsets = [real(x) for x in rest.replace(",", " ").split()]
            elif word == "wang":
                kind("wang")
            elif word == "spectre":
                kind("spectre")
            elif word == "edges":
                ab = [real(x) for x in rest.replace(",", " ").split()]
                if len(ab) != 2 or min(ab) < 0 or max(ab) <= 0 or max(ab) > 100:
                    raise Wrong("edges takes two lengths, not both zero")
                d.edges = (ab[0], ab[1])
            elif word == "start":
                d.start = rest
            elif block is not None and re.match(rf"^{NAME}\s+at\s", line):
                block.append(placed(line, no))
            else:
                raise Wrong(f"{word!r} is not a word here")
        if not d.kind:
            raise Wrong("say what it is: inflate, lattice, grid, wang or spectre")
        for no, name, body in raw_tiles:
            if d.kind == "wang":
                c = tuple(body.replace(",", " ").split())
                if len(c) != 4:
                    raise Wrong(f"wang tile {name} takes four colours: right top left bottom")
                d.wang.append((name, c))
                continue
            if not re.fullmatch(NAME, name):
                raise Wrong(f"{name!r}: a tile name starts with a letter")
            if name in d.tiles:
                raise Wrong(f"a second tile {name}")
            d.tiles[name] = _tile(name, points(body), no)
        for no, name, edges in raw_seams:
            t = d.tiles.get(name)
            if t is None or not edges or not all(1 <= k <= len(t.pts) for k in edges):
                raise Wrong("write: seam NAME: the number of one of its edges")
            n = len(t.pts)
            t.seams = tuple((n - 1 - k) % n if t.backwards else k - 1 for k in edges)
        no = 0
        _check(d)
    except Wrong as e:
        raise Wrong(f"line {no}: {e}" if no else str(e)) from None
    return d


def _tile(name, pts, no) -> Tile:
    from shapely.geometry import Polygon

    z = np.array(pts, complex)
    if len(z) < 3 or len(z) > 64:
        raise Wrong(f"tile {name} needs 3 to 64 corners")
    poly = Polygon([(p.real, p.imag) for p in z])
    if not poly.is_valid or poly.area < 1e-9:
        raise Wrong(f"tile {name} crosses itself or has no area")
    t = Tile(name, z, no)
    if t.area < 0:
        t.pts = z[::-1].copy()
        t.backwards = True
    return t


def _check(d: Definition):
    if d.kind == "substitution":
        if not d.tiles:
            raise Wrong("no tiles yet: write tile NAME: corners")
        for name, kids in d.rules.items():
            if name not in d.tiles:
                raise Wrong(f"line {d.rule_lines[name]}: a rule for {name}, which is not a tile")
            for k in kids:
                if k.tile not in d.tiles:
                    raise Wrong(f"line {k.line}: {k.tile} is not a tile")
        d.start = d.start or next(iter(d.tiles))
        if d.start not in d.tiles:
            raise Wrong(f"start {d.start}: no such tile")
    elif d.kind == "periodic":
        if not d.cell:
            raise Wrong("a periodic tiling needs a place block")
        for k in d.cell:
            if k.tile not in d.tiles:
                raise Wrong(f"line {k.line}: {k.tile} is not a tile")
    elif d.kind == "grid":
        d.offsets = d.offsets or [1 / d.order] * d.order
        if len(d.offsets) != d.order:
            raise Wrong(f"grid {d.order} takes {d.order} offsets, there are {len(d.offsets)}")
    elif d.kind == "wang":
        if not d.wang:
            raise Wrong("no tiles yet: write tile 1: right top left bottom")
        if len(d.wang) > 120:
            raise Wrong("at most 120 wang tiles")
        if len({n for n, _ in d.wang}) != len(d.wang):
            raise Wrong("two wang tiles share a name")
    elif d.kind == "spectre":
        d.start = d.start or "Delta"
        if d.start not in METAS:
            raise Wrong("start with one of " + ", ".join(METAS))


# --- Writing it back -------------------------------------------------------------------------

_SURDS = ((1.0, ""), (3**0.5, "sqrt(3)"), (2**0.5, "sqrt(2)"), (PHI, "phi"), (5**0.5, "sqrt(5)"))


def number(x: float) -> str:
    """``x`` spelled the short exact way when there is one, else in decimals."""
    if abs(x) < 1e-9:
        return "0"
    if abs(x - round(x)) < 1e-9:
        return str(round(x))
    half = 2 * math.log(abs(x)) / math.log(PHI)
    if abs(half - round(half)) < 1e-9 and round(half) % 2 and abs(half) < 20:
        return f"{'-' if x < 0 else ''}phi**({round(half)}/2)"
    for s, w in _SURDS:
        for den in (1, 2, 3, 4, 5, 6, 10):
            q = x / s * den
            if abs(q - round(q)) < 1e-8 and abs(round(q)) < 200:
                n = round(q)
                top = f"{n}" if not w else (w if n == 1 else f"-{w}" if n == -1 else f"{n}*{w}")
                return top if den == 1 else f"{top}/{den}"
    for s, w in _SURDS[1:]:
        for den in (1, 2, 4, 5):
            for b in range(-12, 13):
                a = x * den - b * s
                if b and abs(a - round(a)) < 1e-8 and abs(round(a)) < 100:
                    a = round(a)
                    bs = w if abs(b) == 1 else f"{abs(b)}*{w}"
                    top = f"{a} {'+' if b > 0 else '-'} {bs}"
                    return top if den == 1 else f"({top})/{den}"
    return f"{x:.10f}".rstrip("0").rstrip(".")


def point(z: complex) -> str:
    x, y = number(z.real), number(z.imag)
    if len(x) > 11 or len(y) > 11:  # neither coordinate is short: try length and direction
        r, d = abs(z), math.degrees(cmath.phase(z))
        rs, ds = number(r), number(d)
        if len(rs) <= 10 and len(ds) <= 6:
            rs = f"({rs})" if " " in rs and not rs.startswith("(") else rs
            return f"e({ds})" if rs == "1" else f"{rs}*e({ds})"
    return f"({x}, {y})"


def spell(p: Placed) -> str:
    t = p.turn % 360
    if min(t, 360 - t) < 1e-7:
        t = 0
    out = f"{p.tile} at {point(p.at)}"
    if t:
        out += f" turn {number(t)}"
    return out + (" flip" if p.flip else "")


def with_rule(text: str, tile: str, kids: list[Placed]) -> str:
    """``text`` with the rule for ``tile`` replaced, or added at the end. The rest stays as written."""
    lines, out, i = text.splitlines(), [], 0
    fresh = [f"rule {tile}:"] + ["  " + spell(k) for k in kids]
    done = False
    while i < len(lines):
        bare = lines[i].split("#", 1)[0].strip()
        if re.fullmatch(rf"rule\s+{re.escape(tile)}\s*:?", bare):
            i += 1
            while i < len(lines) and re.match(rf"^{NAME}\s+at\s", lines[i].split("#", 1)[0].strip()):
                i += 1
            if not done:
                out += fresh
                done = True
            continue
        out.append(lines[i])
        i += 1
    if not done:
        while out and not out[-1].strip():
            out.pop()
        out += [""] + fresh
    return "\n".join(out).rstrip() + "\n"


def with_name(text: str, name: str) -> str:
    name = " ".join(name.replace("#", " ").split())[:80] or "Untitled"
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if re.match(r"^\s*name(\s|$)", line):
            lines[i] = f"name {name}"
            return "\n".join(lines) + "\n"
    return "\n".join([f"name {name}", *lines]) + "\n"
