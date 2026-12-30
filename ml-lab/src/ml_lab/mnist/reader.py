"""``Reader``: models of runs, loaded to read digits with."""

from __future__ import annotations

import random
from collections import OrderedDict
from typing import TYPE_CHECKING

import nu

from .network import build, from_bytes, load_mnist, normalized


if TYPE_CHECKING:
    import torch


__all__ = ["Reader"]


#: How many models it holds, the ones used last.
MOST = 4


class Reader(nu.Fabric):
    """Some models by a key, on the cpu.

    The key says which run, which of its models and at what step, so whoever asks reads the
    bytes out of the store only for one that isn't here yet.
    """

    def __init__(self) -> None:
        self.models: OrderedDict[str, torch.nn.Module] = OrderedDict()
        self.tests: tuple[torch.Tensor, torch.Tensor] | None = None

    def has(self, key: str) -> bool:
        """Whether there is a model under ``key``."""
        return key in self.models

    def load(self, key: str, blob: bytes) -> None:
        """Hold a model that a :class:`~.trainer.Trainer` saved."""
        saved = from_bytes(blob)
        model = build(**saved["shape"])
        model.load_state_dict(saved["model"])
        self.models[key] = model.eval()
        while len(self.models) > MOST:
            self.models.popitem(last=False)

    def read(self, key: str, pixels: list[list[float]]) -> dict:
        """What the model under ``key`` reads in a 28x28 image: ``{digit, probs}``."""
        import torch

        self.models.move_to_end(key)
        image = torch.tensor(pixels).reshape(1, 1, 28, 28)
        with torch.no_grad():
            probs = torch.softmax(self.models[key](normalized(image)), 1)[0]
        return {"digit": int(probs.argmax()), "probs": probs.tolist()}

    def test_digit(self) -> dict:
        """Any of the test digits of MNIST: ``{pixels, label}``."""
        if self.tests is None:
            self.tests = load_mnist(train=False)
        images, labels = self.tests
        nr = random.randrange(len(labels))
        return {"pixels": images[nr, 0].tolist(), "label": int(labels[nr])}
