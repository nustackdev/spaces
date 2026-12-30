# nuspace showcase

Small showcases of what can be built on [nuspace](https://github.com/nustackdev/nuspace). Each is a Page to open, and one short module to read and copy from.

![The showcase: its contents, a chat, a kanban and a dashboard](docs/showcase.png)

## Start

```sh
pip install "git+https://github.com/nustackdev/spaces#subdirectory=nuspace-showcase"
nuspace run my-space
```

In the browser press `+` and pick **Showcase**. It adds all of them under one Page, which takes some seconds. Each is also in the `+` menu by itself.

## What is in it

| Showcase | What it shows | Module |
| --- | --- | --- |
| Chat | A thousand messages, a Block each. Older ones load as you scroll up | `chat.py` |
| Document | Texts to edit in place, and a chart beside a table | `document.py` |
| Kanban | Three lanes of cards to drag, edit and add with `/card` | `kanban.py` |
| Board | Numbers and charts laid out by how wide the window is | `board.py` |
| Notebook | Small programs to edit and run on the page | `notebook.py` |
| Log | A line a second, followed as `tail -f` does | `log.py` |
| Feed | The newest on top, and what you read stays in place | `feed.py` |
| Slides | A deck that turns in all windows at once | `slides.py` |
| Article | A page that is only read | `article.py` |
| Long-list | 300 Blocks that all run, and only those near the view are drawn | `long_list.py` |
| Counter | The smallest live Block. Start reading here | `counter.py` |
| Live-chart | A series that grows for ever, charted from a sample of it | `live_chart.py` |
| Dashboard, Catalog, Instrument, Settings, Landing | Whole pages from the ui kit that lead to each other | a module each |

They are in [src/showcase](src/showcase). A module has its Specs, the programs that run, and its Recipes, which make the Page with its first Blocks. The Log, the Feed, the Counter and the Live-chart go on while a window shows them.

## License

Apache-2.0
