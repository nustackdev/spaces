"""What a run keeps, turned into what the Blocks draw: texts, table rows, chart series.

Plain Python in, plain data out. A run comes as :func:`~.state.run_view` reads it. The ones with a
big first letter are terms, for a program to call.
"""

from __future__ import annotations

import math
import re

import nu

from .network import LAYERS


__all__ = [
    "Answer",
    "Best",
    "Choices",
    "Curves",
    "Digits",
    "Heatmaps",
    "Overlay",
    "Plan",
    "Rows",
    "Slug",
    "Summary",
    "rate",
]


#: The color of the pill for each status.
TONES = {
    "ready": "neutral",
    "starting": "info",
    "waiting": "warn",
    "training": "info",
    "stopping": "warn",
    "stopped": "neutral",
    "done": "ok",
    "down": "danger",
}

#: The learning rates that three runs are picked from.
RATES = (1e-5, 3e-5, 1e-4, 3e-4, 1e-3, 3e-3, 1e-2, 3e-2, 1e-1, 3e-1)


# --- numbers ---


def rate(lr: float) -> str:
    """A learning rate as people write it: ``3e-4``."""
    mantissa, exponent = f"{lr:.1e}".split("e")
    return f"{mantissa.removesuffix('.0')}e{int(exponent)}"


def _percent(share: float) -> str:
    """``-`` for -1, which is none yet."""
    return "-" if share < 0 else f"{100 * share:.1f}%"


def _score(run: dict) -> float:
    """On the whole test set when it is done, else the best on a part of it."""
    return run["final"] if run["final"] >= 0 else run["best"]


def _loss(run: dict) -> str:
    return f"{run['now']['loss']:.4f}" if run["now"] else "-"


# --- starting runs ---


@nu.host
def Slug(text: str) -> str:  # noqa: N802
    """``text`` as a Cell can be called, ``""`` when nothing of it is left."""
    return re.sub(r"[^A-Za-z0-9_-]+", "-", text).strip("-")


@nu.host
def Plan(settings: dict, name: str, count: int, how: str) -> list[dict]:  # noqa: N802
    """What to make for one click: ``one`` run, or a ``sweep`` of three with learning rates around the one asked.

    Without a name they are called by their number, after the ``count`` there are.
    """
    lr = settings["lr"]
    if how == "one":
        rates = [lr]
    else:
        nearest = min(range(len(RATES)), key=lambda i: abs(math.log(RATES[i] / lr)))
        rates = RATES[nearest - 1 : nearest + 2]
    made = []
    for nr, lr in enumerate(rates, count + 1):
        called = name or f"run-{nr}-{settings['optimizer']}"
        if not name or how == "sweep":
            called += f"-{rate(lr)}"
        made.append({**settings, "lr": lr, "name": called})
    return made


# --- one run ---


@nu.host
def Summary(run: dict) -> dict:  # noqa: N802
    """All texts of the ``summary`` Block."""
    settings, info, status = run["settings"], run["info"], run["status"]
    facts = [
        settings["optimizer"],
        f"batch {settings['batch_size']}",
        f"{settings['epochs']} epochs",
        f"{settings['channels']} channels",
        f"dropout {settings['dropout']:g}",
    ]
    if info:
        facts += [f"{info['params'] / 1000:.0f}k params", info["device"]]
    step, total = run["step"], run["total"]
    epoch = step / info["per_epoch"] if info else 0
    if status in ("waiting", "down") and run["error"]:
        caption = run["error"].strip().splitlines()[-1]
    else:
        caption = (
            f"step {step:,} of {total:,}"
            if total
            else "not started yet"
            if status == "ready"
            else "starting"
        )
    return {
        "name": run["name"],
        "status": status,
        "tone": TONES[status],
        "facts": " · ".join(facts),
        "progress": step / total if total else 0.0,
        "caption": caption,
        "step": f"{step:,}",
        "epoch": f"{epoch:.2f} / {settings['epochs']}",
        "loss": _loss(run),
        "acc": _percent(run["now"].get("acc", -1)),
        "test": _percent(_score(run)),
        "test_label": "Test accuracy" if run["final"] >= 0 else "Best test",
        "speed": f"{run['speed']:.0f}" if status == "training" else "-",
    }


def _points(sample: list, scale: float = 1) -> list:
    return [[step, round(value * scale, 5)] for step, value in sorted(sample)]


@nu.host
def Curves(loss: list, test_loss: list, acc: list, test_acc: list, lrs: list) -> dict:  # noqa: N802
    """The series of the three charts, accuracy in percent."""
    return {
        "loss": {"train": _points(loss), "test": _points(test_loss)},
        "acc": {"train": _points(acc, 100), "test": _points(test_acc, 100)},
        "lr": _points(lrs),
    }


def _bar(digit: int, prob: float, answer: int, right: bool) -> dict:
    """How sure the model is of one digit. Its answer is green, or red when it is wrong."""
    color = (
        f"var(--status-{'ok' if right else 'danger'})" if digit == answer else "var(--text-muted)"
    )
    return {"value": [str(digit), round(100 * prob, 1)], "itemStyle": {"color": color}}


@nu.host
def Digits(digits: list, answers: list) -> dict:  # noqa: N802
    """The test digits, each with what the model reads in it."""
    cards = []
    for digit, answer in zip(digits, answers):
        said, right = answer["digit"], answer["digit"] == digit["label"]
        cards.append(
            {
                "src": digit["src"],
                "title": f"label {digit['label']}",
                "verdict": f"reads {said} · {100 * answer['probs'][said]:.0f}%",
                "variant": "ok" if right else "danger",
                "bars": [_bar(k, prob, said, right) for k, prob in enumerate(answer["probs"])],
            }
        )
    right = sum(card["variant"] == "ok" for card in cards)
    head = f"{right} of {len(cards)} read right" if cards else "They show once it trains"
    return {"head": head, "cards": cards}


@nu.host
def Heatmaps(sample: list) -> dict:  # noqa: N802
    """By kind and layer, the chart options for its histograms: steps along x, bins along y, and the log of the counts."""
    shots = sorted(sample)

    def options(kind: str, layer: str) -> dict:
        held = [shot[layer][kind] for _, shot in shots]
        cells = [
            [x, y, round(math.log1p(count), 3)]
            for x, one in enumerate(held)
            for y, count in enumerate(one["bins"])
        ]
        rows = []
        if held:
            reach, bins = held[-1]["reach"], len(held[-1]["bins"])
            rows = [f"{reach * (2 * (y + 0.5) / bins - 1):.2g}" for y in range(bins)]
        return {
            "xAxis": {"data": [str(step) for step, _ in shots]},
            "yAxis": {"data": rows},
            "visualMap": {"min": 0, "max": max((cell[2] for cell in cells), default=1)},
            "series": [{"data": cells}],
        }

    return {
        kind: {layer: options(kind, layer) for layer in LAYERS} for kind in ("weights", "gradients")
    }


# --- many runs ---


@nu.host
def Rows(runs: list[dict], picked: list[str]) -> list[dict]:  # noqa: N802
    """A table row for each run, the newest first."""
    return [
        {
            "id": run["id"],
            "plot": run["id"] in picked,
            "run": {"href": f"/id/{run['id']}", "title": run["name"]},
            "status": {"label": run["status"], "tone": TONES[run["status"]]},
            **{
                k: run["settings"][k]
                for k in ("optimizer", "batch_size", "channels", "dropout", "epochs")
            },
            "lr": rate(run["lr"]),
            "progress": run["step"] / run["total"] if run["total"] else None,
            "loss": _loss(run),
            "best": _percent(run["best"]),
            "final": _percent(run["final"]),
        }
        for run in reversed(runs)
    ]


@nu.host
def Best(runs: list[dict]) -> dict:  # noqa: N802
    """The best run in a sentence, and its id, ``""`` while no run has a score."""
    scored = sorted((run for run in runs if _score(run) >= 0), key=_score, reverse=True)
    training = sum(run["status"] in ("starting", "training") for run in runs)
    if not runs:
        return {"text": "No runs yet.", "id": "", "label": ""}
    if not scored:
        many = "1 run" if len(runs) == 1 else f"{len(runs)} runs"
        return {
            "text": f"**{many}**, {training} training. No test score yet.",
            "id": "",
            "label": "",
        }
    best, *others = scored
    settings = best["settings"]
    text = (
        f"Best run: **{best['name']}** at **{100 * _score(best):.2f}%** test accuracy "
        f"({settings['optimizer']}, lr {rate(settings['lr'])}, batch {settings['batch_size']}, "
        f"{settings['channels']} channels, {settings['epochs']} epochs)."
    )
    if others:
        gap = 100 * (_score(best) - _score(others[0]))
        ahead = f"{gap:.2f} points ahead of" if gap >= 0.005 else "level with"
        text += f" It is {ahead} {others[0]['name']}."
    if len(runs) > 1:
        text += f" {len(runs)} runs, {training} training now."
    return {"text": text, "id": best["id"], "label": f"Open {best['name']}"}


@nu.host
def Overlay(runs: list[dict], picked: list[str]) -> dict:  # noqa: N802
    """A line for each run in both charts. The picked ones show, or all when none is."""
    names = [run["name"] for run in runs]
    none = not any(run["id"] in picked for run in runs)
    shown = {run["name"]: none or run["id"] in picked for run in runs}
    return {
        "acc": {run["name"]: _points(run["acc"], 100) for run in runs},
        "loss": {run["name"]: _points(run["loss"]) for run in runs},
        "legend": {"legend": {"data": names, "selected": shown}},
    }


# --- reading digits ---


@nu.host
def Choices(runs: list[dict]) -> dict:  # noqa: N802
    """The runs to read with, the newest first, for a select. ``newest`` is the id of the first, ``""`` for none."""
    options = [
        {"value": run["id"], "label": f"{run['name']} · {run['status']} · {_percent(_score(run))}"}
        for run in reversed(runs)
        if run["status"] != "ready"
    ]
    return {"options": options, "newest": options[0]["value"] if options else ""}


@nu.host
def Answer(answer: dict, label: int, which: str, model: dict) -> dict:  # noqa: N802
    """What the model reads, and which model that is.

    ``answer`` is ``{}`` when there is nothing to read or to read with. ``label`` is the
    digit that it is, -1 for one drawn by hand.
    """
    saved = model["step"] >= 0
    line = f"The {which} model, from step {model['step']:,}." if saved else "No model saved yet."
    if saved and model["acc"] >= 0:
        line = f"{line[:-1]}, {_percent(model['acc'])} on the test set."
    if not answer:
        sure = "draw a digit" if saved else "nothing to read with"
        return {
            "digit": "-",
            "label": f"It reads, {sure}",
            "bars": [_bar(k, 0, -1, True) for k in range(10)],
            "line": line,
        }
    digit, probs = answer["digit"], answer["probs"]
    right = label in (-1, digit)
    known = "" if label < 0 else f" · label {label}, {'right' if right else 'wrong'}"
    return {
        "digit": str(digit),
        "label": f"It reads, {100 * probs[digit]:.0f}% sure{known}",
        "bars": [_bar(k, prob, digit, right) for k, prob in enumerate(probs)],
        "line": line,
    }
