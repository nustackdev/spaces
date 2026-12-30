"""What is known, as definitions that grow. Each entry is text in the space's own language."""

from __future__ import annotations

from dataclasses import dataclass

_L = "(1+sqrt(13))/2"


@dataclass(frozen=True)
class Entry:
    key: str
    name: str
    by: str  # who, when
    note: str
    text: str
    depth: int
    shelf: str = "substitution"


PENROSE_KD = """name Penrose kites and darts
# K is half a kite, D half a dart. The seams hide the cut.
inflate phi
tile K: 0, phi, phi*e(36)
tile D: 0, phi, e(36)
seam K: 3
seam D: 2
rule K:
  D at phi*e(36) turn 216
  K at (phi**2, 0) turn 180 flip
  K at (phi**2, 0) turn 108
rule D:
  D at phi*e(36) turn 216
  K at (phi**2, 0) turn 180 flip
start K
"""

PENROSE_RHOMBS = """name Penrose rhombs
# A is half a thin rhomb, O half a thick one.
inflate phi
tile A: 0, 1, e(36)
tile O: 0, 1, e(108)
seam A: 2
seam O: 2
rule A:
  A at phi*e(36) turn 252
  O at 1 turn 72
rule O:
  O at e(72) turn 144
  O at 1/phi turn 108 flip
  A at e(72) turn 288 flip
start O
"""

AMMANN_BEENKER = """name Ammann-Beenker
# S is half a square; its seam is the diagonal.
inflate 1+sqrt(2)
tile R: 0, 1, 1+e(45), e(45)
tile S: 0, 1, i
seam S: 2
rule R:
  R at (0, 0)
  S at (1 + sqrt(2)/2, sqrt(2)/2) turn 225
  S at (1 + sqrt(2), 1) flip
  R at (1 + sqrt(2), 0) turn 90
  S at (1 + sqrt(2)/2, sqrt(2)/2) turn 180 flip
  R at (1 + sqrt(2), 1)
  S at (1 + sqrt(2), 1) turn 45
rule S:
  R at (0, 0)
  S at (1 + sqrt(2)/2, sqrt(2)/2) turn 225
  S at (sqrt(2)/2, sqrt(2)/2) turn 135
  S at (sqrt(2)/2, sqrt(2)/2) turn 90 flip
  R at (sqrt(2)/2, sqrt(2)/2) turn 90
start R
"""

CHAIR = """name Chair
inflate 2
tile L: (0,0), (2,0), (2,1), (1,1), (1,2), (0,2)
rule L:
  L at (0,0)
  L at (1,1)
  L at (4,0) turn 90
  L at (0,4) turn 270
"""

SPHINX = """name Sphinx
inflate 2
tile S: 0, 3, 2+e(60), 1+e(60), 2*e(60)
rule S:
  S at (3, 0) turn 180 flip
  S at (6, 0) turn 180 flip
  S at (2, sqrt(3)) flip
  S at (2, 2*sqrt(3)) turn 240
"""

PINWHEEL = """name Pinwheel
inflate sqrt(5)
tile T: 0, 2, i
rule T:
  T at (sqrt(5)/5, 2*sqrt(5)/5) turn 333.43494882292201 flip
  T at (2*sqrt(5)/5, 4*sqrt(5)/5) turn 243.43494882292201 flip
  T at (6*sqrt(5)/5, 2*sqrt(5)/5) turn 333.43494882292201 flip
  T at (6*sqrt(5)/5, 2*sqrt(5)/5) turn 153.43494882292201
  T at (sqrt(5)/5, 2*sqrt(5)/5) turn 333.43494882292201
"""

HALF_HEX = """name Half-hex
inflate 2
tile H: 0, 2, 1+e(60), e(60)
rule H:
  H at (1, sqrt(3)) turn 240
  H at (1, 0)
  H at (4, 0) turn 120
  H at (3, sqrt(3)) turn 180
"""

TABLE = """name Table
inflate 2
tile D: 0, 2, 2+i, i
rule D:
  D at (0, 2) turn 270
  D at (1, 0)
  D at (1, 1)
  D at (3, 2) turn 270
"""

EQUITHIRDS = """name Equithirds
inflate sqrt(3)
tile E: 0, 1, e(60)
tile I: 0, sqrt(3), e(30)
rule E:
  I at (0, 0)
  I at (sqrt(3)/2, 3/2) turn 240
  I at (sqrt(3), 0) turn 120
rule I:
  I at (3/2, sqrt(3)/2) turn 210
  E at (1, 0)
  I at (3, 0) turn 150
start I
"""

BEE = """name Golden bee
# The larger bee is the smaller one scaled by the square root of the golden ratio.
inflate sqrt(phi)
tile B: 0, phi**3, phi**3+i*phi**(3/2), phi**2+i*phi**(3/2), phi**2+i*phi**(5/2), i*phi**(5/2)
tile S: 0, phi**(5/2), phi**(5/2)+i*phi, phi**(3/2)+i*phi, phi**(3/2)+i*phi**2, i*phi**2
rule B:
  B at (0, phi**3) turn 270
  S at (phi**(7/2), 0) turn 180 flip
rule S:
  B at (0, 0)
"""

FIBONACCI = """name Fibonacci square
# The product of the Fibonacci chain a -> ab, b -> a with itself.
inflate phi
tile L: 0, phi, phi+i*phi, i*phi
tile H: 0, phi, phi+i, i
tile V: 0, 1, 1+i*phi, i*phi
tile S: 0, 1, 1+i, i
rule L:
  L at (0, 0)
  V at (phi, 0)
  H at (0, phi)
  S at (phi, phi)
rule H:
  L at (0, 0)
  V at (phi, 0)
rule V:
  L at (0, 0)
  H at (0, phi)
rule S:
  L at (0, 0)
"""


def _product(name: str, comment: str, turned: bool) -> str:
    """a -> abbb, b -> a in both directions; ``turned`` runs the bottom row of a wide supertile the other way."""
    kind = {("a", "a"): "Q", ("a", "b"): "H", ("b", "a"): "V", ("b", "b"): "U"}
    grow = {"a": "abbb", "b": "a"}

    def at(a, b):
        return " + ".join(([_L] if a else []) + ([str(b)] if b else [])) or "0"

    out = [f"name {name}", f"# {comment}", f"inflate {_L}", f"tile Q: 0, {_L}, {_L}+i*{_L}, i*{_L}",
           f"tile H: 0, {_L}, {_L}+i, i", f"tile V: 0, 1, 1+i*{_L}, i*{_L}", "tile U: 0, 1, 1+i, i"]
    for (x, y), n in kind.items():
        out.append(f"rule {n}:")
        ya = yb = 0
        for row, cy in enumerate(grow[y]):
            xa = xb = 0
            word = grow[x][::-1] if turned and row == 0 else grow[x]
            for cx in word:
                out.append(f"  {kind[cx, cy]} at ({at(xa, xb)}, {at(ya, yb)})")
                xa, xb = xa + (cx == "a"), xb + (cx == "b")
            ya, yb = ya + (cy == "a"), yb + (cy == "b")
    return "\n".join(out) + "\n"


PLAIN = _product("Non-Pisot product", "The product of a -> abbb, b -> a with itself.", False)
SHEARED = _product("Non-Pisot, one row reversed", "As the product, but the bottom row of each wide supertile runs backwards.", True)

JEANDEL_RAO = "name Jeandel-Rao\nwang\n" + "".join(
    f"tile {i}: {r} {t} {l} {b}\n" for i, (r, t, l, b) in enumerate(
        [(2, 4, 2, 1), (2, 2, 2, 0), (1, 1, 3, 1), (1, 2, 3, 2), (3, 1, 3, 3), (0, 1, 3, 1), (0, 0, 0, 1),
         (3, 1, 0, 2), (0, 2, 1, 2), (1, 2, 1, 4), (3, 3, 1, 2)]))

# right, top, left, bottom. Thirds carry the first six, whole carries the rest; z is the marked zero.
KARI_CULIK_TILES = [
    ("1/3", "0", "0/3", "1"), ("2/3", "0", "1/3", "1"), ("0/3", "1", "2/3", "1"),
    ("2/3", "0", "0/3", "2"), ("0/3", "1", "1/3", "2"), ("1/3", "1", "2/3", "2"),
    ("-1", "z", "-1", "0"), ("0", "z", "0", "0"), ("-1", "1", "0", "0"), ("0", "1", "-1", "1"),
    ("-1", "2", "-1", "1"), ("0", "2", "0", "1"), ("-1", "1", "0", "z"),
]
KARI_CULIK = "name Kari-Culik\n# Upwards a row is divided by 3 or doubled. z is a zero that remembers which.\nwang\n" + "".join(
    f"tile {i}: {' '.join(t)}\n" for i, t in enumerate(KARI_CULIK_TILES, 1))

SPECTRE = "name Spectre\nspectre\nedges 1 1\nstart Delta\n"
HAT = "name Hats and turtles\n# The spectre tiling with its two edge lengths pulled apart.\nspectre\nedges 1 sqrt(3)\nstart Delta\n"
EIGHTFOLD = "name Eightfold grid\ngrid 4\noffsets 0.5 0.5 0.5 0.5\n"
PENTAGRID = "name Pentagrid\ngrid 5\noffsets 0.31 -0.17 0.23 0.05 -0.42\n"
SNUB = """name Snub square
# The Archimedean tiling 3.3.4.3.4.
lattice (sqrt(2+sqrt(3)), 0) (0, sqrt(2+sqrt(3)))
tile S: 0, 1, 1+i, i
tile T: 0, 1, e(60)
place:
  S at 0 turn 15
  S at e(15)+e(45) turn 75
  T at i*sqrt(2+sqrt(3)) turn 315
  T at e(15)+e(45) turn 15
  T at e(15) turn 45
  T at e(15)+i*sqrt(2+sqrt(3)) turn 345
"""

ENTRIES = [
    Entry("penrose-kd", "Penrose kites and darts", "Penrose, 1974",
          "P2. Matching rules force it, and it forces a fivefold order that no lattice allows. Seven vertex stars.", PENROSE_KD, 8),
    Entry("penrose-rhombs", "Penrose rhombs", "Penrose; de Bruijn, 1981",
          "P3, locally equivalent to kites and darts. De Bruijn showed it is also the dual of a pentagrid.", PENROSE_RHOMBS, 8),
    Entry("ammann-beenker", "Ammann-Beenker", "Ammann, 1977; Beenker, 1982",
          "The eightfold relative of Penrose, inflated by the silver mean. A cut and project tiling from the integer lattice in four dimensions.", AMMANN_BEENKER, 4),
    Entry("chair", "Chair", "folklore",
          "A rep-tile whose tiling is limit-periodic: a union of ever sparser lattices, so its spectrum is pure point.", CHAIR, 5),
    Entry("sphinx", "Sphinx", "rep-tile of order 4",
          "A hexiamond that needs its mirror image. At inflation 2 there is one dissection. From 3 on there are several, and mixing them gives entropy.", SPHINX, 5),
    Entry("pinwheel", "Pinwheel", "Conway; Radin, 1994",
          "The tiles turn by an irrational multiple of a full turn, so they point in infinitely many directions and local complexity is infinite up to translation.", PINWHEEL, 5),
    Entry("half-hex", "Half-hex", "folklore",
          "The simplest limit-periodic tiling on the triangular lattice, and the skeleton under the Taylor-Socolar tile.", HALF_HEX, 5),
    Entry("table", "Table", "Robinson, 1999",
          "Dominoes on the square lattice. Robinson showed that, unlike the chair, its dynamical spectrum is not pure point.", TABLE, 5),
    Entry("equithirds", "Equithirds", "Kalahurka",
          "An equilateral and an isosceles triangle of equal area. The inflation is the square root of 3.", EQUITHIRDS, 6),
    Entry("golden-bee", "Golden bee", "Ammann; Scherer",
          "One L cut into two smaller copies of itself, at two scales whose ratio is the square root of the golden mean.", BEE, 13),
    Entry("fibonacci", "Fibonacci square", "product construction",
          "The Fibonacci chain times itself. The simplest quasiperiodic tiling with Pisot inflation and fourfold order.", FIBONACCI, 7),
    Entry("non-pisot", "Non-Pisot product", "after Frank and Robinson, 2008",
          "The other root of x² − x − 3 is larger than 1. As a plain product it still has finite local complexity. Reverse one row and that is lost.", PLAIN, 4),
    Entry("spectre", "Spectre", "Smith, Myers, Kaplan, Goodman-Strauss, 2023",
          "One tile, no reflections, no period.", SPECTRE, 3, "aperiodic"),
    Entry("hat", "Hats and turtles", "Smith, Myers, Kaplan, Goodman-Strauss, 2023",
          "The same tiling as the spectre's with its edges stretched.", HAT, 3, "aperiodic"),
    Entry("jeandel-rao", "Jeandel-Rao", "Jeandel and Rao, 2015",
          "Eleven Wang tiles in four colours. No smaller set is aperiodic.", JEANDEL_RAO, 6, "aperiodic"),
    Entry("kari-culik", "Kari-Culik", "Kari; Culik, 1996",
          "Thirteen Wang tiles that carry out multiplication by 2 and by 1/3, which never cycles.", KARI_CULIK, 6, "aperiodic"),
    Entry("pentagrid", "Pentagrid", "de Bruijn, 1981", "Five families of parallel lines, dualised.", PENTAGRID, 6, "projection"),
    Entry("eightfold", "Eightfold grid", "after de Bruijn", "Four families of lines, dualised to squares and rhombs.", EIGHTFOLD, 7, "projection"),
    Entry("snub", "Snub square", "Kepler, 1619", "A periodic one, to have something to compare with.", SNUB, 6, "periodic"),
]
BY_KEY = {e.key: e for e in ENTRIES}


def shelf(name: str) -> list[Entry]:
    return [e for e in ENTRIES if e.shelf == name]
