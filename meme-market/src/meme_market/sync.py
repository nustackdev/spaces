"""The Spec ``sync``: the job that reads the chain and keeps the market up to date.

It draws nothing and needs no window: ``ctl`` runs it, in a process of its own, for as long as
nobody stops it. :class:`~.market.Market` decides what to ask and what to make of the answers, and
this is the loop around it: ask for a few things at once, take in what comes back, write down what
is new. A run that was cut off goes on from the slot it wrote down last.

Nothing goes out but calls for blocks and names to the RPC endpoint, and for pictures, if somebody
turned them on, to the IPFS gateway.
"""

from __future__ import annotations

import nu
import nustd.http as http
import nustd.kv as kv
from nu.lang import ScalarAction
from nucell.cell import Cell
from nucell.run import Here
from nucell.spec import Spec
from nucell_std.state import state

from .market import Market as Memory
from .state import Market, Settings, settings_of


__all__ = ["SYNC"]


class Rpc(nu.Service):
    """Solana JSON-RPC. The endpoint is in the call, as it can be changed while the sync runs."""

    call = http.POSTRef.method("{url}", jsonrpc="2.0", id=1)


class Gateway(nu.Service):
    """The metadata of coins, on IPFS."""

    read = http.GETRef.method("{url}")


# The methods of the Memory that is bound around the loop. Each changes it.


def _on_memory(method: str) -> type[nu.Nu]:
    def call(memory: Memory, *args: object) -> object:
        return getattr(memory, method)(*args)

    name = "".join(word.title() for word in method.split("_"))
    return nu.host(call, name=name, base=ScalarAction, mutates=frozenset({0}))


MEMORY = nu.FabricRef(Memory)
Load, Plan, Answer, Failed = map(_on_memory, ("load", "plan", "answer", "failed"))
NextPicture, Picture, NoPicture = map(_on_memory, ("next_picture", "picture", "no_picture"))
Changes = _on_memory("changes")


def _load(market: Market) -> nu.Nu:
    """Hand the memory all that was written before."""
    by_mint = {
        name: nu.Fallback(getattr(market, name).extract(), {})
        for name in ("coins", "trades", "candles")
    }
    lists = {name: getattr(market, name).fallback([]) for name in ("latest", "launches", "errors")}
    dicts = {name: getattr(market, name).fallback({}) for name in ("quotes", "stats", "position")}
    return nu.let(
        lambda kept: Load(MEMORY, kept), kept=kv.atomic(nu.Dict.of(**by_mint, **lists, **dicts))
    )


def _write(market: Market) -> nu.Nu:
    """Write what is new, in one commit."""

    def put(new: nu.Dict, name: str) -> nu.Nu:
        entries = getattr(market, name)
        return nu.ForEachDo(nu.List(new[name]), lambda one: entries[one[0]].set(one[1]))

    def forget(mint: nu.Ref) -> nu.Nu:
        return nu.Sequential(
            *(held[mint].erase() for held in (market.coins, market.trades, market.candles))
        )

    def write(new: nu.Ref) -> nu.Nu:
        new = nu.Dict(new)
        whole = nu.Dict(new["whole"])
        lists = ("ranking", "latest", "launches", "errors", "quotes", "stats", "position")
        written = nu.Sequential(
            *(put(new, name) for name in ("coins", "trades", "candles", "metrics")),
            nu.ForEachDo(nu.List(new["gone"]), forget),
            *(
                nu.IfDo(whole.contains(name), getattr(market, name).set(whole[name]))
                for name in lists
            ),
        )
        return nu.IfDo(new.len() > 0, kv.atomic(written))

    return nu.let(write, new=Changes(MEMORY))


def _ask(call: nu.Ref) -> nu.Nu:
    reply = Rpc.call(url=call["url"], method=call["method"], params=call["params"])
    return nu.TryCatch(
        nu.let(lambda reply: Answer(MEMORY, call, reply), reply=reply),
        catch=lambda error: Failed(MEMORY, call, error),
    )


def _turn(market: Market, settings: Settings) -> nu.Nu:
    """Ask for what comes next, all at once, and write down what that gave."""

    def ask(plan: nu.Ref) -> nu.Nu:
        asked = nu.ForEachParAsync(nu.List(plan["calls"]), _ask)
        return asked >> nu.Delay(nu.Float(plan["wait"]))

    return nu.let(ask, plan=Plan(MEMORY, kv.atomic(settings_of(settings)))) >> _write(market)


def _look_for_picture() -> nu.Nu:
    def read(asked: nu.Ref) -> nu.Nu:
        # Whoever launched the coin wrote what is there, so it gets its time and no more.
        said = nu.let(
            lambda said: Picture(MEMORY, asked, said), said=Gateway.read(url=asked["url"])
        )
        given_up = NoPicture(MEMORY, asked)
        tried = nu.TryCatch(nu.Timeout(10.0, said, on_timeout=given_up), catch=given_up)
        return nu.IfDo(nu.Dict(asked).len() > 0, tried)

    return nu.let(read, asked=NextPicture(MEMORY)) >> nu.Delay(1.0)


def sync() -> nu.Nu:
    """Follow the chain. It never ends by itself, and rests while its Cell is not in the space."""
    market, settings = state(Market), state(Settings)
    is_there = Cell.from_id(Here.cell).path().is_null().not_()
    chain = nu.ForeverDo(nu.IfDo(is_there, _turn(market, settings), nu.Delay(5.0)))
    pictures = nu.ForeverDo(_look_for_picture())
    return nu.With(
        http.bind(Rpc, timeout=30.0),
        http.bind(Gateway, timeout=10.0),
        nu.Bind(Memory),
        body=_load(market) >> nu.ParallelAsync(chain, pictures),
    )


SYNC = Spec("sync", "0.1.0", sync)
