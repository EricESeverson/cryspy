import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest

from cryspy.factoring import (factor_dixon, factor_dixon_near_sqrt,
                              factor_from_relations, factor_lehmer_sieve,
                              factor_p_minus_1, factor_quadratic_sieve,
                              find_squares, is_smooth, square_roots_mod)

NEW = [factor_p_minus_1, factor_lehmer_sieve, factor_dixon,
       factor_dixon_near_sqrt, factor_quadratic_sieve]

SMALL = [6, 9, 15, 21, 91, 299, 561, 697, 1003, 1649, 2329, 8051, 4861081,
         10 ** 10 + 79]


@pytest.mark.parametrize("f", NEW, ids=lambda f: f.__name__)
@pytest.mark.parametrize("n", SMALL)
def test_finds_a_factor(f, n):
    d = f(n)
    assert 1 < d < n and n % d == 0


@pytest.mark.parametrize("f", NEW[1:], ids=lambda f: f.__name__)
def test_prime(f):
    assert f(1000003) is None


def test_is_smooth():
    assert is_smooth(375, [2, 3, 5, 7]) == [0, 1, 3, 0]
    assert is_smooth(33, [2, 3, 5, 7]) is None


def test_board_relations():
    # 907^2, 2118^2, 549^2 mod 2329 are 5-smooth, and multiply to a square
    n, primes = 2329, [2, 3, 5]
    relations = [(x, is_smooth(x * x % n, primes)) for x in (907, 2118, 549)]
    assert list(find_squares(relations)) == [{0, 1, 2}]
    X, Y = 907 * 2118 * 549 % n, 2 ** 8 * 3 ** 2 * 5 % n
    assert X * X % n == Y * Y % n


def test_p_minus_1_smooth():
    p = 103951                          # p - 1 = 2 * 3^3 * 5^2 * 7 * 11
    q = 1000000007
    assert factor_p_minus_1(p * q) in (p, q)


def test_quadratic_sieve_bigger():
    p, q = 1000000007, 1000000009
    assert factor_quadratic_sieve(p * q) in (p, q)


def test_square_roots_mod():
    assert square_roots_mod(2026, 5) == [1, 4]      # 2026 = 1 mod 5
    assert square_roots_mod(2026, 11) == []         # 2026 = 2 mod 11
