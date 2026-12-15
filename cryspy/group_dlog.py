"""Discrete logs in any Group (see groups.py), written once.

Each function finds x with g^x = h in a group G, or returns None if there
is none. They use only G.op, G.inv, G.identity, G.power and G.order, so the
same code runs mod p, in F_(2^n) and on an elliptic curve.

These are the plain versions. The fast special cases for Z_p stay in dlog.py
(index calculus, for one, has no version on a curve).

    from cryspy.groups import EllipticCurve
    from cryspy.group_dlog import dlog_pohlig_hellman
    E = EllipticCurve(2, 2, 17)
    dlog_pohlig_hellman(E, (5, 1), (6, 3))      # 2, since 2(5, 1) = (6, 3)
"""

import random

from .number_theory import factorize, isqrt


def dlog_bsgs(G, g, h, n: int | None = None) -> int | None:
    """Baby step giant step: about sqrt(n) steps and sqrt(n) memory.

    Write x = km + j with m about sqrt(n). Store the baby steps g^j, then
    walk the giant steps h * g^(-km) until one is a stored baby step.

    Args:
        G: the group.
        g, h: elements of G.
        n: the order of g, or any multiple of it. Default |G|.
    """
    n = n or G.order()
    m = isqrt(n) + 1
    baby, e = {}, G.identity
    for j in range(m):
        baby.setdefault(e, j)
        e = G.op(e, g)
    giant, y = G.power(g, -m), h
    for k in range(m + 1):
        if y in baby:
            return (k * m + baby[y]) % n
        y = G.op(y, giant)
    return None


def dlog_rho(G, g, h, n: int) -> int | None:
    """Pollard rho: about sqrt(n) steps and almost no memory.

    Walk x = g^a h^b, sorting x into three sets by hash: times g, squared,
    or times h. Floyd's tortoise and hare find x = X; then g^a h^b = g^A h^B
    gives x = (a - A) / (B - b) mod n.

    Args:
        G: the group.
        g, h: elements of G.
        n: the order of g, a prime (Pohlig-Hellman reduces to this case).
    """
    if G.power(g, n) != G.identity or G.power(h, n) != G.identity:
        return None                              # h is not in <g>
    if n < 50:                                   # walks too short to be useful
        return dlog_bsgs(G, g, h, n)

    def step(x, a, b):
        s = hash(x) % 3
        if s == 0:
            return G.op(x, g), (a + 1) % n, b
        if s == 1:
            return G.op(x, x), 2 * a % n, 2 * b % n
        return G.op(x, h), a, (b + 1) % n

    while True:                                  # new random start if a walk is useless
        a, b = random.randrange(n), random.randrange(n)
        x = G.op(G.power(g, a), G.power(h, b))
        X, A, B = x, a, b
        while True:
            x, a, b = step(x, a, b)
            X, A, B = step(*step(X, A, B))
            if x == X:
                break
        if (B - b) % n:
            return (a - A) * pow(B - b, -1, n) % n


def dlog_pohlig_hellman(G, g, h, n: int | None = None, solve=dlog_bsgs) -> int | None:
    """Pohlig-Hellman: split n into prime powers q^e and solve in each.

    For each q^e, find x mod q^e one base-q digit at a time, each digit a
    dlog in the subgroup of order q (by `solve`). Then glue with the CRT.

    Args:
        G: the group.
        g, h: elements of G.
        n: the order of g, or any multiple of it. Default |G|.
        solve: the dlog for each prime order q: dlog_bsgs or dlog_rho.
    """
    n = n or G.order()
    x, mod = 0, 1
    for q, e in factorize(n).items():
        gq = G.power(g, n // q)                  # order q (or 1)
        xq = 0
        for i in range(e):
            hi = G.power(G.op(h, G.power(g, -xq)), n // q ** (i + 1))
            if hi == G.identity:
                digit = 0
            elif gq == G.identity:
                return None
            else:
                digit = solve(G, gq, hi, q)
                if digit is None:
                    return None
            xq += digit * q ** i
        qe = q ** e                              # CRT: x mod mod, xq mod qe
        x += mod * ((xq - x) * pow(mod, -1, qe) % qe)
        mod *= qe
    x %= mod
    return x if G.power(g, x) == h else None
