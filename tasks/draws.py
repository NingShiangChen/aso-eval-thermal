"""Seeded draws that anyone can recompute (no hand-picking).

Every draw comes from SHA-256 over ``"<seed>|<stream>|<counter>"``; the first
eight bytes are read as an integer and reduced to the range by rejection, so
that no value is favoured. Nothing depends on the random-number generator of a
Python version. Every draw is written to a log: stream, counter, purpose, size
of the range and result.
"""

from __future__ import annotations

import hashlib
from typing import Any, Sequence, TypeVar

T = TypeVar("T")
_SPAN = 2 ** 64


class Stream:
    """One named sequence of draws from a seed."""

    def __init__(self, seed: str, name: str, log: list[dict[str, Any]]) -> None:
        if not seed or "|" in name:
            raise ValueError("a stream needs a non-empty seed and a name without '|'.")
        self._seed, self._name, self._log = seed, name, log
        self._counter = 0

    def _block(self) -> int:
        text = f"{self._seed}|{self._name}|{self._counter}".encode("utf-8")
        self._counter += 1
        return int.from_bytes(hashlib.sha256(text).digest()[:8], "big")

    def integer(self, n: int, purpose: str) -> int:
        """A uniform integer in ``0 .. n-1``."""
        if n < 1:
            raise ValueError(f"cannot draw from an empty range ({purpose}).")
        limit = (_SPAN // n) * n
        first = self._counter
        x = self._block()
        while x >= limit:
            x = self._block()
        result = x % n
        self._log.append({"stream": self._name, "counter": first, "purpose": purpose,
                          "range": n, "result": result})
        return result

    def choice(self, items: Sequence[T], purpose: str) -> T:
        return items[self.integer(len(items), purpose)]

    def sample(self, items: Sequence[T], k: int, purpose: str) -> list[T]:
        """``k`` distinct items, in the order drawn."""
        pool = list(items)
        if k > len(pool):
            raise ValueError(f"cannot draw {k} of {len(pool)} ({purpose}).")
        out = []
        for i in range(k):
            out.append(pool.pop(self.integer(len(pool), f"{purpose} [{i + 1} of {k}]")))
        return out

    def decimal(self, lo: float, hi: float, decimals: int, purpose: str) -> float:
        """A uniform value on the grid of ``decimals`` places in ``[lo, hi]``."""
        scale = 10 ** decimals
        a, b = round(lo * scale), round(hi * scale)
        return (a + self.integer(b - a + 1, purpose)) / scale

    def permutation(self, items: Sequence[T], purpose: str) -> list[T]:
        return self.sample(items, len(items), purpose)
