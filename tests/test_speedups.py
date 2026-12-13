import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest

from cryspy.number_theory import find_gen, next_prime, primes_under
from cryspy.factoring import is_smooth
from cryspy.speedups import (SquareFinder, dlog_index_calculus_fast,
                             factor_qs_fast, is_smooth_fast, lift_root,
                             sqrt_mod_prime, square_roots_mod_wheel)


def test_tonelli_shanks_matches_trying_every_r():
    for q in primes_under(600):
        for a in range(q):
            assert sqrt_mod_prime(a, q) == sorted(set(square_roots_mod_wheel(a, q)))


def test_lift_root():
    n, q = 10 ** 20 + 39, 13
    for r in sqrt_mod_prime(n, q):
        r2 = lift_root(n, q, 1, r)
        assert (r2 * r2 - n) % q ** 2 == 0
        r3 = lift_root(n, q, 2, r2)
        assert (r3 * r3 - n) % q ** 3 == 0


def test_is_smooth_fast_agrees():
    primes = primes_under(50)
    for a in range(1, 5000):
        assert is_smooth_fast(a, primes) == is_smooth(a, primes)


def test_square_finder():
    f = SquareFinder()
    assert f.add(0b011) is None
    assert f.add(0b110) is None
    assert f.add(0b101) == 0b111


SEMIPRIMES = [(1000003, 1000033), (10 ** 9 + 7, 10 ** 9 + 9),
              (100000000003, 1000000000039), (10 ** 14 + 31, 10 ** 15 + 37)]


@pytest.mark.parametrize("p,q", SEMIPRIMES)
@pytest.mark.parametrize("kw", [{}, {"powers": False}, {"roots": "wheel"},
                                {"small": 0}, {"numpy": False, "width": 1 << 14}],
                         ids=lambda kw: ",".join(kw) or "default")
def test_qs_fast(p, q, kw):
    assert factor_qs_fast(p * q, **kw) in (p, q)


def test_qs_fast_small_and_special():
    assert factor_qs_fast(91) in (7, 13)
    assert factor_qs_fast((10 ** 9 + 7) ** 2) == 10 ** 9 + 7
    assert factor_qs_fast(1000003) is None                 # prime, below the sieve sizes
    assert factor_qs_fast(next_prime(10 ** 20)) is None


def test_qs_fast_resume(tmp_path):
    p, q = 10 ** 14 + 31, 10 ** 15 + 37
    path = str(tmp_path / "rel.jsonl")
    assert factor_qs_fast(p * q, save=path) in (p, q)
    assert factor_qs_fast(p * q, save=path) in (p, q)     # starts from the saved relations


@pytest.mark.parametrize("step", ["multiply", "random"])
def test_index_calculus_fast(step):
    p = next_prime(10 ** 10)
    g = find_gen(p)
    for h in (67, 2, p - 1):
        x = dlog_index_calculus_fast(g, h, p, step=step)
        assert pow(g, x, p) == h
