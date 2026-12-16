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


@pytest.mark.parametrize("relations", ["random", "halves", "sieve"])
@pytest.mark.parametrize("digits", [8, 12])
def test_index_calculus_relation_modes(relations, digits):
    p = next_prime(10 ** digits)
    g = find_gen(p)
    x = dlog_index_calculus_fast(g, 67, p, relations=relations, time_limit=15)
    assert x is not None and pow(g, x, p) == 67


@pytest.mark.parametrize("relations", ["halves", "sieve"])
def test_index_calculus_new_modes_spawn_and_prime_power(relations):
    p = 998244353          # p - 1 has a factor of 2**23
    g = 9                  # 3 generates, 9 does not
    h = pow(g, 12345, p)
    x = dlog_index_calculus_fast(g, h, p, relations=relations, cores=2, time_limit=15)
    assert x is not None and pow(g, x, p) == h
    assert dlog_index_calculus_fast(g, 3, p, relations=relations, time_limit=15) is None


def test_half_size_ratio():
    from math import isqrt
    from cryspy.speedups import _half_size_ratio

    p, g = 1009, 11
    for y in range(p - 1):
        a = pow(g, y, p)
        r, t = _half_size_ratio(a, p, isqrt(p))
        assert 0 < r <= isqrt(p)
        assert 0 < abs(t) <= isqrt(p)
        assert (a * t - r) % p == 0


def test_linear_sieve_agrees_with_exact_smoothness():
    import math
    import numpy as np
    from cryspy.speedups import _linear_sieve_hits

    primes = [2, 3, 5, 7]
    for intercept, slope in ((6, 12), (25, 10), (17, 20), (64, 1)):
        expected = [i for i in range(250) if is_smooth(intercept + slope * i, primes) is not None]
        actual = _linear_sieve_hits(intercept, slope, 250, primes,
                                     [math.log(q) for q in primes], np)
        assert actual == expected


@pytest.mark.parametrize("relations", ["random", "halves", "sieve"])
def test_index_calculus_checkpoint_and_saved_table(tmp_path, monkeypatch, relations):
    import json
    import sqlite3
    from cryspy import speedups

    p = next_prime(10 ** 8)
    g = find_gen(p)
    checkpoint = tmp_path / "relations.sqlite"
    collect = speedups._ic_batch

    def interrupted(task, settings=None):
        if task[0] > 0:
            raise KeyboardInterrupt
        return collect(task, settings)

    with monkeypatch.context() as patch:
        patch.setattr(speedups, "_ic_batch", interrupted)
        with pytest.raises(KeyboardInterrupt):
            speedups.index_calculus_table_fast(g, p, relations=relations, tries=10,
                                               save=checkpoint)
    with sqlite3.connect(checkpoint) as connection:
        assert connection.execute("SELECT number FROM batches").fetchall() == [(0,)]

    messages = []
    table = speedups.index_calculus_table_fast(g, p, relations=relations, tries=100,
                                                save=checkpoint, time_limit=15, log=messages.append)
    assert table is not None
    assert any("resumed" in message for message in messages)
    saved = json.loads((tmp_path / "relations.sqlite.table.json").read_text())
    assert saved["mode"] == relations
    assert {int(q): v for q, v in saved["logs"].items()} == table
    x = speedups.dlog_from_table(g, 67, p, saved)
    assert x is not None and pow(g, x, p) == 67
    with pytest.raises(ValueError, match="different"):
        speedups.index_calculus_table_fast(g, p, B=250, relations=relations,
                                           save=checkpoint, time_limit=15)
