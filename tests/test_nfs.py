"""Quick checks for the nfs folder (a few seconds in all)."""
import random

from nfs import base_m, factor, power_form
from nfs.polynomials import evaluate, roots_mod_p


def test_polynomials():
    f, m = base_m(45113, 3, m=31)
    assert f == [8, 29, 15, 1] and evaluate(f, m) == 45113
    f, m = power_form(10, 38, 28, 4)
    assert evaluate(f, m) % (10 ** 38 + 28) == 0
    for p in (101, 1009, 10007):
        assert roots_mod_p(f, p) == [r for r in range(p) if evaluate(f, r, p) == 0]


def test_briggs():
    f, m = base_m(45113, 3, m=31)
    assert factor(45113, f, m, B=100, A=1000, chars=10, verbose=False) in (197, 229)


def test_gnfs_20_digits():
    p, q = 4309371709, 3758633299
    f, m = base_m(p * q, 3)
    assert factor(p * q, f, m, B=2000, A=50000, chars=30, verbose=False) in (p, q)


def test_snfs_cofactor():
    # 10^24 + 1 = 17 * 58823529411764705882353; factor the cofactor with the
    # polynomial for 10^24 + 1 itself. Degree 5 (f = x^5 + 10, m = 10^5):
    # degree 4 gives x^4 + 1, reducible mod every prime, and degree 3 gives
    # x^3 + 1, reducible over the rationals.
    n = (10 ** 24 + 1) // 17
    f, m = power_form(10, 24, 1, 5)
    g = factor(n, f, m, B=3000, A=50000, chars=30, verbose=False)
    assert g and n % g == 0 and 1 < g < n
