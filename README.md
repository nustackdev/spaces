# Spaces

Spaces built on [nuspace](https://github.com/nustackdev/nuspace).

| Space | What |
| --- | --- |
| [design-studio](design-studio/README.md) | A design system as one live spec: change a token and every component, mock and check follows |
| [log-observatory](log-observatory/README.md) | nulog, a fast serverless logger, and the pages to watch its logs and metrics live |
| [meme-market](meme-market/README.md) | The meme coin market on Solana, live: launches, trades and a page for every coin |
| [ml-lab](ml-lab/README.md) | Train a model live: steer it while it trains, and compare the runs |
| [movie-library](movie-library/README.md) | A film base where every film and person is a live page |
| [nuspace-showcase](nuspace-showcase/README.md) | Small showcases of what can be built on nuspace, to open, read and copy from |
| [tiling-lab](tiling-lab/README.md) | The mathematics of tilings: define tiles and rules, grow patches, measure them, find every rule that fits |

Each space is a package of its own, with its own dependencies, tests and license.

## Install

Spaces are installed from here, they are not on PyPI. You need git. Pick a space and name its folder at the end:

```sh
pip install "git+https://github.com/nustackdev/spaces#subdirectory=tiling-lab"
```

This gives you the latest version. To stay on one, add a commit:

```sh
pip install "git+https://github.com/nustackdev/spaces@<commit>#subdirectory=tiling-lab"
```

The README of each space says how to start it.

## Add a space

See [CONTRIBUTING.md](CONTRIBUTING.md).
