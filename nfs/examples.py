"""Worked runs of the number field sieve.

    python -m nfs.examples briggs    # n = 45113, every step printed
    python -m nfs.examples gnfs 30   # random 30-digit semiprime, base-m polynomial
    python -m nfs.examples walk      # SNFS on an open number from the Powers of Ten Walk
"""
import random
import sys

from .factor_bases import _is_prime
from .nfs import factor
from .polynomials import base_m, power_form


def briggs():
    """The example from Matthew Briggs, An Introduction to the General
    Number Field Sieve (1998): n = 45113, m = 31, f = x^3 + 15x^2 + 29x + 8."""
    f, m = base_m(45113, 3, m=31)
    return factor(45113, f, m, B=100, A=1000, chars=10, show_relations=10)


def gnfs(digits=30, seed=None):
    """GNFS on a random semiprime with two factors of about digits/2 digits."""
    rng = random.Random(seed)

    def random_prime(k):
        while True:
            p = rng.randrange(10 ** (k - 1), 10 ** k)
            if _is_prime(p):
                return p

    n = random_prime(digits // 2) * random_prime(digits - digits // 2)
    f, m = base_m(n, 3)
    B = {20: 2000, 25: 5000, 30: 15000, 35: 25000, 40: 40000}.get(digits, 40000)
    A = {20: 50000, 25: 100000, 30: 200000, 35: 500000, 40: 1000000}.get(digits, 1000000)
    return factor(n, f, m, B=B, A=A, chars=30)


def walk():
    """10^38 + 28 = 4 * 25000000000000000000000000000000000007, by SNFS.
    (The walk's p - 1 run had already split this one, so the answer can be
    checked against results-after-pr47.json in cryspy PR #48.)"""
    n = 25000000000000000000000000000000000007
    f, m = power_form(10, 38, 28, 4)        # f = x^4 + 2800, m = 10^10
    return factor(n, f, m, B=20000, A=500000, chars=30)


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "briggs"
    if which == "briggs":
        briggs()
    elif which == "gnfs":
        gnfs(int(sys.argv[2]) if len(sys.argv) > 2 else 30)
    elif which == "walk":
        walk()
    else:
        print(__doc__)
