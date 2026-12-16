"""Unit 2 test data: the numbers behind the figures.

    from cryspy import unit2_test as u2
    u2.factor_diagrams()           # Figures 1, 3: every year 1991-2050, factored
    u2.power_map(2033, 24)         # Figures 7, 8: y = x^k mod n for x = 0, ..., n - 1
    u2.POWER_MAPS                  # the exponents each of those figures shows
    u2.log_stacks()                # Figure 5: (p, ln p) for the primes below 50
    u2.L(2047)                     # Figure 9: the L function, about 51 near the years
    u2.smooth_rows()               # Figure 10: x = 46, ..., 63 with x^2 - 2047 and its factors
    u2.square_map(11)              # Figure 11: y = x^2 mod 11
    u2.lehmer_wheel(2047, 11)      # Figure 11: the holes of the mod 11 wheel for n = 2047

Every function is a few lines of cryspy, so the figures can be redrawn or
changed (assessments/unit-2-test/figures/ has the plotting scripts).
"""
from math import exp, factorial, log, sqrt

from ..number_theory import factorize, primes_under

# The two numbers the test is built around, and the years it draws from.
YEARS = range(1991, 2051)
N1, N2 = 2033, 2047            # 19 * 107 and 23 * 89

# Figure 7 is n = 2033, Figure 8 is n = 2047: small powers, then factorials.
POWER_MAPS = {
    2033: [2, 3, 4, 5, 6, factorial(4), factorial(5), factorial(6), factorial(7)],
    2047: [2, 3, 4, 5, 6, factorial(8), factorial(9), factorial(10), factorial(11)],
}


def factor_diagrams(years=YEARS) -> dict[int, dict[int, int]]:
    """Each year's factorization, as {prime: exponent} (a prime year is {year: 1})."""
    return {y: factorize(y) for y in years}


def power_map(n: int, k: int) -> list[int]:
    """The points of y = x^k mod n: entry x is x^k mod n, for x = 0, ..., n - 1."""
    return [pow(x, k, n) for x in range(n)]


def log_stacks(bound: int = 50) -> list[tuple[int, float]]:
    """(p, ln p) for each prime p below bound: the bar heights in Figure 5."""
    return [(p, log(p)) for p in primes_under(bound)]


def L(x: float) -> float:
    """L(x) = e^sqrt(ln x ln ln x), the yardstick for subexponential algorithms."""
    return exp(sqrt(log(x) * log(log(x))))


def smooth_rows(n: int = N2, B: int = 50, xs=range(46, 64)) -> list[tuple[int, int, dict[int, int], bool]]:
    """Figure 10's rows: (x, x^2 - n, factorization of x^2 - n, is it B-smooth?).

    The window starts at 46, just above sqrt(2047) = 45.2, so x^2 - n is positive and small.
    """
    rows = []
    for x in xs:
        v = x * x - n
        f = factorize(v)
        rows.append((x, v, f, max(f) < B))
    return rows


def square_map(m: int = 11) -> list[int]:
    """y = x^2 mod m for x = 0, ..., m - 1 (the dots in Figure 11's square map)."""
    return [x * x % m for x in range(m)]


def lehmer_wheel(n: int = N2, m: int = 11) -> list[int]:
    """The residues x mod m where x^2 - n could still be a square: x^2 - n mod m is
    itself a square mod m. These are the holes punched in the mod m wheel."""
    squares = set(square_map(m))
    return [x for x in range(m) if (x * x - n) % m in squares]
