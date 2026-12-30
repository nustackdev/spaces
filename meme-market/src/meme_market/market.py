"""The market as the sync knows it, and what to ask the chain next. Plain Python, no network.

The sync asks a :class:`Market` for its next calls (:meth:`Market.plan`), hands back each answer
(:meth:`Market.answer` or :meth:`Market.failed`), and writes down what is new
(:meth:`Market.changes`).

It reads every block in order, a little behind the tip, and never skips one, so all numbers are
whole. A sync that is slower than the chain falls behind, and says so. The public endpoint is: it
allows 6 ``getBlock`` in 10 seconds, and the chain makes some 4 blocks a second.

What it holds is bounded, so it can run for days: a coin goes some hours after its last trade, by the
clock of the chain, and each list has a longest length.
"""

from __future__ import annotations

import heapq
import re
import time
import unicodedata
from collections import deque
from typing import TYPE_CHECKING

from . import curve
from .chain import SOL, decode_block


if TYPE_CHECKING:
    from collections.abc import Callable


__all__ = ["ORDERS", "PUBLIC_RPC", "Market", "gateway_url", "host_of", "new_coin"]


#: The public endpoint of Solana, for when no other is set.
PUBLIC_RPC = "https://api.mainnet-beta.solana.com"

#: Blocks a second there, one at a time: under its limit in calls, and in megabytes, as a block is 3 to 6.
PUBLIC_RATE = 0.5

#: Blocks asked for at once elsewhere.
AT_ONCE = 4

#: Slots between the tip and the newest block asked for, so that it is out.
BEHIND = 2

#: Slots behind the tip at which a sync still keeps up.
KEEPS_UP = 20

#: JSON-RPC errors: the slot has no block, for good, and the block is not out yet.
NO_BLOCK = {-32007, -32009}
NOT_YET = {-32004, -32014}

#: How often a block that is not out yet is asked for.
PATIENCE = 20

#: Seconds between two writes, two points of the metrics, two looks for quiet coins, two calls for names.
WRITE_EVERY, MEASURE_EVERY, FORGET_EVERY, NAMES_EVERY = 1.0, 5.0, 60.0, 3.0

#: Hours a coin stays after its last trade, and how many stay at most.
KEEP_HOURS, KEEP_COINS = 6.0, 4000

#: How many are kept: trades and candles of a coin, and the lists of all coins.
TRADES, CANDLES, RANKED, LATEST, LAUNCHES, ERRORS = 120, 360, 40, 300, 40, 40

#: Mints whose names are asked for in one call.
NAMES = 50

#: Seconds between two pictures, and after one was refused. The gateway is shared by everyone.
PICTURE_EVERY, PICTURE_PAUSE = 2.0, 60.0

#: Where pictures are read from, and nowhere else: a launch can name any address on the internet.
GATEWAY = "https://gateway.pinata.cloud/ipfs/"

_CID = re.compile(
    r"(?:^|^ipfs://(?:ipfs/)?|^https://[^/]+/ipfs/)((?:Qm\w{44}|baf\w{20,})(?:/[\w./ -]*)?)$",
    re.ASCII,
)

#: SOL as a quote, plain and wrapped. By mint, as anyone can call a coin SOL.
SOLS = (SOL, "So11111111111111111111111111111111111111112")

#: What coins are paired with, known by sight. Any other is looked up once.
QUOTES = {
    **dict.fromkeys(SOLS, ("SOL", 9)),
    "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v": ("USDC", 6),
    "EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm": ("WIF", 6),
    "DoGEV7LASBkQbibMc5k5vKnTZoMg423GpJ5QtJEGfm7R": ("DOGE", 8),
}

#: The orders of the ranking: which coins are in it, and by what, the most first.
ORDERS = {
    "newest": (lambda c: c["created"], lambda c: c["created"]),
    "cap": (lambda c: True, lambda c: c["cap"]),
    "volume": (lambda c: True, lambda c: c["volume"]),
    "progress": (lambda c: not c["complete"], lambda c: c["progress"]),
    "traded": (lambda c: True, lambda c: c["last"]),
}


def host_of(url: str) -> str:
    """The host of an endpoint. The rest of it may have a key."""
    return re.sub(r"^https?://", "", url.strip()).split("/")[0].split("?")[0].split("@")[-1]


def gateway_url(address: object) -> str:
    """Where to read what a coin names: its IPFS content through the gateway, ``""`` for any other address."""
    found = _CID.search(address.strip()) if isinstance(address, str) else None
    return GATEWAY + found[1] if found else ""


def _plain(text: object, limit: int) -> str:
    """A text of a stranger as one short line, without what is not to be seen or turns it around."""
    seen = "".join(" " if c.isspace() else c for c in str(text or "")[:1000])
    return " ".join("".join(c for c in seen if unicodedata.category(c)[0] != "C").split())[:limit]


def _without_keys(text: str) -> str:
    """An error as it can be shown: addresses without their path and query, which may have a key."""
    return _plain(re.sub(r"(https?://[^\s/?'\"]+)[^\s'\"]*", r"\1", text), 240)


def new_coin(mint: str, quote: str, seen: float) -> dict:
    """A coin nothing is known of yet. Amounts are in whole coins of its quote, reserves in their smallest units."""
    return {
        "mint": mint,
        "name": "",
        "symbol": "",
        "about": "",  # the address of its metadata
        "picture": None,  # None until it is asked for, "" for none
        "creator": "",
        "created": 0,  # 0 when it was launched before the sync saw it
        "seen": seen,
        "signature": "",  # of the launch
        "quote": quote,
        "supply": curve.SUPPLY,
        "virtual": (0, 0),  # the reserves of the curve, quote and coins
        "real": (0, curve.GENESIS_RTOK),
        "price": 0.0,
        "cap": 0.0,
        "first_cap": 0.0,
        "progress": 0.0,
        "buys": 0,
        "sells": 0,
        "bought": 0.0,
        "sold": 0.0,
        "volume": 0.0,
        "traders": 0,
        "last": 0,
        "last_side": "",
        "complete": False,
        "pool": "",  # on the AMM, once its liquidity moved there
    }


class Market:
    """All that one run of the sync holds.

    Args:
        now: Tells the time, in unix seconds.
    """

    def __init__(self, now: Callable[[], float] = time.time) -> None:
        self.now = now
        self.coins: dict[str, dict] = {}
        self.trades: dict[str, list] = {}
        self.candles: dict[str, list] = {}
        self.traders: dict[str, set[str]] = {}
        self.latest: deque[dict] = deque(maxlen=LATEST)
        self.launches: deque[dict] = deque(maxlen=LAUNCHES)
        self.errors: deque[dict] = deque(maxlen=ERRORS)
        self.quotes: dict[str, list] = {}
        self.totals = dict.fromkeys(
            (
                "blocks",
                "transactions",
                "trades",
                "buys",
                "sells",
                "volume",
                "launches",
                "graduations",
                "migrations",
                "errors",
                "calls",
            ),
            0,
        )
        # Where it is: the next slot, those after it that are read already, the tip, and the time of the last block.
        self.slot = 0
        self.read: set[int] = set()
        self.tip = 0
        self.block_time = 0
        self.restarts = 0
        # When things were done last, for all that has a pace.
        self.started = self.measured = self.forgot = now()
        self.tip_at = self.names_at = self.picture_at = self.wrote_at = 0.0
        # How many blocks may be asked for now: it fills with the rate.
        self.allowed, self.allowed_at = 1.0, now()
        self.waits, self.wait_until, self.limited_at, self.missing = 0.0, 0.0, 0.0, 0
        self.rpc, self.with_pictures = PUBLIC_RPC, False
        # Coins, and quotes, with no name yet, and coins with no picture, the next one first.
        self.unnamed: deque[str] = deque()
        self.unpictured: deque[str] = deque()
        self.window: dict[str, float] = {}
        self.latencies: list[float] = []
        self.rates: dict[str, float] = {}
        # The lists and records as they were written last, by name.
        self.written: dict[str, object] = {}
        self._fresh()

    def _fresh(self) -> None:
        """Nothing is new since the last write."""
        self.new_coins: set[str] = set()
        self.new_trades: set[str] = set()
        self.gone: list[str] = []
        self.point: list = []
        self.is_new = False

    def load(self, kept: dict) -> None:
        """Go on from what an earlier run wrote."""
        self.coins, self.trades, self.candles = kept["coins"], kept["trades"], kept["candles"]
        self.traders = {
            mint: {trade["trader"] for trade in rows} for mint, rows in self.trades.items()
        }
        self.latest.extend(kept["latest"])
        self.launches.extend(kept["launches"])
        self.errors.extend(kept["errors"])
        self.quotes = kept["quotes"]
        self.totals |= kept["stats"].get("totals", {})
        position = {"slot": 0, "restarts": 0, "block_time": 0} | kept["position"]
        self.slot, self.restarts, self.block_time = (
            position["slot"],
            position["restarts"],
            position["block_time"],
        )
        newest = sorted(self.coins.values(), key=lambda coin: -coin["seen"])
        self.unnamed.extend(coin["mint"] for coin in newest if not coin["name"])
        self.unpictured.extend(coin["mint"] for coin in newest if coin["picture"] is None)
        self.is_new = True

    # --- what to ask ---

    def plan(self, settings: dict) -> dict:
        """What to do next: ``calls`` to make at once, then ``wait`` seconds."""
        now = self.now()
        rpc = settings["rpc"] or PUBLIC_RPC
        if rpc != self.rpc:
            # Another endpoint: what went wrong with the last one says nothing of it.
            self.rpc, self.waits, self.wait_until = rpc, 0.0, 0.0
        self.with_pictures = settings["pictures"]
        if settings["restarts"] != self.restarts:
            self.restarts, self.slot, self.is_new = settings["restarts"], settings["start"], True
            self.read.clear()
        if now < self.wait_until:
            return {"calls": [], "wait": min(1.0, self.wait_until - now)}

        public = host_of(self.rpc) == host_of(PUBLIC_RPC)
        rate = min(settings["rate"], PUBLIC_RATE) if public else settings["rate"]
        most = 1 if public else AT_ONCE
        self.allowed = min(float(most), self.allowed + (now - self.allowed_at) * rate)
        self.allowed_at = now

        calls = []
        newest = self.tip - BEHIND
        if now - self.tip_at > (0.4 if self.slot >= newest else 2.0):
            calls.append(self._call("getSlot", [{"commitment": "confirmed"}]))
        if self.tip:
            self.slot = self.slot or newest
            unread = (slot for slot in range(self.slot, newest + 1) if slot not in self.read)
            for slot in unread:
                if self.allowed < 1:
                    break
                self.allowed -= 1
                calls.append(self._block(slot))
        if self.unnamed and now - self.names_at > NAMES_EVERY:
            self.names_at = now
            mints = [self.unnamed.popleft() for _ in range(min(NAMES, len(self.unnamed)))]
            calls.append(self._call("getMultipleAccounts", [mints, {"encoding": "jsonParsed"}]))
        return {"calls": calls, "wait": 0.05 if calls else 0.25}

    def _call(self, method: str, params: list) -> dict:
        self.totals["calls"] += 1
        return {"url": self.rpc, "method": method, "params": params, "sent": self.now()}

    def _block(self, slot: int) -> dict:
        how = {
            "commitment": "confirmed",
            "encoding": "json",
            "transactionDetails": "full",
            "rewards": False,
            "maxSupportedTransactionVersion": 1,
        }
        return self._call("getBlock", [slot, how])

    # --- what came back ---

    def answer(self, call: dict, reply: dict) -> None:
        """Take in the JSON-RPC response to a call."""
        method, error, result = call["method"], reply.get("error"), reply.get("result")
        self.latencies.append((self.now() - call["sent"]) * 1000)
        if method == "getBlock" and error and error["code"] in NOT_YET and self.missing < PATIENCE:
            self.missing += 1
            self.wait_until = self.now() + 0.4
        elif error and not (method == "getBlock" and error["code"] in NO_BLOCK | NOT_YET):
            self.failed(call, f"{error['code']} {error['message']}")
        else:
            self.waits = 0.0
            self.is_new = True
            if method == "getSlot":
                self.tip, self.tip_at = result, self.now()
            elif method == "getBlock":
                self._take_block(call["params"][0], result)
            else:
                self._take_names(call["params"][0], result["value"])

    def failed(self, call: dict, error: str) -> None:
        """A call failed: note why, and wait, a second at first and twice as long each time, up to 30."""
        # A caught error comes as a text that has the error itself.
        raised = getattr(error, "exception", None)
        why = f"{type(raised).__name__}: {raised}" if raised else str(error)
        now = self.now()
        if re.search(r"\b429\b|too many requests|rate.?limit", why, re.IGNORECASE):
            self.limited_at = now
        self.waits = min(30.0, self.waits * 2 or 1.0)
        self.wait_until = now + self.waits
        self.totals["errors"] += 1
        self._count("errors")
        slot = call["params"][0] if call["method"] == "getBlock" else 0
        self.errors.appendleft(
            {"t": now, "call": call["method"], "slot": slot, "message": _without_keys(why)}
        )
        if call["method"] == "getMultipleAccounts":
            self.unnamed.extend(call["params"][0])
        self.is_new = True

    def _take_block(self, slot: int, block: dict | None) -> None:
        if slot < self.slot or slot in self.read:
            # It was asked for before a start over.
            return
        self.missing = 0
        self.read.add(slot)
        while self.slot in self.read:
            self.read.discard(self.slot)
            self.slot += 1
        if block is None:
            return
        decoded = decode_block(block, slot)
        self.block_time = decoded["time"] or self.block_time
        self.totals["blocks"] += 1
        self.totals["transactions"] += decoded["txs"]
        self._count("blocks")
        take = {
            "create": self._launch,
            "trade": self._trade,
            "complete": self._graduate,
            "migrate": self._migrate,
        }
        for event in decoded["events"]:
            take[event["kind"]](event)

    def _take_names(self, mints: list[str], accounts: list) -> None:
        """What the accounts of mints say of coins that were launched before the sync saw them, and of quotes."""
        for mint, account in zip(mints, accounts, strict=True):
            data = (account or {}).get("data")
            info = data["parsed"]["info"] if isinstance(data, dict) else {}
            named = [
                one["state"]
                for one in info.get("extensions", [])
                if one["extension"] == "tokenMetadata"
            ]
            said = named[0] if named else {}
            if mint in self.quotes and info:
                self.quotes[mint] = [_plain(said.get("symbol"), 10) or mint[:4], info["decimals"]]
                for coin in self.coins.values():
                    if coin["quote"] == mint:
                        self._price(coin)
            if mint in self.coins and info:
                coin = self.coins[mint]
                coin["supply"] = int(info["supply"])
                if said:
                    self._name(coin, said)
                self._price(coin)

    def _name(self, coin: dict, said: dict) -> None:
        coin["name"], coin["symbol"] = _plain(said["name"], 64), _plain(said["symbol"], 16)
        coin["about"] = said["uri"][:300]

    # --- what happens on the chain ---

    def _coin(self, mint: str, quote: str, at: int) -> dict:
        if mint not in self.coins:
            self.coins[mint] = new_coin(mint, quote, at)
            self.unnamed.append(mint)
            self.unpictured.append(mint)
        self.new_coins.add(mint)
        return self.coins[mint]

    def _quote(self, mint: str) -> tuple[str, int]:
        """The symbol and the decimals of a quote. A guess until it is looked up."""
        if mint in QUOTES:
            return QUOTES[mint]
        if mint not in self.quotes:
            self.quotes[mint] = [mint[:4], 6]
            self.unnamed.append(mint)
        return tuple(self.quotes[mint])

    def _price(self, coin: dict) -> None:
        _, decimals = self._quote(coin["quote"])
        quote, coins = coin["virtual"]
        coin["price"] = curve.price(quote, coins, decimals)
        coin["cap"] = curve.market_cap(quote, coins, coin["supply"], decimals)
        coin["progress"] = 1.0 if coin["complete"] else curve.progress(coin["real"][1])
        self.new_coins.add(coin["mint"])

    def _launch(self, event: dict) -> None:
        mint = event["mint"]
        coin = self.coins[mint] = new_coin(mint, event["quote"], event["ts"])
        self._name(coin, event)
        coin["creator"], coin["created"], coin["signature"] = (
            event["creator"],
            event["ts"],
            event["sig"],
        )
        coin["supply"] = event["supply"] or curve.SUPPLY
        coin["virtual"], coin["real"] = (event["vquote"], event["vtok"]), (0, event["rtok"])
        self._price(coin)
        coin["first_cap"] = coin["cap"]
        self.unpictured.appendleft(mint)
        self.totals["launches"] += 1
        self.launches.appendleft({"mint": mint, "t": event["ts"]})

    def _trade(self, event: dict) -> None:
        mint, at, trader = event["mint"], event["ts"], event["user"]
        coin = self._coin(mint, event["quote"], at)
        _, decimals = self._quote(event["quote"])
        side, amount = "buy" if event["buy"] else "sell", event["qamount"] / 10**decimals
        coin["quote"], coin["creator"] = event["quote"], coin["creator"] or event["creator"]
        coin["virtual"], coin["real"] = (
            (event["vquote"], event["vtok"]),
            (event["rquote"], event["rtok"]),
        )
        self._price(coin)
        coin["first_cap"] = coin["first_cap"] or coin["cap"]
        coin["buys" if event["buy"] else "sells"] += 1
        coin["bought" if event["buy"] else "sold"] += amount
        coin["volume"] += amount
        coin["last"], coin["last_side"] = at, side
        traders = self.traders.setdefault(mint, set())
        traders.add(trader)
        # After a restart it holds only those of the trades that are kept.
        coin["traders"] = max(coin["traders"], len(traders))

        trade = {"t": at, "side": side, "amount": amount, "cap": coin["cap"], "trader": trader}
        rows = self.trades.setdefault(mint, [])
        rows.insert(0, trade | {"coins": event["tokens"] / 10**curve.TOKEN_DECIMALS})
        del rows[TRADES:]
        self._candle(mint, at, coin["cap"], amount)
        self.new_trades.add(mint)

        self.totals["trades"] += 1
        self.totals["buys" if event["buy"] else "sells"] += 1
        self._count("trades")
        # What all coins have in common is in SOL, so one with another quote is not in it.
        if event["quote"] in SOLS:
            self.totals["volume"] += amount
            self._count("volume", amount)
            self.latest.appendleft(trade | {"mint": mint, "number": self.totals["trades"]})

    def _candle(self, mint: str, at: int, cap: float, amount: float) -> None:
        """Into the candle of its minute: ``[time, open, close, low, high, volume]``."""
        minute, rows = at // 60 * 60, self.candles.setdefault(mint, [])
        if not rows or rows[-1][0] != minute:
            opened = rows[-1][2] if rows else cap
            rows.append([minute, opened, opened, opened, opened, 0.0])
            del rows[:-CANDLES]
        candle = rows[-1]
        candle[2], candle[3], candle[4] = cap, min(candle[3], cap), max(candle[4], cap)
        candle[5] += amount

    def _graduate(self, event: dict) -> None:
        coin = self._coin(event["mint"], SOL, event["ts"])
        if not coin["complete"]:
            coin["complete"], coin["progress"] = True, 1.0
            self.totals["graduations"] += 1

    def _migrate(self, event: dict) -> None:
        self._graduate(event)
        coin = self.coins[event["mint"]]
        if not coin["pool"]:
            coin["pool"] = event["pool"]
            self.totals["migrations"] += 1

    # --- pictures ---

    def next_picture(self) -> dict:
        """The coin whose metadata to read next, ``{mint, url}``, the newest launch first. ``{}`` while there is none."""
        now = self.now()
        if not self.with_pictures or now - self.picture_at < PICTURE_EVERY:
            return {}
        while self.unpictured:
            coin = self.coins.get(self.unpictured.popleft())
            url = gateway_url(coin["about"]) if coin else ""
            if url:
                self.picture_at = now
                return {"mint": coin["mint"], "url": url}
            if coin:
                coin["picture"] = ""
        return {}

    def picture(self, asked: dict, said: object) -> None:
        """Keep the address of the picture that the metadata of a coin names."""
        coin = self.coins.get(asked["mint"])
        if coin:
            coin["picture"] = gateway_url(said.get("image") if isinstance(said, dict) else "")
            self.new_coins.add(coin["mint"])

    def no_picture(self, asked: dict) -> None:
        """The gateway did not give it. It is not asked for again, and the next one waits a while."""
        self.picture(asked, {})
        self.picture_at = self.now() + PICTURE_PAUSE

    # --- how it is doing ---

    def _count(self, what: str, by: float = 1.0) -> None:
        self.window[what] = self.window.get(what, 0.0) + by

    def _measure(self, now: float) -> None:
        """A point of the metrics: what happened since the last one, by the second or by the minute."""
        seconds, seen, times = now - self.measured, self.window, self.latencies
        # Launches are few, so theirs are of the last five minutes on the chain.
        launched = sum(self.block_time - launch["t"] <= 300 for launch in self.launches)
        self.rates = {
            "blocks": seen.get("blocks", 0.0) / seconds,
            "trades": seen.get("trades", 0.0) / seconds,
            "launches": launched / 5,
            "volume": seen.get("volume", 0.0) * 60 / seconds,
            "errors": seen.get("errors", 0.0) * 60 / seconds,
            "latency": sum(times) / len(times) if times else 0.0,
            "lag": self._lag(),
        }
        self.point = [[int(now), self.rates]]
        self.window, self.latencies, self.measured = {}, [], now
        self.is_new = True

    def _lag(self) -> int:
        return max(0, self.tip - self.slot) if self.tip and self.slot else 0

    def _forget(self, now: float) -> None:
        """Let the coins go that nobody trades any more."""
        self.forgot = now
        since = self.block_time - KEEP_HOURS * 3600
        by_trade = sorted(self.coins.values(), key=lambda coin: coin["last"] or coin["seen"])
        over = len(by_trade) - KEEP_COINS
        for at, coin in enumerate(by_trade):
            if at >= over and (coin["last"] or coin["seen"]) >= since:
                break
            mint = coin["mint"]
            for held in (self.coins, self.trades, self.candles, self.traders):
                held.pop(mint, None)
            self.gone.append(mint)

    def _stats(self) -> dict:
        now, lag = self.now(), self._lag()
        if now < self.wait_until and self.waits:
            status = "waiting"
        elif not self.tip:
            status = "starting"
        else:
            status = "live" if lag <= KEEPS_UP else "behind"
        return {
            "status": status,
            "slot": self.slot,
            "tip": self.tip,
            "lag": lag,
            "seconds_behind": max(0, int(now - self.block_time)) if self.block_time else 0,
            "rpc": host_of(self.rpc),
            "public": host_of(self.rpc) == host_of(PUBLIC_RPC),
            "limited": now - self.limited_at < 60,
            "wait": self.waits,
            "started": self.started,
            "coins": len(self.coins),
            "totals": dict(self.totals),
            "rates": self.rates,
        }

    # --- what is new ---

    def _ranking(self) -> dict[str, list[dict]]:
        # Only those paired with SOL can be compared.
        coins = [coin for coin in self.coins.values() if coin["quote"] in SOLS]
        fields = (
            "mint",
            "name",
            "symbol",
            "created",
            "cap",
            "first_cap",
            "progress",
            "volume",
            "buys",
            "sells",
            "last",
            "last_side",
        )
        return {
            order: [
                {field: coin[field] for field in fields}
                for coin in heapq.nlargest(RANKED, filter(belongs, coins), key=by)
            ]
            for order, (belongs, by) in ORDERS.items()
        }

    def _with_names(self, rows: deque[dict], *fields: str) -> list[dict]:
        """``rows`` with what is known of their coins by now, as a name may come after a trade."""
        return [
            row | {field: self.coins.get(row["mint"], row).get(field) or "" for field in fields}
            for row in rows
        ]

    def changes(self) -> dict:
        """What to write, by the slot of :class:`~.state.Market` it goes to. ``{}`` when nothing is new, or it is too soon."""
        now = self.now()
        if now - self.wrote_at < WRITE_EVERY:
            return {}
        if now - self.measured >= MEASURE_EVERY:
            self._measure(now)
        if now - self.forgot >= FORGET_EVERY:
            self._forget(now)
        if not (self.is_new or self.new_coins):
            return {}
        self.latest = deque(self._with_names(self.latest, "symbol"), LATEST)
        self.launches = deque(
            self._with_names(self.launches, "name", "symbol", "creator", "picture"), LAUNCHES
        )
        whole = {
            "ranking": self._ranking(),
            "latest": list(self.latest),
            "launches": list(self.launches),
            "errors": list(self.errors),
            "quotes": dict(self.quotes),
            "stats": self._stats(),
            "position": {
                "slot": self.slot,
                "restarts": self.restarts,
                "block_time": self.block_time,
            },
        }
        new = {
            "coins": [[mint, self.coins[mint]] for mint in self.new_coins if mint in self.coins],
            "trades": [
                [mint, self.trades[mint]] for mint in self.new_trades if mint in self.trades
            ],
            "candles": [
                [mint, self.candles[mint]] for mint in self.new_trades if mint in self.candles
            ],
            "metrics": self.point,
            "gone": self.gone,
            "whole": {name: held for name, held in whole.items() if held != self.written.get(name)},
        }
        self.written, self.wrote_at = whole, now
        self._fresh()
        return new
