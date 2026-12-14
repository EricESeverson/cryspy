"""Discrete logs in a finite field F_(p^n): find x with g^x = h.

The field versions of the integer solvers in cryspy/dlog.py. Elements are
Polynomial objects; every function first reduces them with field.element.
Every dlog here returns None when h is not a power of g.

    dlog_slow                        try x = 0, 1, 2, ...                 about q steps
    dlog_window                      jump into window                     about sqrt(q) steps and memory
    dlog_pohlig_hellman_iterative    one prime of the order at a time     about sqrt of the biggest prime

where q - 1 = field.size - 1 is the size of the multiplicative group.

    from cryspy.finite_field import FiniteField, Polynomial, dlog_window
"""

from ..number_theory import factorize, isqrt
from .core import FiniteField, Polynomial


def _key(a: Polynomial) -> tuple:
    """Polynomial has no ==, and its coeffs list is mutable: compare tuples."""
    return tuple(a.coeffs)


def _nonzero(field: FiniteField, value: Polynomial, name: str) -> Polynomial:
    a = field.element(value.coeffs)
    if a.deg() == -1:
        raise ValueError(f"{name} is zero, which has no discrete log")
    return a


# ---------------------------------------------------------------------------
# Brute force. The correctness baseline.
# ---------------------------------------------------------------------------

def dlog_slow(field: FiniteField, g: Polynomial, h: Polynomial) -> int:
    """Walk g^0, g^1, g^2, ... until it reaches h, or comes back to 1."""
    g = _nonzero(field, g, "g")
    h = _key(_nonzero(field, h, "h"))
    one = _key(field.element([1]))

    current = field.element([1])
    x = 0
    while True:
        if _key(current) == h:
            return x
        current = field.multiply(current, g)
        x += 1
        if _key(current) == one:
            return None


# ---------------------------------------------------------------------------
# Window search (baby-step giant-step, "jump into window").
# ---------------------------------------------------------------------------

def _window(field, g, h, order=None):
    """dlog_window, also returning how many entries the table held."""
    g = _nonzero(field, g, "g")
    h = _nonzero(field, h, "h")
    one = field.element([1])

    if order is None:
        bound = field.size - 1
    else:
        if not isinstance(order, int) or order <= 0:
            raise ValueError("order must be a positive integer")
        if _key(field.power(g, order)) != _key(one):
            raise ValueError(f"g^{order} is not 1, so {order} is not a multiple of the order of g")
        bound = order

    # write x = m i + j with 0 <= j < m, and compare g^(m i) to h g^(-j)
    m = isqrt(bound - 1) + 1

    g_inv = field.inverse(g)
    window = {}
    current = h
    for j in range(m):
        window.setdefault(_key(current), j)       # keep the smallest j
        current = field.multiply(current, g_inv)

    step = field.power(g, m)
    current = one
    i = 0
    while i * m < bound:
        j = window.get(_key(current))
        if j is not None and i * m + j < bound:
            return i * m + j, len(window)
        current = field.multiply(current, step)
        i += 1
    return None, len(window)


def dlog_window(field: FiniteField, g: Polynomial, h: Polynomial,
                order: int | None = None) -> int:
    """Finds x with g^x = h in the field, by baby-step giant-step.

    Args:
        field: the FiniteField
        g: log base, a nonzero Polynomial
        h: log value, a nonzero Polynomial
        order: a number n with g^n = 1, if one is known; then the window
            only needs to be about sqrt(n) wide. Defaults to field.size - 1.

    Returns:
        x with 0 <= x < order (or field.size - 1) and g^x = h, or None
    """
    return _window(field, g, h, order)[0]


# ---------------------------------------------------------------------------
# Pohlig-Hellman, iterative.
# ---------------------------------------------------------------------------

def order_of(field: FiniteField, g: Polynomial) -> int:
    """The order of g: start from field.size - 1 and divide out each prime q
    of it for as long as g^(n / q) is still 1."""
    g = _nonzero(field, g, "g")
    one = _key(field.element([1]))
    n = field.size - 1
    for q in factorize(field.size - 1):
        while n % q == 0 and _key(field.power(g, n // q)) == one:
            n //= q
    return n


def prime_list(n: int) -> list[int]:
    """The primes of n with repeats, smallest first: prime_list(40) is [2, 2, 2, 5]."""
    if n == 1:
        return []
    return [q for q, e in sorted(factorize(n).items()) for _ in range(e)]


def dlog_pohlig_hellman_iterative(field: FiniteField, g: Polynomial,
                                  h: Polynomial) -> int:
    """Discrete log in the field by Pohlig-Hellman, written as a loop.

    Keeps x mod m, starting from x = 0 mod 1. Each step takes one more
    prime q of the order of g and finds x mod m q with a window search.

    Returns:
        x with 0 <= x < order of g and g^x = h, or None if h is not a power of g
    """
    g = _nonzero(field, g, "g")
    h = _nonzero(field, h, "h")
    one = _key(field.element([1]))

    n = order_of(field, g)
    # the multiplicative group is cyclic, so h is a power of g exactly when h^n = 1
    if _key(field.power(h, n)) != one:
        return None

    x, m = 0, 1
    for q in prime_list(n):
        # x = x + m j, where (g^m)^j = h g^(-x) and g^m has order n / m
        g_m = field.power(g, m)
        h_m = field.multiply(h, field.power(g, -x))
        k = n // m // q
        j = dlog_window(field, field.power(g_m, k), field.power(h_m, k), order=q)
        x, m = x + m * j, m * q
    return x
