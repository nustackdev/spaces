# Contributing

## How spaces are shared

People install a space straight from this repo, so we don't publish spaces to PyPI. Spaces are things you run and learn from, not libraries that others build on.

That means **`main` is the release**. Whatever is on it is what people get, so it always has to install and work.

## Add a space

1. Make a folder at the root, named after what it is about and the kind of place it is: `tiling-lab`, `movie-library`
2. Make it a package that works alone: its own `pyproject.toml`, `README.md`, `LICENSE` and tests. It never imports from another space
3. Say in its README what it is for, how to install it and how to start it
4. Add a line to the table in the [README](README.md)

[movie-library](movie-library/README.md) is a good example.

## Before you push

From the folder of the space, in a fresh environment:

```sh
pip install -e ".[test]"
pytest
```

When you change `pyproject.toml` or move files, also try the install the way people do it, after the push:

```sh
pip install "git+https://github.com/nustackdev/spaces#subdirectory=<folder>"
```
