"""The worked examples on the Shor's algorithm visualizer (visualizers/shor/),
checked against cryspy/shor.py.

The quantum measurement is random, so these tests fix the measured y where a
step depends on it, and otherwise check the classical arithmetic exactly.
"""
from math import gcd

import pytest

from cryspy.shor import _period_from_measurement, _register_size


def order(g, n):
    r, x = 1, g % n
    while x != 1:
        x, r = x * g % n, r + 1
    return r


def test_n21_register_sizes():
    # Both registers satisfy Q >= N^2 = 441: shor.py uses 2 * bit length
    # = 10 qubits (Q = 1024); the visualizer uses the smallest, Q = 2^9 = 512.
    assert 2 ** _register_size(21) == 1024
    assert 1024 >= 21 ** 2 and 512 >= 21 ** 2 > 256


def test_n21_g2_with_this_files_register():
    # Q = 1024: y = 171 is next to 1024/6 = 170.67; convergents 1/5, 1/6.
    assert _period_from_measurement(171, 1024, 2, 21) == 6


def test_n21_g2_from_y_to_factors():
    # The visualizer's first render: Q = 512, y = 85.
    assert order(2, 21) == 6
    # y = 85 is next to 1 * Q/r = 512/6 = 85.33; 85/512 has convergent 1/6.
    assert _period_from_measurement(85, 512, 2, 21) == 6
    x = pow(2, 3, 21)
    assert x == 8
    assert (gcd(x - 1, 21), gcd(x + 1, 21)) == (7, 3)


def test_n21_y342_gives_a_divisor_of_r():
    # y = 342 is next to 4 * Q/r; 4/6 reduces to 2/3, so the convergent's
    # denominator is 3, and 2^3 = 8 is not 1 mod 21. This file's code then
    # reports no period (the visualizer goes on to try 2 * 3 = 6).
    assert pow(2, 3, 21) == 8
    assert _period_from_measurement(342, 512, 2, 21) is None
    assert pow(2, 2 * 3, 21) == 1


def test_n91_g2_worked_example():
    assert order(2, 91) == 12
    assert 2 ** 12 == 45 * 91 + 1
    x = pow(2, 6, 91)
    assert x == 64
    assert (gcd(63, 91), gcd(65, 91)) == (7, 13)
    # Check with the factors (CRT): the order of 2 is 3 mod 7 and 12 mod 13.
    assert (order(2, 7), order(2, 13)) == (3, 12)


@pytest.mark.parametrize("n, r", [(2033, 954), (2047, 11)])
def test_g2_fails_on_the_test_numbers(n, r):
    assert order(2, n) == r
    if r % 2 == 1:
        return  # 2047 = 2^11 - 1: the order of 2 is 11, odd
    assert pow(2, r // 2, n) == n - 1  # 2033: 2^477 = -1 (mod 2033)


@pytest.mark.parametrize("n, r, factors", [(2033, 954, {19, 107}), (2047, 88, {23, 89})])
def test_g3_works_on_the_test_numbers(n, r, factors):
    assert order(3, n) == r
    x = pow(3, r // 2, n)
    assert x not in (1, n - 1)
    assert {gcd(x - 1, n), gcd(x + 1, n)} == factors
