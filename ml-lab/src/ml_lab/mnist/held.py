"""Asking an object that a program holds with ``nu.Bind``, such as a model.

Its methods are plain Python and may take long, so each call is on a thread: what else the program
does goes on meanwhile.
"""

from __future__ import annotations

import asyncio

import nu


__all__ = ["Ask", "Do"]


async def _call(held: object, method: str, *args: object) -> object:
    return await asyncio.to_thread(getattr(held, method), *args)


#: ``Ask(FabricRef(Reader), "classify", pixels)``: what the method returns. It changes nothing.
Ask = nu.host(_call, name="Ask")

#: The same for a method that changes the object.
Do = nu.host(_call, name="Do", base=nu.ScalarAction, mutates=frozenset({0}))
