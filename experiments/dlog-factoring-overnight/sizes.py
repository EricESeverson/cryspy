"""Input sizes in bits. Factoring runs were set up by digits of n = pq; the
inputs are reproducible (overnight.balanced with a fixed seed), so the exact
bit length of each n is recomputed here."""
from functools import lru_cache

from overnight import balanced

SEED = {"B": lambda d: d, "D": lambda d: 100 + d, "E": lambda d: 400 + d}


@lru_cache(maxsize=None)
def bits(fn, phase, size):
    if fn.startswith("dlog"):
        return size
    return balanced(size, SEED[phase](size)).bit_length()
