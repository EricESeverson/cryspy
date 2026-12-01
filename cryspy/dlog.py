"""Discrete logs mod p: find x with g^x = h (mod p).

Every dlog here returns None when h is not a power of g.

    from cryspy.dlog import dlog_slow, dlog_window, dlog_split
"""
from .number_theory import crt, factorize, isqrt, mult_inverse


# ---------------------------------------------------------------------------
# Brute force. Kept for timing comparisons.
# ---------------------------------------------------------------------------

def dlog_slow(g: int, h: int, p: int) -> int:
    """returns log_g(h) mod p"""
    product = 1
    for i in range(p):
        if product == h:
            return i
        product *= g
        product %= p


# Recomputes g^i from scratch each time: slower than dlog_slow.
def dlog_slowest(g: int, h: int, p: int) -> int:
    """returns log_g(h) mod p"""
    for i in range(p):
        if pow(g, i, p) == h:
            return i


# ---------------------------------------------------------------------------
# Window search (baby-step giant-step, "jump into window").
# ---------------------------------------------------------------------------

def dlog_window(g: int, h: int, p: int) -> int:
    """Finds x such that g^x = h mod p, by baby-step giant-step.

    Args:
        g: log base
        h: log value
        p: prime modulus

    Returns:
        an exponent x with g^x = h mod p
    """
    window_size = isqrt(p) + 1
    # we can write x as window_size * i + j where i and j are both < window_size
    # then compare g^(window_size * i) to h * g^(-j)

    # generate dict of h * g^(-j)
    g_inv = mult_inverse(g, p)
    window = {h * pow(g_inv, j, p) % p: j for j in range(window_size)}

    cur = 1
    step = pow(g, window_size, p)
    for i in range(window_size):
        if cur in window:
            return i * window_size + window[cur]
        cur = (cur * step) % p


# ---------------------------------------------------------------------------
# Split p - 1 into prime powers (the first half of Pohlig-Hellman).
# ---------------------------------------------------------------------------

# Each piece is brute force: the only search here that works inside a smaller
# subgroup, because no window search takes the order of g.
def dlog_split(g: int, h: int, p: int) -> int:
    """Discrete log mod p, using the Pohlig-Hellman algorithm

    Args:
        g: log base
        h: log value
        p: prime modulus

    Returns:
        int x where g ^ x = h mod p, or log_g(h) mod p
    """
    factorization = factorize(p - 1)
    pieces = []

    for prime, exp in factorization.items():
        order = prime ** exp
        new_mod = (p - 1) // order  # p-1 / order

        a = pow(h, new_mod, p)  # h ^ (p-1 / order)
        b = pow(g, new_mod, p)  # g ^ (p-1 / order)

        # manual dlog in Z_order subgroup
        # finding b ^ x = a
        for i in range(order):
            if pow(b, i, p) == a:
                pieces.append((i, order))
                break
        else:
            return None  # h is not a power of g

    return crt(*pieces)[0]
