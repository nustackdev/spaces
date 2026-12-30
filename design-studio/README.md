# Design studio

A design system as a space. All of it is drawn from one set of tokens, so when you change one, the swatches, the mark, the controls, the mocks and the contrast checks change with it, in every window.

![The front page of the studio](docs/studio.png)

It comes with the tokens of nustack in it. Change them to yours.

## Install

```sh
pip install "git+https://github.com/nustackdev/spaces#subdirectory=design-studio"
```

## Start

```sh
nuspace run my-space
```

Press `+` and pick **Design studio**. It makes all its pages, and draws a first release.

## What is in it

| Page | What |
| --- | --- |
| **Tokens** | Every token in a table, to edit in place. Four sliders turn the whole palette. Each edit is in the history and can be undone. Under it: Color, Type, Shape and Motion |
| **Mark** | The mark at every size, on dark and light. Six other grounds to pick from, and its SVG |
| **Components** | Buttons, inputs, navigation, tables and dialogs |
| **Mocks** | A site, an app, a social card and a README header |
| **Checks** | WCAG contrast for every pair of colors that must read, in both themes, and the rules of the system |
| **Proposals** | Changes that a made-up team sends, each shown before and after with what the checks say. Accept or decline |
| **Releases** | A release has a page of its own. A job draws its 30 files: CSS, JSON, SVGs, PNGs and a favicon. Click one to download it |
| **Principles** | What the system is for, in words |

## How it is made

- `design/`: the tokens, the checks, the mark and the files. Plain Python
- `drawings/`: html made from the tokens
- `pages.py`: what is on every page
- `recipes.py`: one Recipe for the whole space, one for a release
- `blocks/`: the Specs of the blocks
- `jobs.py`: the Specs of what runs with no page open: drawing a release, and the team

The tokens are kept by the studio page, and every block in it finds them there.

## License

Apache-2.0. The embedded fonts, Inter and JetBrains Mono, are under the SIL Open Font License.
