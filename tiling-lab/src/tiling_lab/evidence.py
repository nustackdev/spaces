"""What the experiments say to a question.

A question may have a test, written with the names of :data:`FACTS`. ``if A then B`` asks only those
experiments where A holds.
"""

from __future__ import annotations

import ast
import operator

from .lang import Wrong


__all__ = ["FACTS", "weigh"]


#: What an experiment has measured, by the name a test calls it.
FACTS = {
    "kind": "substitution, periodic, grid, wang or spectre",
    "inflation": "the factor",
    "growth": "tiles per step, the leading eigenvalue",
    "degree": "of the inflation as an algebraic number",
    "second": "size of its largest other root",
    "pisot": "yes or no",
    "unimodular": "yes or no",
    "primitive": "yes or no",
    "valid": "every rule is an exact dissection",
    "prototiles": "how many",
    "vertex_stars": "kinds of surrounded corner",
    "edge_to_edge": "yes or no",
    "orientations": "directions seen",
    "mirrored": "both hands appear",
    "finite": "neighbour pairs close up, so local complexity is finite up to rotation; no means they had not by 2,000",
    "neighbours": "how many pairs",
    "stars_settled": "corner kinds stood still at the last step",
    "ways_settled": "directions stood still",
    "rotation": "order of the diffraction",
    "drawn": "tiles measured",
}

_COMPARE = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}


def _value(node: ast.AST, facts: dict) -> object:
    """What a part of a test is for these facts. ``LookupError`` for a fact that they don't have."""
    if isinstance(node, ast.Constant) and type(node.value) in (int, float, str, bool):
        return node.value
    if isinstance(node, ast.Name):
        if node.id not in FACTS:
            raise Wrong(f"{node.id!r} is not measured; there is {', '.join(FACTS)}")
        if facts.get(node.id) is None:
            raise LookupError(node.id)
        return facts[node.id]
    if isinstance(node, ast.BoolOp):
        values = [_value(one, facts) for one in node.values]
        return all(values) if isinstance(node.op, ast.And) else any(values)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return not _value(node.operand, facts)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_value(node.operand, facts)
    if isinstance(node, ast.Compare):
        if not all(type(op) in _COMPARE for op in node.ops):
            raise Wrong("compare with == != < <= > >=")
        values = [_value(one, facts) for one in (node.left, *node.comparators)]
        pairs = zip(node.ops, values, values[1:])
        return all(_COMPARE[type(op)](left, right) for op, left, right in pairs)
    raise Wrong("use the measured names with and, or, not and comparisons")


def _holds(test: str, facts: dict) -> bool | None:
    """Whether the test holds, None when a fact it needs is not there."""
    try:
        return bool(_value(ast.parse(test, mode="eval").body, facts))
    except LookupError:
        return None
    except SyntaxError:
        raise Wrong("that test does not read as an expression") from None
    except TypeError:
        raise Wrong("that compares a number with a word") from None


def _halves(test: str) -> tuple[str, str]:
    """``if A then B`` as A and B, and any other test as ``True`` and itself."""
    if test.startswith("if ") and " then " in test:
        given, then = test[3:].split(" then ", 1)
        return given.strip(), then.strip()
    return "True", test


def weigh(test: str, experiments: dict[str, dict]) -> dict[str, str]:
    """How a question stands: a tone and a label for a pill, and which experiments speak for it or against it."""
    if not test.strip():
        return {"tone": "neutral", "label": "no test", "detail": ""}
    given, then = _halves(test.strip())
    said: dict[bool | None, list[str]] = {True: [], False: [], None: []}
    try:
        for one in experiments.values():
            asked = _holds(given, one["facts"])
            said[_holds(then, one["facts"]) if asked else None].append(one["name"])
    except Wrong as error:
        return {"tone": "warn", "label": "test does not read", "detail": str(error)}
    against, for_ = (", ".join(dict.fromkeys(said[holds])) for holds in (False, True))
    if against:
        tone, label = "danger", f"broken by {len(said[False])}"
    elif for_:
        tone, label = "ok", f"holds in {len(said[True])}"
    else:
        tone, label = "neutral", "nothing bears on it"
    detail = [f"Against: {against}."] * bool(against) + [f"For: {for_}."] * bool(for_)
    return {"tone": tone, "label": label, "detail": " ".join(detail)}
