# Meme market

A live terminal over the meme coin market on Solana: every launch, every trade, and a page for every coin, read straight from the blocks of the chain. It only watches, it never trades.

![The page with all coins](docs/coins.png)

## Install

```sh
pip install "git+https://github.com/nustackdev/spaces#subdirectory=meme-market"
```

## Start

```sh
nuspace run my-space
```

Press `+` and pick **Meme market**. It starts to follow the chain at once, and goes on when no page is open. **Stop** on any of its pages ends that.

## What is in it

| Page | What |
| --- | --- |
| meme-market | The market at a glance: totals, the last few hundred trades, the newest coins |
| coins | Every coin by age, market cap, volume, progress or last trade, and the trades as they come |
| coin | One coin, the one in the address: its numbers, candles, trades and curve |
| monitor | The sync itself: blocks a second, how far behind, latency, errors |
| settings | The RPC endpoint, the pace, where to start, and whether pictures show |

Beside them is `sync`, the job that does the reading.

## What it asks, and whom

- **The RPC endpoint**, for blocks and the names of coins. Without one of your own it is the public one of Solana, at half a block a second, under its limits. The chain is faster than that, so the view falls behind, and says how far. **Start over** in the settings brings it back to the tip. With an endpoint of your own it keeps up.
- **An IPFS gateway**, for the pictures coins come with, only when you turn them on. Anyone can launch a coin, and some pictures are explicit. Until then each coin has a picture painted from its address.

Names and pictures come from strangers. They are shown as plain text and images, and no other address that a coin names is ever opened.

## The code

`recipes.py` makes the pages, `sync.py` is the job, `market.py` what it knows and does next, `state.py` what is kept, and `blocks/` what is drawn. A coin has no Cell of its own: the `coin` page reads it by the mint in its address, so opening one is as quick with thousands of coins as with one.
