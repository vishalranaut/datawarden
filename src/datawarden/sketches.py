"""Single-pass probabilistic sketches: HyperLogLog and Reservoir Sampling."""
from __future__ import annotations

import hashlib
import math
import random
from typing import Any


class HyperLogLog:
    """HyperLogLog cardinality estimator with small-range linear counting correction."""

    def __init__(self, precision: int = 10) -> None:
        if not (4 <= precision <= 16):
            raise ValueError("precision must be in [4, 16]")
        self.p = precision
        self.m = 1 << precision
        self.registers = [0] * self.m
        if self.m == 16:
            self._alpha = 0.673
        elif self.m == 32:
            self._alpha = 0.697
        elif self.m == 64:
            self._alpha = 0.709
        else:
            self._alpha = 0.7213 / (1.0 + 1.079 / self.m)

    @staticmethod
    def _hash64(value: Any) -> int:
        digest = hashlib.blake2b(str(value).encode("utf-8"), digest_size=8).digest()
        return int.from_bytes(digest, "big")

    def add(self, value: Any) -> None:
        h = self._hash64(value)
        idx = h >> (64 - self.p)
        w = (h << self.p) & ((1 << 64) - 1)
        # Count leading zeros in remaining (64 - p) bits + 1
        max_bits = 64 - self.p
        if w == 0:
            rho = max_bits + 1
        else:
            rho = (64 - w.bit_length()) + 1
            if rho > max_bits + 1:
                rho = max_bits + 1
        if rho > self.registers[idx]:
            self.registers[idx] = rho

    def count(self) -> int:
        inv_sum = sum(2.0 ** (-r) for r in self.registers)
        raw = self._alpha * (self.m ** 2) / inv_sum
        if raw <= 2.5 * self.m:
            zeros = self.registers.count(0)
            if zeros > 0:
                return round(self.m * math.log(self.m / zeros))
        return round(raw)


class ReservoirSampler:
    """Bounded-memory uniform stream sampler (Algorithm R)."""

    def __init__(self, capacity: int, *, seed: int = 42) -> None:
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self.capacity = capacity
        self._rng = random.Random(seed)
        self._items: list[float] = []
        self._seen = 0

    def add(self, value: float) -> None:
        self._seen += 1
        if len(self._items) < self.capacity:
            self._items.append(value)
        else:
            j = self._rng.randrange(self._seen)
            if j < self.capacity:
                self._items[j] = value

    @property
    def sample(self) -> list[float]:
        return list(self._items)

    def quantile(self, q: float) -> float:
        if not self._items:
            raise ValueError("Empty reservoir")
        s = sorted(self._items)
        idx = min(len(s) - 1, max(0, int(q * (len(s) - 1))))
        return s[idx]
