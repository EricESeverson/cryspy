"""A small number field sieve, for experiments.

    from nfs import factor, base_m, power_form

    f, m = base_m(45113, 3, m=31)      # GNFS: digits of n in base m
    factor(45113, f, m, B=30, A=200)

    f, m = power_form(10, 30, 37, 5)   # SNFS: n divides 10^30 + 37
    factor(n, f, m, ...)

Run `python -m nfs.examples` from the repository root for worked runs.
"""
from .nfs import factor
from .polynomials import base_m, power_form

__all__ = ["factor", "base_m", "power_form"]
