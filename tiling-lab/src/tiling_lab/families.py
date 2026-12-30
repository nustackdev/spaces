"""Whole families of tilings: a few numbers in, the text of one of them out."""

from __future__ import annotations

import math

from .lang import number


__all__ = ["grid_text", "spectre_text"]


def spectre_text(angle: float) -> str:
    """The spectre tiling with its two edge lengths at ``angle``, from 0 to 90. At 45 they are equal."""
    t = math.radians(float(angle))
    a, b = math.cos(t), math.sin(t)
    k = min(x for x in (a, b) if x > 1e-9)
    a, b = a / k, b / k
    if abs(a - b) < 1e-9:
        name = "Spectre"
    elif abs(max(a, b) - 3**0.5) < 1e-3:
        name = "Hats and turtles"
    else:
        name = "Between spectre and hat"

    def edge(x: float) -> str:
        exact = 3**0.5 if abs(x - 3**0.5) < 1e-3 else 0.0 if x < 1e-9 else round(x, 6)
        return number(exact).replace(" ", "")

    about = "# The spectre tiling with its two edge lengths pulled apart."
    return f"name {name}\n{about}\nspectre\nedges {edge(a)} {edge(b)}\nstart Delta\n"


def grid_text(order: int, total: float, phason: float) -> str:
    """The dual of ``order`` families of lines, whose offsets have the sum ``total``.

    ``phason`` moves the offsets along a direction that no shift of the plane makes.
    """
    n = int(order)
    step = 2 * math.pi / n if n % 2 else math.pi / n
    # A generic start, taken off its sum and off its shift, so that no three lines meet.
    raw = [math.sin(12.9898 * (j + 1)) * 0.41 for j in range(n)]
    mean = sum(raw) / n
    x = sum(r * math.cos(step * j) for j, r in enumerate(raw)) * 2 / n
    y = sum(r * math.sin(step * j) for j, r in enumerate(raw)) * 2 / n
    k = 2 if n % 2 else 3

    def offset(j: int) -> float:
        generic = raw[j] - mean - x * math.cos(step * j) - y * math.sin(step * j)
        return round(generic + total / n + phason * math.cos(k * step * j + 0.7), 9)

    offsets = [offset(j) for j in range(n - 1)]
    offsets.append(round(total - sum(offsets), 9))
    said = " ".join(f"{o:g}" if o == round(o, 4) else f"{o:.9f}" for o in offsets)
    return f"name {n}-fold grid, sum {total:g}\ngrid {n}\noffsets {said}\n"
