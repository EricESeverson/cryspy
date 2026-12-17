"""Factoring: find a factor of n.

Every factor_ function here takes n and returns a factor d with 1 < d < n,
or None when it finds none. In the order we met them:

    factor_trial              trial division                    about p steps, p the smallest prime factor
    factor_rho                Pollard rho                       about sqrt(p) steps
    factor_p_minus_1          Pollard p - 1                     fast when p - 1 has only small primes
    factor_diff_squares       n = x^2 - y^2                     fast when p and q are close
    factor_lehmer_sieve       the same, screened mod 3, 4, 5, 7, 11
    factor_dixon              random x with x^2 mod n smooth    about L(n)^2
    factor_dixon_near_sqrt    x near sqrt(n), x^2 - n smooth    about L(n)^sqrt(2)
    factor_quadratic_sieve    the same x, sieved on a log scale  about L(n)

The last three find smooth relations x^2 = (a smooth number) mod n, then
use linear algebra mod 2 to multiply some of them into X^2 = Y^2 mod n,
so gcd(X - Y, n) is probably a factor.

cryspy.factor(n) picks a method for you (see its docstring). Every method is
also cryspy.<name>, for example cp.factor_quadratic_sieve(n).
"""
import math

from . import prng
from .number_theory import (factor_trial, factor_diff_squares, factor_rho, gcd,
                            is_prime, isqrt, primes_under)


def L(x: int) -> float:
    """L(x) = e^sqrt(ln x ln ln x). The best smoothness bound B is a power of L."""
    ln_x = math.log(x)
    return math.exp(math.sqrt(ln_x * math.log(ln_x)))


# For small n, L(n)^(1/2) is only a few dozen, and smooth numbers are then
# too rare to be worth looking for. So the factor base always goes up to
# at least MIN_B.
MIN_B = 500


def is_smooth(a: int, primes: list[int]) -> list[int] | None:
    """The exponents of a over the factor base, or None if a is not smooth.

    For example is_smooth(375, [2, 3, 5, 7]) is [0, 1, 3, 0],
    since 375 = 3 * 5^3.

    Args:
        a: a positive integer
        primes: the factor base

    Returns:
        a list e with a = product of primes[i] ** e[i], or None
    """
    exponents = []
    for q in primes:
        e = 0
        while a % q == 0:
            a //= q
            e += 1
        exponents.append(e)
    if a == 1:
        return exponents
    return None


# ---------------------------------------------------------------------------
# Pollard p - 1.
# If p - 1 divides k!, then a^(k!) = 1 mod p (Fermat), so p divides
# a^(k!) - 1. Unless q - 1 divides k! too, gcd(a^(k!) - 1, n) = p.
# ---------------------------------------------------------------------------

def factor_p_minus_1(n: int, bound: int = 10**6) -> int | None:
    """Finds a factor of n by Pollard's p - 1 method.

    Args:
        n: the number to factor
        bound: the biggest k to try

    Returns:
        a factor d of n with 1 < d < n, or None if none turns up
    """
    if n % 2 == 0:
        return 2
    a = 2
    for k in range(2, bound):
        a = pow(a, k, n)                 # now a = 2^(k!) mod n
        d = gcd(a - 1, n)
        if d == n:
            return None                  # p - 1 and q - 1 both divide k!
        if d > 1:
            return d
    return None


# ---------------------------------------------------------------------------
# Difference of squares, screened (the Lehmer sieve).
# A square is a square mod anything, so if x^2 - n is not a square mod 3,
# 4, 5, 7 or 11, it is not a square, and we can skip isqrt.
# ---------------------------------------------------------------------------

SCREEN = [3, 4, 5, 7, 11]
SQUARES_MOD = {m: {r * r % m for r in range(m)} for m in SCREEN}


def factor_lehmer_sieve(n: int) -> int | None:
    """Finds a factor of n as x - y, where n = x^2 - y^2.

    Counts x up from sqrt(n), like factor_diff_squares, but first checks
    that x^2 - n is a square mod 3, 4, 5, 7 and 11.

    Args:
        n: the number to factor

    Returns:
        a factor d of n with 1 < d < n, or None if n is prime
    """
    if n % 2 == 0:
        return 2
    if is_prime(n):
        return None
    x = isqrt(n)
    while True:
        s = x * x - n
        if s >= 0 and all(s % m in SQUARES_MOD[m] for m in SCREEN):
            y = isqrt(s)
            if y * y == s:
                return x - y
        x += 1


# ---------------------------------------------------------------------------
# Smooth relations and linear algebra mod 2.
# A relation (x, e) means x^2 = product of primes[i] ** e[i] mod n.
# Multiplying relations adds their exponent vectors, and we want every
# exponent even: a sum of vectors that is 0 mod 2.
# ---------------------------------------------------------------------------

def find_squares(relations: list[tuple[int, list[int]]]):
    """Yields sets of relations whose exponents add up to all even numbers.

    Gaussian elimination mod 2. Each vector mod 2 is kept as the set of
    places where it is odd; adding two vectors mod 2 is then ^ (the places
    odd in exactly one of them).

    Args:
        relations: pairs (x, exponent vector)

    Yields:
        sets of indices into relations
    """
    pivots = {}                          # column -> (odd places, which relations)
    for i, (_, e) in enumerate(relations):
        odd = {j for j, a in enumerate(e) if a % 2}
        used = {i}
        while odd:
            j = max(odd)
            if j not in pivots:
                pivots[j] = (odd, used)
                break
            odd = odd ^ pivots[j][0]
            used = used ^ pivots[j][1]
        else:
            yield used                   # these relations multiply to a square


def factor_from_relations(n: int, relations: list[tuple[int, list[int]]],
                          primes: list[int]) -> int | None:
    """Turns smooth relations into a factor of n.

    For a set of relations whose exponents add up to all even numbers,
        X = product of the x,   Y = product of primes[i] ** (total e[i] / 2),
    and X^2 = Y^2 mod n, so gcd(X - Y, n) is a factor about half the time.

    Args:
        n: the number to factor
        relations: pairs (x, exponent vector)
        primes: the factor base

    Returns:
        a factor d of n with 1 < d < n, or None if no set worked
    """
    for used in find_squares(relations):
        X, total = 1, [0] * len(primes)
        for i in used:
            x, e = relations[i]
            X = X * x % n
            total = [a + b for a, b in zip(total, e)]
        Y = 1
        for q, t in zip(primes, total):
            Y = Y * pow(q, t // 2, n) % n
        d = gcd(X - Y, n)
        if 1 < d < n:
            return d
    return None


def factor_with_relations(n: int, primes: list[int], candidates) -> int | None:
    """Collects smooth relations until they factor n.

    Args:
        n: the number to factor
        primes: the factor base
        candidates: an endless supply of pairs (x, v) with v = x^2 mod n

    Returns:
        a factor d of n with 1 < d < n
    """
    for q in primes:
        if n % q == 0 and q < n:
            return q
    relations = []
    need = len(primes) + 10              # pi(B), plus a little
    for x, v in candidates:
        e = is_smooth(v, primes) if v > 0 else None
        if e is None:
            continue
        relations.append((x, e))
        if len(relations) >= need:
            d = factor_from_relations(n, relations, primes)
            if d is not None:
                return d
            need += 10                   # unlucky: get a few more


def factor_dixon(n: int, B: int | None = None) -> int | None:
    """Finds a factor of n by Dixon's method: random x with x^2 mod n smooth.

    Args:
        n: the number to factor
        B: the smoothness bound; by default L(n)^(1/2)

    Returns:
        a factor d of n with 1 < d < n, or None if n is prime
    """
    if n % 2 == 0:
        return 2
    if is_prime(n):
        return None
    if B is None:
        B = int(L(n) ** 0.5)
    primes = primes_under(max(B, MIN_B))

    def candidates():
        while True:
            x = prng.randrange(2, n)
            yield x, x * x % n

    return factor_with_relations(n, primes, candidates())


def square_roots_mod(n: int, q: int) -> list[int]:
    """The r mod q with r^2 = n mod q, found by trying every r (the residue wheel)."""
    return [r for r in range(q) if r * r % q == n % q]


def wheel_primes(n: int, B: int) -> list[int]:
    """The primes q <= B that can divide some x^2 - n: those where n has a
    square root mod q. The others never show up, so they are left out."""
    return [q for q in primes_under(B) if square_roots_mod(n, q)]


def factor_dixon_near_sqrt(n: int, B: int | None = None) -> int | None:
    """Dixon's method with x = sqrt(n) + 1, sqrt(n) + 2, ...

    Then x^2 - n is about 2 sqrt(n) (x - sqrt(n)), much smaller than n, so
    far more of the values are smooth. Only primes where n has a square
    root can divide x^2 - n, so only those go in the factor base.

    Args:
        n: the number to factor
        B: the smoothness bound; by default L(n)^(1/2)

    Returns:
        a factor d of n with 1 < d < n, or None if n is prime
    """
    if n % 2 == 0:
        return 2
    if is_prime(n):
        return None
    if B is None:
        B = int(L(n) ** 0.5)
    primes = wheel_primes(n, max(B, MIN_B))

    def candidates():
        x = isqrt(n) + 1
        while True:
            yield x, x * x - n
            x += 1

    return factor_with_relations(n, primes, candidates())


# ---------------------------------------------------------------------------
# The quadratic sieve.
# q divides x^2 - n exactly when x = r mod q for a square root r of n mod q
# (the residue wheel). So instead of dividing every x^2 - n by every q, go
# the other way: for each q, step through the x that q divides and add
# ln q there. The x whose total reaches about ln(x^2 - n) are probably
# smooth; only those get divided out, to double check.
# ---------------------------------------------------------------------------

def sieve_candidates(n: int, primes: list[int], width: int = 100000):
    """Yields pairs (x, x^2 - n), x near sqrt(n), that are probably smooth.

    Args:
        n: the number to factor
        primes: the factor base
        width: how many x to sieve at a time

    Yields:
        pairs (x, x^2 - n)
    """
    # the square roots of n mod q: the x mod q where q divides x^2 - n
    roots = {q: square_roots_mod(n, q) for q in primes}
    slack = 2 * math.log(primes[-1])     # room for prime powers we skip
    start = isqrt(n) + 1
    while True:
        logs = [0.0] * width             # logs[i] is for x = start + i
        for q in primes:
            for r in roots[q]:
                for i in range((r - start) % q, width, q):
                    logs[i] += math.log(q)
        for i in range(width):
            x = start + i
            if logs[i] > math.log(x * x - n) - slack:
                yield x, x * x - n
        start += width


def factor_quadratic_sieve(n: int, B: int | None = None) -> int | None:
    """Finds a factor of n by the quadratic sieve.

    The same relations as factor_dixon_near_sqrt, but the smooth values
    are found by sieving on a log scale instead of dividing.

    Args:
        n: the number to factor
        B: the smoothness bound; by default L(n)^(1/2)

    Returns:
        a factor d of n with 1 < d < n, or None if n is prime
    """
    if n % 2 == 0:
        return 2
    if is_prime(n):
        return None
    if B is None:
        B = int(L(n) ** 0.5)
    primes = wheel_primes(n, max(B, MIN_B))
    return factor_with_relations(n, primes, sieve_candidates(n, primes))
