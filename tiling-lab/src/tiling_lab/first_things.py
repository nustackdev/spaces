"""What a new lab starts with: experiments, questions and notes. What is measured of them is not here."""

from __future__ import annotations

from . import atlas


__all__ = ["EXPERIMENTS", "NOTES", "QUESTIONS"]


ROBINSON_11 = """\
name Robinson triangles, 11 corners
inflate phi
tile A: 0, phi, phi*e(36)
tile O: 0, phi, e(36)

rule A:
  A at (0, 0) turn 36 flip
  A at (1 + phi)*e(36) turn 252
  O at (phi, 0) turn 72

rule O:
  O at phi*e(36) turn 216
  A at (1 + phi, 0) turn 180 flip
"""

PINWHEEL_TWIN = """\
name Pinwheel's twin
inflate sqrt(5)
tile T: 0, 2, i
rule T:
  T at (sqrt(5)/5, 2*sqrt(5)/5) turn 333.4349488229 flip
  T at (2*sqrt(5)/5, 4*sqrt(5)/5) turn 243.4349488229 flip
  T at (6*sqrt(5)/5, 2*sqrt(5)/5) turn 333.4349488229 flip
  T at (sqrt(5), 0) turn 153.4349488229 flip
  T at (2*sqrt(5)/5, 4*sqrt(5)/5) turn 333.4349488229 flip
"""

#: The text, the steps and a remark of each.
EXPERIMENTS = [
    (atlas.PENROSE_KD, 7, "The reference: seven corners, tenfold."),
    (ROBINSON_11, 8, "Same tiles and factor as Penrose, other labels."),
    (atlas.PINWHEEL, 5, "Four new directions at each step after the second."),
    (PINWHEEL_TWIN, 5, "The only other dissection. It never turns."),
    (atlas.PLAIN, 4, "Not Pisot, and still it settles."),
    (atlas.SHEARED, 4, "One row reversed, and it does not."),
    (atlas.BEE, 13, "Not Pisot either."),
    (atlas.CHAIR, 5, ""),
]

#: Each with its test, if it has one.
QUESTIONS = [
    (
        "Does an inflation that is not Pisot always spoil finite local complexity?",
        "if degree > 1 and not pisot then not finite",
    ),
    ("Is local complexity finite whenever the inflation is Pisot?", "if pisot then finite"),
    (
        "Four tilings by Robinson triangles stay edge to edge. Which of them are locally equivalent?",
        "",
    ),
    (
        "Pisot substitution conjecture: does an irreducible, unimodular Pisot rule always give pure point spectrum?",
        "",
    ),
]

NOTES = """\
These first experiments, questions and notes came with the lab, to show how the parts connect. Every number in them was computed by it. Delete what you do not want.

**Found while building**

- The 1, 2, √5 triangle inflated by √5 has exactly two dissections. One is the pinwheel, with 4 new directions at each step after the second. The other keeps to 4 directions for good. They differ in how two of the small triangles share a rectangle.
- The two Robinson triangles inflated by φ have 256 labelled sets of rules. 16 of them stay edge to edge for seven steps. They fall into 4 groups, with 7, 11, 15 and 15 kinds of corner. The 7 is Penrose's kites and darts.
- The factor (1+√13)/2 is not Pisot. As a plain product its neighbour pairs still close up, so local complexity is finite. Reverse one row of the rule and they had not closed by 2,000.

**To try**

- Lay the chair on the bench, pick a piece, and press *Turn in place*.
- Set the sphinx to `inflate 3` and look for every way to cut it. There are 4, the count in OEIS A279887.
"""
