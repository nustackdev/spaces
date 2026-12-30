"""``Trainer``: a model that is being trained, held for as long as a job runs.

It has no loop of its own. The job, :mod:`.training`, asks for some steps at a time, so logging,
steering and stopping are all there.
"""

from __future__ import annotations

import asyncio
import math

import nu

from .ink import image_url
from .network import LAYERS, build, from_bytes, load_mnist, normalized, pick_device, to_bytes


__all__ = ["Trainer"]


#: How many test digits :meth:`Trainer.answers` is about, and the bins of a histogram.
DIGITS, BINS = 12, 32


class Trainer(nu.Fabric):
    """A CNN, its optimizer, and MNIST in the memory of the device.

    Args:
        optimizer: ``adam``, ``adamw`` or ``sgd``, which has momentum.
        lr: The learning rate it starts with.
        batch_size: Images in a step.
        channels: Filters of the first conv layer. The second has twice as many.
        epochs: How often it goes over the training set, in all.
        dropout: Before each dense layer.
        seed: For the first weights, the batches and the pick of test digits.
    """

    def __init__(
        self,
        *,
        optimizer: str,
        lr: float,
        batch_size: int,
        channels: int,
        epochs: int,
        dropout: float,
        seed: int,
    ) -> None:
        self.optimizer = optimizer
        self.lr = lr
        self.batch_size = batch_size
        self.epochs = epochs
        self.seed = seed
        self.shape = {"channels": channels, "dropout": dropout}
        #: By layer and kind, how far its bins reach. Fixed once, so all histograms of it line up.
        self.ranges: dict[str, float] = {}

    def setup(self, ctx: object = None) -> None:
        """Load the data, and build the model and the optimizer."""
        import torch

        torch.manual_seed(self.seed)
        self.random = torch.Generator().manual_seed(self.seed)
        self.device = pick_device()
        self.images, self.labels = (t.to(self.device) for t in load_mnist(train=True))
        self.test_images, self.test_labels = (t.to(self.device) for t in load_mnist(train=False))
        self.model = build(**self.shape).to(self.device)
        kinds = {
            "adam": torch.optim.Adam,
            "adamw": torch.optim.AdamW,
            "sgd": lambda params, lr: torch.optim.SGD(params, lr=lr, momentum=0.9),
        }
        self.opt = kinds[self.optimizer](self.model.parameters(), lr=self.lr)
        picked = torch.randperm(len(self.test_labels), generator=self.random)[:DIGITS]
        self.picked = picked.to(self.device)

    async def asetup(self, ctx: object = None) -> None:
        """:meth:`setup` on a thread."""
        await asyncio.to_thread(self.setup, ctx)

    def info(self) -> dict:
        """What a run shows before its first step."""
        per_epoch = math.ceil(len(self.labels) / self.batch_size)
        return {
            "device": self.device,
            "params": sum(p.numel() for p in self.model.parameters()),
            "per_epoch": per_epoch,
            "total": per_epoch * self.epochs,
        }

    # --- training ---

    def train(self, steps: int, lr: float) -> dict:
        """Take some steps at this learning rate. The mean loss and accuracy over them."""
        import torch
        from torch.nn.functional import cross_entropy

        for group in self.opt.param_groups:
            group["lr"] = lr
        self.model.train()
        loss_sum = right = 0
        for _ in range(steps):
            size = (self.batch_size,)
            batch = torch.randint(0, len(self.labels), size, generator=self.random).to(self.device)
            labels = self.labels[batch]
            scores = self.model(normalized(self.images[batch]))
            loss = cross_entropy(scores, labels)
            self.opt.zero_grad(set_to_none=True)
            loss.backward()
            self.opt.step()
            loss_sum += loss.detach()
            right += (scores.argmax(1) == labels).sum()
        return {
            "loss": float(loss_sum) / steps,
            "acc": float(right) / (steps * self.batch_size),
            "steps": steps,
            "lr": lr,
        }

    def evaluate(self, most: int) -> dict:
        """Loss and accuracy on the first ``most`` test images."""
        import torch
        from torch.nn.functional import cross_entropy

        self.model.eval()
        images, labels = self.test_images[:most], self.test_labels[:most]
        loss = right = 0
        with torch.no_grad():
            for some, true in zip(images.split(1000), labels.split(1000), strict=True):
                scores = self.model(normalized(some))
                loss += float(cross_entropy(scores, true, reduction="sum"))
                right += int((scores.argmax(1) == true).sum())
        return {"loss": loss / len(labels), "acc": right / len(labels)}

    # --- looking at it ---

    def digits(self) -> list[dict]:
        """The picked test digits: an image and its label each."""
        images, labels = self.test_images[self.picked, 0].cpu(), self.test_labels[self.picked]
        return [
            {"src": image_url(image.tolist()), "label": label}
            for image, label in zip(images, labels.tolist(), strict=True)
        ]

    def answers(self) -> list[dict]:
        """What the model reads in each of them, and how sure it is of each of the ten."""
        import torch

        self.model.eval()
        with torch.no_grad():
            scores = self.model(normalized(self.test_images[self.picked]))
        probs = torch.softmax(scores, 1).cpu()
        return [
            {"digit": int(p.argmax()), "probs": [round(v, 3) for v in p.tolist()]} for p in probs
        ]

    def histograms(self) -> dict:
        """By layer, its weights and its last gradients binned: ``{layer: {weights, gradients}}``, each ``{bins, reach}``."""
        out = {}
        for name in LAYERS:
            held = getattr(self.model, name).weight
            weight, grad = held.detach(), held.grad
            if grad is None:  # before the first step
                grad = weight.new_zeros(1)
            out[name] = {
                "weights": self._binned(f"{name}.weights", weight, 2 * float(weight.abs().max())),
                "gradients": self._binned(
                    f"{name}.gradients", grad, 4 * float(grad.std(correction=0))
                ),
            }
        return out

    def _binned(self, key: str, values: object, reach: float) -> dict:
        import torch

        if not reach:
            return {"bins": [0] * BINS, "reach": 0.0}
        reach = self.ranges.setdefault(key, reach)
        held = values.float().cpu().clamp(-reach, reach)
        return {"bins": torch.histc(held, BINS, -reach, reach).int().tolist(), "reach": reach}

    # --- saving it ---

    def weights(self) -> bytes:
        """The model alone, enough to read digits with."""
        return to_bytes({"shape": self.shape, "model": self.model.state_dict()})

    def checkpoint(self, step: int) -> bytes:
        """All that is needed to go on from here."""
        return to_bytes(
            {
                "shape": self.shape,
                "model": self.model.state_dict(),
                "opt": self.opt.state_dict(),
                "random": self.random.get_state(),
                "ranges": self.ranges,
                "step": step,
            }
        )

    def restore(self, blob: bytes) -> int:
        """Go on from a :meth:`checkpoint`, and return the step it was taken at. 0 with none."""
        if not blob:
            return 0
        saved = from_bytes(blob)
        self.model.load_state_dict(saved["model"])
        self.opt.load_state_dict(saved["opt"])
        self.random.set_state(saved["random"])
        self.ranges = saved["ranges"]
        return saved["step"]
