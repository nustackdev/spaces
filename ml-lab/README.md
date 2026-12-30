# ML lab

A space for training models: start runs, steer them while they train, and compare them afterwards. It has one model so far, a small CNN that learns to read handwritten digits on MNIST.

![A run while it trains](docs/run.png)

## Install

```sh
pip install "git+https://github.com/nustackdev/spaces#subdirectory=ml-lab"
```

It brings PyTorch, which is a big download.

## Start

```sh
nuspace run my-lab
```

Press `+`, pick **ML lab**, and all of it is there. Then open `mnist`, `new-run` and start a run.

## What is in it

- **new-run**: pick the settings and start a run, or three with learning rates around the one you pick.
- **A page for each run**: loss and accuracy, twelve test digits with what the model reads in them, and how the weights and gradients of each layer spread out. Drag the learning rate while it trains, stop it, resume it.
- **compare-runs**: all runs in a table, the best one, and the curves of those you tick.
- **read-digits**: draw a digit, and the model of a run reads it. With one that still trains you see it learn to.

Training is a Cell of its own, `train`, inside the page of its run. It has its own process and goes on when no page is open. Close the space while it trains, and it goes on from its last checkpoint when you open it again. The models are kept in the space: the latest checkpoint of each run, and the weights with its best score.

## With and without a GPU

It trains on CUDA, or on MPS on Apple silicon, and uses about 700 MB of GPU memory for each run. On a machine with neither, everything works the same on the CPU: the three epochs of a new run take about half a minute on four cores of a desktop, and longer on a small laptop. Three runs at once share the cores. Reading digits is always on the CPU.

The page of a run says which one it uses. If it says `cpu` though you have an NVIDIA card, your PyTorch is newer than your driver: install [one that fits](https://pytorch.org/get-started/locally/).

MNIST is downloaded once, with the first run, about 12 MB.

| Variable | |
| --- | --- |
| `ML_LAB_DEVICE` | `cpu`, `cuda` or `mps`, to choose yourself |
| `ML_LAB_DATA` | where MNIST goes, `~/.cache/ml-lab` if not set |
