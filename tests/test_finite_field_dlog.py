"""Tests for cryspy/finite_field/dlog.py (issue #71)."""

import random
from itertools import product

import pytest

from cryspy import discrete_log as int_dlog
from cryspy.finite_field import (FiniteField, Polynomial, dlog_pohlig_hellman_iterative,
                                 dlog_slow, dlog_window, order_of)

P = Polynomial


def nonzero_elements(F):
    for coeffs in product(range(F.p), repeat=F.n):
        a = F.element(list(coeffs))
        if a.deg() != -1:
            yield a


SMALL = {
    "F4": FiniteField(2, P([1, 1, 1])),
    "F8": FiniteField(2, P([1, 1, 0, 1])),
    "F9": FiniteField(3, P([1, 0, 1])),
}


@pytest.mark.parametrize("name", SMALL)
def test_window_matches_slow_on_every_pair(name):
    F = SMALL[name]
    elements = list(nonzero_elements(F))
    for g in elements:
        for h in elements:
            expected = dlog_slow(F, g, h)
            assert dlog_window(F, g, h) == expected, (g.coeffs, h.coeffs)
            assert dlog_pohlig_hellman_iterative(F, g, h) == expected, (g.coeffs, h.coeffs)
            if expected is not None:
                assert F.power(g, expected).coeffs == h.coeffs


def test_issue_examples():
    F = FiniteField(2, P([1, 1, 0, 1]))
    a = F.element([0, 1])
    assert dlog_window(F, a, F.element([0, 1, 1])) == 4
    assert dlog_window(F, a, F.element([1])) == 0

    F = FiniteField(3, P([1, 0, 1]))
    b = F.element([0, 1])
    assert dlog_window(F, b, F.element([2]), order=4) == 2
    assert dlog_window(F, b, F.element([2])) == 2
    assert dlog_window(F, b, F.element([1, 1])) is None


def test_zero_inputs():
    F = SMALL["F8"]
    for solver in (dlog_slow, dlog_window, dlog_pohlig_hellman_iterative):
        with pytest.raises(ValueError):
            solver(F, F.element([0]), F.element([1]))
        with pytest.raises(ValueError):
            solver(F, F.element([0, 1]), F.element([0]))
    # zero in disguise: x^3 + x + 1 is 0 in this field
    with pytest.raises(ValueError):
        dlog_window(F, F.element([0, 1]), P([1, 1, 0, 1]))


def test_noncanonical_representatives():
    F = SMALL["F8"]                            # x^3 = x + 1
    a = P([0, 1])
    h = P([0, 1, 1, 2, 0, 4])                  # coefficients not reduced mod 2, degree too high
    expected = dlog_slow(F, a, F.element(h.coeffs))
    assert expected is not None
    assert dlog_window(F, a, h) == expected
    assert dlog_window(F, P([0, 1, 0, 0, 0, 0, 0, 1]), F.element([1])) == 0   # x^7 = 1


def test_invalid_orders():
    F = SMALL["F9"]
    b = F.element([0, 1])                      # order 4
    for bad in (0, -4, 3, 2.0):
        with pytest.raises(ValueError):
            dlog_window(F, b, F.element([2]), order=bad)


def test_supplied_multiple_of_the_order():
    F = SMALL["F9"]
    b = F.element([0, 1])                      # order 4; 8 is a multiple
    assert dlog_window(F, b, F.element([2]), order=8) == 2
    assert dlog_window(F, b, F.element([1, 1]), order=8) is None


def test_order_of():
    F = SMALL["F9"]
    assert order_of(F, F.element([0, 1])) == 4
    assert order_of(F, F.element([2])) == 2
    assert order_of(F, F.element([1])) == 1
    assert order_of(F, F.element([1, 1])) == 8    # 1 + b generates F_9^*


@pytest.mark.parametrize("p", [11, 101, 1009])
def test_degree_one_field_agrees_with_integer_dlog(p):
    # F_p as polynomials mod x: every element is a constant
    F = FiniteField(p, P([0, 1]))
    random.seed(p)
    for _ in range(30):
        g, h = random.randrange(1, p), random.randrange(1, p)
        x = dlog_window(F, F.element([g]), F.element([h]))
        y = int_dlog.dlog_window(g, h, p)
        assert (x is None) == (y is None)
        if x is not None:
            assert pow(g, x, p) == h and pow(g, y, p) == h
            n = int_dlog.order_of(g, p)
            assert x % n == y % n


def test_bigger_field_known_exponents():
    # F_(2^16) with x^16 + x^5 + x^3 + x^2 + 1; 2^16 - 1 = 3 * 5 * 17 * 257
    f = [0] * 17
    for e in (16, 5, 3, 2, 0):
        f[e] = 1
    F = FiniteField(2, P(f))
    g = F.element([0, 1])
    n = order_of(F, g)
    random.seed(4)
    for _ in range(10):
        x = random.randrange(n)
        h = F.power(g, x)
        assert dlog_window(F, g, h) == x
        assert dlog_pohlig_hellman_iterative(F, g, h) == x
