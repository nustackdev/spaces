"""The model, the data and the device. Plain torch, which is imported where it is used, as it is heavy."""

from __future__ import annotations

import io
import os
import platform
from collections import OrderedDict
from pathlib import Path
from typing import TYPE_CHECKING


if TYPE_CHECKING:
    import torch


__all__ = ["LAYERS", "build", "from_bytes", "load_mnist", "normalized", "pick_device", "to_bytes"]


#: The layers with weights, in order.
LAYERS = ("conv1", "conv2", "fc1", "fc2")

#: The mean and the deviation of all pixels of MNIST.
MEAN, STD = 0.1307, 0.3081


def build(channels: int, dropout: float) -> torch.nn.Module:
    """Two conv blocks and two dense layers. It takes 28x28 images and gives a score per digit."""
    from torch import nn

    return nn.Sequential(
        OrderedDict(
            conv1=nn.Conv2d(1, channels, 3, padding=1),
            act1=nn.ReLU(),
            pool1=nn.MaxPool2d(2),
            conv2=nn.Conv2d(channels, 2 * channels, 3, padding=1),
            act2=nn.ReLU(),
            pool2=nn.MaxPool2d(2),
            flat=nn.Flatten(),
            drop1=nn.Dropout(dropout),
            fc1=nn.Linear(2 * channels * 7 * 7, 128),
            act3=nn.ReLU(),
            drop2=nn.Dropout(dropout),
            fc2=nn.Linear(128, 10),
        )
    )


def normalized(images: torch.Tensor) -> torch.Tensor:
    """Images in 0..1 as the model takes them, for training and for reading."""
    return (images - MEAN) / STD


def pick_device() -> str:
    """``$ML_LAB_DEVICE``, else the first of cuda, mps and cpu that this machine has."""
    import torch

    if asked := os.environ.get("ML_LAB_DEVICE"):
        return asked
    if torch.cuda.is_available():
        return "cuda"
    # On an Intel Mac this small net is faster on the cpu.
    if torch.backends.mps.is_available() and platform.machine() == "arm64":
        return "mps"
    return "cpu"


def load_mnist(*, train: bool) -> tuple[torch.Tensor, torch.Tensor]:
    """The images, ``[n, 1, 28, 28]`` in 0..1, and their digits. Downloaded once, into ``$ML_LAB_DATA``."""
    from torchvision.datasets import MNIST

    root = os.environ.get("ML_LAB_DATA") or Path.home() / ".cache" / "ml-lab"
    held = MNIST(root, train=train, download=True)
    return held.data.unsqueeze(1).float() / 255, held.targets


def to_bytes(saved: dict) -> bytes:
    """Tensors and plain values as bytes."""
    import torch

    buffer = io.BytesIO()
    torch.save(saved, buffer)
    return buffer.getvalue()


def from_bytes(blob: bytes) -> dict:
    """What :func:`to_bytes` was given, its tensors on the cpu, wherever they were."""
    import torch

    return torch.load(io.BytesIO(blob), map_location="cpu", weights_only=True)
