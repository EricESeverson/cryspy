"""Discrete logs in a finite field F_(p^n): find x with g^x = h.

Since v0.8.0 these are the group algorithms (cryspy/group_dlog.py) run on
FieldStar(field), the field's nonzero elements as a Group. The field adds
nothing but its multiply, inverse and power. The names stay so older code
keeps working:

    dlog_slow                        try x = 0, 1, 2, ...                 about q steps
    dlog_window                      group_dlog.dlog_bsgs                 about sqrt(q) steps and memory
    dlog_pohlig_hellman_iterative    group_dlog.dlog_pohlig_hellman       about sqrt of the biggest prime

where q - 1 = field.size - 1 is the size of the multiplicative group.
Elements are Polynomial objects; every function first reduces them with
field.element. Every dlog here returns None when h is not a power of g.

The same thing, with no field-specific names:

    from cryspy import dlog
    dlog(g, h, FieldStar(field))
"""

from .. import group_dlog
from ..number_theory import factorize
from .core import FiniteField, Polynomial
from .group import FieldStar


def _nonzero(field: FiniteField, value: Polynomial, name: str) -> Polynomial:
    a = field.element(value.coeffs)
    if a.deg() == -1:
        raise ValueError(f"{name} is zero, which has no discrete log")
    return a


def dlog_slow(field: FiniteField, g: Polynomial, h: Polynomial) -> int:
    """Walk g^0, g^1, g^2, ... until it reaches h, or comes back to 1."""
    G = FieldStar(field)
    g, h = _nonzero(field, g, "g"), _nonzero(field, h, "h")
    current, x = G.identity, 0
    while True:
        if current == h:
            return x
        current = G.op(current, g)
        x += 1
        if current == G.identity:
            return None


def dlog_window(field: FiniteField, g: Polynomial, h: Polynomial,
                order: int | None = None) -> int:
    """Finds x with g^x = h in the field, by baby-step giant-step in FieldStar(field).

    Args:
        field: the FiniteField
        g: log base, a nonzero Polynomial
        h: log value, a nonzero Polynomial
        order: a number n with g^n = 1, if one is known; then the window
            only needs to be about sqrt(n) wide. Defaults to field.size - 1.

    Returns:
        x with 0 <= x < order (or field.size - 1) and g^x = h, or None
    """
    G = FieldStar(field)
    g, h = _nonzero(field, g, "g"), _nonzero(field, h, "h")
    if order is not None:
        if not isinstance(order, int) or order <= 0:
            raise ValueError("order must be a positive integer")
        if G.power(g, order) != G.identity:
            raise ValueError(f"g^{order} is not 1, so {order} is not a multiple of the order of g")
    return group_dlog.dlog_bsgs(G, g, h, order)


def order_of(field: FiniteField, g: Polynomial) -> int:
    """The order of g: start from field.size - 1 and divide out each prime q
    of it for as long as g^(n / q) is still 1."""
    G = FieldStar(field)
    g = _nonzero(field, g, "g")
    n = G.order()
    for q in factorize(G.order()):
        while n % q == 0 and G.power(g, n // q) == G.identity:
            n //= q
    return n


def dlog_pohlig_hellman_iterative(field: FiniteField, g: Polynomial,
                                  h: Polynomial) -> int:
    """Discrete log in the field by Pohlig-Hellman in FieldStar(field).

    Returns:
        x with 0 <= x < order of g and g^x = h, or None if h is not a power of g
    """
    G = FieldStar(field)
    g, h = _nonzero(field, g, "g"), _nonzero(field, h, "h")
    return group_dlog.dlog_pohlig_hellman(G, g, h, order_of(field, g))
