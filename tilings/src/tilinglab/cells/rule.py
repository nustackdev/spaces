"""One rule, its pieces numbered, and the small moves that change it."""

from ._kit import bench, lab, nu, nuspace, of, put, shown, text, ui


class Pick(ui.Row):
    tile = ui.SelectRef.slot(label="Rule for")
    piece = ui.NumberInputRef.slot(label="Piece", min=0, step=1)


class Moves(ui.Row):
    seat = ui.ButtonRef.slot(label="Turn in place", icon="rotate-cw", variant="outline", tooltip="Next way this piece fits the same spot")
    drop = ui.ButtonRef.slot(label="Take out", icon="trash-2", variant="ghost")


class View(ui.Column):
    pick = Pick.slot(gap=3)
    image = ui.ImageRef.slot(alt="The rule", aspect="1.3")
    where = ui.TextRef.slot(mono=True, size="sm")
    moves = Moves.slot(gap=2, wrap=True)
    said = ui.StatusPillRef.slot(tone="neutral", label="")
    note = ui.TextRef.slot(tone="muted")


class Page(nu.Shape):
    view = View.slot(gap=3)


def cell(workbench="", **_):
    def out():
        v = Page.view
        d, now, _ = bench(workbench)
        tile, piece = d.tile.fallback(""), d.piece.fallback(0)

        def paint(r):
            good = (
                v.pick.tile.set_options(of(r, "tiles")) >> v.pick.tile.set(text(r, "tile")) >> v.pick.piece.set(of(r, "piece"))
                >> v.image.set(text(r, "src")) >> v.where.set(text(r, "where"))
                >> v.said.set(tone=nu.If(of(r, "bad"), "danger", "ok"), label=text(r, "said"))
                >> v.moves.seat.set_disabled(nu.Int(of(r, "seats")) < 2) >> v.moves.drop.set_disabled(nu.Int(of(r, "piece")) == 0)
            )
            none = v.pick.hide() >> v.image.hide() >> v.where.hide() >> v.moves.hide() >> v.said.set(tone="neutral", label=text(r, "said"))
            some = v.pick.display() >> v.image.display() >> v.where.display() >> v.moves.display() >> good
            return shown(r, v.note, nu.IfDo(nu.Str(of(r, "src")) == "", none, some))

        draw = nu.let(lambda t, a, b: nu.let(paint, r=lab.rule_view(t, a, b)), t=now, a=tile, b=piece)
        act = lambda change: nu.let(
            lambda r, t: nu.IfDo(nu.Int(of(r, "piece")) > 0, put(d, change(t, text(r, "tile"), of(r, "piece")))),
            r=lab.rule_view(now, tile, piece), t=now)
        return nuspace.bracketed(
            v.init()
            >> nu.ParallelAsync(
                nu.Reconcile(nu.OnAny(d.text.on_change(), d.tile.on_change(), d.piece.on_change()), draw),
                nu.ReactEvery(v.pick.tile.on_change(), nu.let(lambda s: nuspace.atomic(d.tile.set(s) >> d.piece.set(0)), s=nu.Str(v.pick.tile))),
                nu.ReactEvery(v.pick.piece.on_change(), nu.let(lambda n: d.piece.set(n), n=nu.int(nu.Float(v.pick.piece).fallback(0)))),
                nu.ReactEvery(v.moves.seat.on_click(), act(lab.reseated)),
                nu.ReactEvery(v.moves.drop.on_click(), act(lab.dropped) >> d.piece.set(0)),
            )
        )

    return out
