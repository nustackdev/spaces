# tilings-space

A [nuspace](https://nustack.dev) for the mathematics of tilings. Define tiles and rules, grow patches, measure
them, find every rule that fits, and keep your experiments next to your open questions.

![The tilings page](docs/tilings.png)

## Start

Needs Python 3.10 or newer.

    pip install "git+https://github.com/nustackdev/spaces#subdirectory=tilings"
    tilings-space my-tilings        # makes the space and builds the pages in it
    nuspace run my-tilings

`tilings-space` also takes a space you already have, running or not, as long as this package is installed in the
environment that space runs in. It leaves your Home, your own pages and everything you kept alone, and running it
again only adds what is missing and updates the programs.

| Option | Does |
| --- | --- |
| `--empty` | leaves out the first experiments, questions and notes |
| `--arrange` | puts the cells back in their first order |
| `--remeasure` | measures every kept experiment again, after an update |

## What is in it

| Page | For |
| --- | --- |
| tilings | what is on the bench, the way to the other pages, latest experiments, open questions |
| symmetry | the seventeen wallpaper groups, live, with a motif you draw |
| substitution | twelve known substitutions, grown and measured |
| aperiodic | the spectre through hats and turtles, Wang tiles, a test for small periods |
| projection | de Bruijn multigrids, phasons, diffraction side by side |
| workbench | your own tilings: write, grow, measure, search for rules, keep, ask |

A tiling is a few lines of text:

    name Chair
    inflate 2
    tile L: (0,0), (2,0), (2,1), (1,1), (1,2), (0,2)
    rule L:
      L at (0,0)
      L at (1,1)
      L at (4,0) turn 90
      L at (0,4) turn 270

Leave the rule out and the workbench can search for every one there is.

![The workbench](docs/workbench.png)

## What is exact and what is not

- Substitution matrices, polynomials and their factors are exact. Their roots are compared in floating point.
- Spectre positions are exact integers in the twelfth roots of unity. All other positions are floats, matched to 1e-4.
- A search that says "exactly" ran to its end. One that stopped early says so.
- Neighbour pairs that close up show finite local complexity up to rotation, within that matching. Pairs that do not close by 2,000 prove nothing.
- "Edge to edge" is checked on patches up to step 7. A set of rules that passes is a candidate.
- Wang periods are decided exactly for each height tried. Diffraction and its symmetry are read off a finite patch.

## Work on it

From this folder:

    pip install -e ".[test]"
    pytest

`src/tilinglab/`: `lang.py` the language, `patch.py` growing, `dissect.py` the rule searches, `measure.py` algebra,
corners, neighbour pairs and diffraction, `wallpaper.py` the groups, `wang.py` the solver and period test, `atlas.py`
the known tilings, `cells/` one file a cell, `plan.py` which cell goes where, `build.py` the command. To add a tiling
to the atlas, add an `Entry`. Reopen a page after editing its code.

## Licence and sources

Apache 2.0, © 2026 Gor Arakelyan. The spectre rules are adapted from Craig S. Kaplan's
[spectre.js](https://cs.uwaterloo.ca/~csk/spectre/), BSD 3-Clause, see `NOTICE` and `licenses/`. nuspace, which this
runs on, is AGPL 3.0 or later.

The Jeandel-Rao tiles are as listed by Labbé ([arXiv 1808.07768](https://arxiv.org/abs/1808.07768)), the Kari-Culik
tiles as drawn by Siefken ([arXiv 1410.1572](https://arxiv.org/abs/1410.1572)).
