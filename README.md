# Spaces

Spaces built on [nuspace](https://github.com/nustackdev/nuspace).

| Space | What |
| --- | --- |
| [tilings](tilings/README.md) | The mathematics of tilings: define tiles and rules, grow patches, measure them, find every rule that fits |

Each space is a package of its own, with its own dependencies, tests and license.

## Install

Spaces are installed from here, they are not on PyPI. You need git. Pick a space and name its folder at the end:

```sh
pip install "git+https://github.com/nustackdev/spaces#subdirectory=tilings"
```

This gives you the latest version. To stay on one, add a commit:

```sh
pip install "git+https://github.com/nustackdev/spaces@4017f32#subdirectory=tilings"
```

The README of each space says how to start it.

## Add a space

See [CONTRIBUTING.md](CONTRIBUTING.md).
