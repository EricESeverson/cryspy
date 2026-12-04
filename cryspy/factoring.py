"""Factoring and fast primality testing (2.1.B, 2.2.A).

    from cryspy.factoring import factor_rho, factor_diff_squares

BALLOT (2.2.A fold-in). Each question below is marked QUESTION; the
options are the two teams' code, unchanged apart from names. Vote with a
review comment on the option line. After the vote, the losing option is
deleted and this ballot text goes.
"""
import random

from .number_theory import gcd, isqrt, mult_inverse


# ---------------------------------------------------------------------------
# Miller-Rabin.
# QUESTION 1: which version, and under what name?
# QUESTION 2: should cp.is_prime / next_prime / factorize switch to it?
#             (They are still the slow proof; dlog_split calls factorize.)
# ---------------------------------------------------------------------------

# Option 1A (Team Alice): strip the factors of 2 from n - 1 first, then
# square up from a^d.
def miller_rabin_a(n: int, k: int = 100) -> bool:
    """Runs Miller-Rabin primality test on n

    Args:
        n: integer
        k: number of trial rounds; 100 by default

    Returns:
        Boolean value estimating whether n is prime
    """
    if n < 2:
        return False
    elif n % 2 == 0:
        return n == 2

    exp = n - 1
    d = 0
    # remove trailing zeroes
    while exp & 1 == 0:
        exp >>= 1
        d += 1

    # catches M-R fails
    for _ in range(k):
        if not _mr(n, random.randint(2, n - 1), exp, d):
            return False
    return True  # probably prime


def _mr(n: int, a: int, exp: int, d: int) -> bool:
    """Miller-Rabin primality test for a single a

    Args:
        n: integer
        a: integer
        exp: odd part of n - 1
        d: number of factors of 2 removed from n - 1

    Returns:
        M-R test result for this a
    """
    p = pow(a, exp, n)
    if p == 1:
        return True
    # construct the rest of the powers by repeated squaring
    for _ in range(d - 1):
        if p == n - 1:
            return True
        elif p == 1:
            return False
        p *= p
        p %= n
    # do the same checks a final time
    if p == n - 1:
        return True
    return False  # FLT fails


# Option 1B (Team Bob): one pass over the bits of n - 1, remembering the
# value just before the final run of squarings.
def _miller_rabin_iter(n, a):
    exp_bits = bin(n - 1)[2:]
    cur = 1
    sqrt = None
    for i in exp_bits:
        cur *= cur
        if i == '1':
            cur *= a
        cur %= n
        if (cur != 1) or (i == '1'):
            sqrt = cur
    if cur != 1:
        return False
    return sqrt in (1, n - 1)


def miller_rabin_b(n, iters=100):
    if n <= 2:
        return n == 2
    if (n % 2) == 0:
        return False
    for _ in range(iters):
        a = random.randint(2, n - 1)
        if not _miller_rabin_iter(n, a):
            return False
    return True


# ---------------------------------------------------------------------------
# Pollard rho.
# QUESTION 3: which version? (What should it return when n is prime?)
# ---------------------------------------------------------------------------

# Option 3A (Team Alice): retries with a new constant and seed when the
# tortoise meets the hare.
def factor_rho_a(n: int) -> int:
    add = 1
    seed = random.randint(0, n)
    while (factor := _rho(n, add, seed)):
        # we might get unlucky with our seed/add value
        if factor != -1:
            return factor
        add += 1
        seed = random.randint(0, n)


def _rho(n: int, add: int, seed: int) -> int:
    it = _iter(add, n)
    tortoise = seed
    hare = it(seed)
    while gcd(tortoise - hare, n) == 1:
        tortoise = it(tortoise)
        hare = it(it(hare))
    if tortoise == hare:
        return -1
    return gcd(tortoise - hare, n)


def _iter(add, n):
    return lambda x: (x ** 2 + add) % n


# Option 3B (Team Bob): retries from a new random start when the gcd is n.
def _get_quad_step(mod):
    return lambda x: (x ** 2 + 1) % mod


def factor_rho_b(n):
    step = _get_quad_step(n)
    a = random.randint(2, n - 1)
    fast = step(a)
    slow = a
    while True:
        g = gcd(fast - slow, n)
        if g != 1:
            if g == n:
                return factor_rho_b(n)
            return g
        fast = step(step(fast))
        slow = step(slow)


# ---------------------------------------------------------------------------
# Difference of squares (Team Alice; only one version).
# ---------------------------------------------------------------------------

def factor_diff_squares(n: int) -> int:
    x = isqrt(n)
    while not (isqrt(x**2 - n)**2 == x**2 - n):
        x += 1
    y = isqrt(x**2 - n)
    return x - y


# ---------------------------------------------------------------------------
# RSA decryption key from the factors (Team Bob; only one version).
# ---------------------------------------------------------------------------

def find_key_from_factors(e, mod, factors: list[int]):
    phi = 1
    for i in factors:
        phi *= i - 1
    phi = int(phi)
    return mult_inverse(e, phi)
