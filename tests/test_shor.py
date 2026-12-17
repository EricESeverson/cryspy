"""Tests for cryspy/shor.py (issue #63)."""

import pytest

from cryspy import prng
from cryspy.shor import _shor, factor_shor, _period_from_measurement


def order(g, n):
    r, x = 1, g % n
    while x != 1:
        x, r = x * g % n, r + 1
    return r


def test_continued_fractions_by_hand():
    # Q = 256, r = 4: the peaks are at y = 0, 64, 128, 192.
    assert _period_from_measurement(64, 256, 7, 15) == 4   # 64/256 = 1/4
    assert _period_from_measurement(192, 256, 7, 15) == 4  # 3/4
    assert _period_from_measurement(128, 256, 7, 15) is None  # 1/2: only r/2 shows
    assert _period_from_measurement(0, 256, 7, 15) is None


@pytest.mark.parametrize("g, n", [(7, 15), (2, 21), (2, 33), (3, 91), (5, 2033), (3, 2047)])
def test_shor_finds_the_period_often(g, n):
    prng.seed(1)
    results = [_shor(g, n) for _ in range(40)]
    r = order(g, n)
    assert all(x is None or x == r for x in results)  # never a wrong period
    assert results.count(r) >= 4  # one run succeeds about phi(r)/r of the time


@pytest.mark.parametrize("g, n", [(2, 10403), (3, 52961), (2, 99221)])
def test_shor_big_n_uses_the_formula_sampler(g, n):
    prng.seed(2)
    results = [_shor(g, n) for _ in range(40)]
    r = order(g, n)
    assert all(x is None or x == r for x in results)
    assert results.count(r) >= 4  # one run succeeds about phi(r)/r of the time


@pytest.mark.parametrize("n", [15, 21, 33, 35, 51, 55, 77, 85, 91, 95,
                               2033, 2047, 10403, 52961, 99221])
def test_factor_shor_finds_a_factor(n):
    prng.seed(3)
    d = factor_shor(n)
    assert d is not None and 1 < d < n and n % d == 0


def test_even_and_prime():
    assert factor_shor(98) == 2
    prng.seed(4)
    assert factor_shor(97, max_attempts=10) is None
