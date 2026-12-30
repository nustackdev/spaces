"""How few tiles it takes: the sets, by year."""

from ._kit import nu, ui

A = lambda label, href: {"label": label, "href": href}
ROWS = [
    [1966, "Berger", "20,426 Wang tiles", "The first. It proves the domino problem undecidable.", A("Memoirs AMS 66", "https://doi.org/10.1090/memo/0066")],
    [1971, "Robinson", "6, with turns and mirrors", "Squares with notched sides. A hierarchy of ever larger squares forces the rest.", A("Inventiones 12", "https://doi.org/10.1007/BF01418780")],
    [1974, "Penrose", "2", "Kites and darts, or two rhombs, with matching rules.", A("In the atlas here", "")],
    [1996, "Kari", "14 Wang tiles", "By arithmetic, with no hierarchy at all.", A("Discrete Math. 160", "https://doi.org/10.1016/0012-365X(95)00120-L")],
    [1996, "Culik", "13 Wang tiles", "Kari's idea with 2 and 1/3.", A("Discrete Math. 160", "https://doi.org/10.1016/S0012-365X(96)00118-5")],
    [2011, "Socolar, Taylor", "1, in pieces", "A single hexagonal tile, with rules that reach past its neighbours, or a tile that is not connected.", A("arXiv 1003.4279", "https://arxiv.org/abs/1003.4279")],
    [2015, "Jeandel, Rao", "11 Wang tiles", "And a proof by computer that ten do not suffice.", A("arXiv 1506.06492", "https://arxiv.org/abs/1506.06492")],
    [2023, "Smith, Myers, Kaplan, Goodman-Strauss", "1, with its mirror image", "The hat, and a continuum of tiles around it.", A("arXiv 2303.10798", "https://arxiv.org/abs/2303.10798")],
    [2023, "Smith, Myers, Kaplan, Goodman-Strauss", "1", "The spectre. One tile, one hand, no period.", A("arXiv 2305.17743", "https://arxiv.org/abs/2305.17743")],
]


class View(ui.Column):
    head = ui.HeadingRef.slot(label="How few tiles does it take?", level=2)
    table = ui.DataTableRef.slot(columns=[
        {"key": "year", "label": "Year", "width": 70}, {"key": "who", "label": "Who", "wrap": "wrap", "width": 200}, {"key": "size", "label": "Tiles", "wrap": "wrap", "width": 170},
        {"key": "how", "label": "", "wrap": "wrap"}, {"key": "ref", "label": "Source", "cell": ui.LinkRef.slot(target="_blank"), "sortable": False}], label="Aperiodic sets by year")


class Page(nu.Shape):
    view = View.slot(gap=4)


def cell(substitution="", **_):
    from ._kit import link

    rows = [[*r[:4], r[4] if r[4]["href"] else {"label": r[4]["label"], "href": link(substitution), "target": "_self"}] for r in ROWS]
    return lambda: Page.view.init() >> Page.view.table.set_rows(rows)
