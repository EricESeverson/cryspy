"""Discrete logs in any Group (see groups.py), written once.

Each function finds x with g^x = h in a group G, or returns None if there
is none. They use only G.op, G.inv, G.identity, G.power and G.order, so the
same code runs in ZpStar(p), in Zn(n), and in any group added later.

Why G.op(a, b) and not a * b: groups are written differently (a curve
writes P + Q and kP, numbers mod p write g * h and g^k), and one algorithm
cannot use both. G.op and G.power are the neutral names. They also work on
plain values, so nothing is wrapped inside the loops.

These are the plain versions. The fast special cases for numbers mod p stay
in discrete_log.py and speedups.py: index calculus needs a factor base of
small primes, which only the integers have. cryspy.dlog(g, h, G) chooses:
ZpStar(p) goes to the integer methods, any other group comes here.

    from cryspy.groups import ZpStar
    from cryspy.group_dlog import dlog_pohlig_hellman
    G = ZpStar(1019)
    dlog_pohlig_hellman(G, 2, G.power(2, 500))      # 500
"""


from . import prng
from .number_theory import factorize, isqrt


def dlog_slow(G, g, h, n: int | None = None) -> int | None:
    """Brute force: walk g^0, g^1, g^2, ..., one op per step. About n steps.

    Kept for timing comparisons, like dlog_slow mod p in discrete_log.py.

    Args:
        G: the group.
        g, h: elements of G.
        n: the order of g, or any multiple of it. Default |G|.

    Returns:
        The smallest x with g^x = h, or None if h is not a power of g.
    """
    n = n or G.order()
    e = G.identity
    for x in range(n):
        if e == h:
            return x
        e = G.op(e, g)
    return None


def dlog_slowest(G, g, h, n: int | None = None) -> int | None:
    """Brute force that computes each g^x from scratch with G.power.
    Slower than dlog_slow: about n log n ops instead of n.

    Args:
        G: the group.
        g, h: elements of G.
        n: the order of g, or any multiple of it. Default |G|.

    Returns:
        The smallest x with g^x = h, or None if h is not a power of g.
    """
    n = n or G.order()
    for x in range(n):
        if G.power(g, x) == h:
            return x
    return None


def dlog_bsgs(G, g, h, n: int | None = None) -> int | None:
    """Baby step giant step: about sqrt(n) steps and sqrt(n) memory.

    Write x = km + j with m about sqrt(n). Store the baby steps g^j, then
    walk the giant steps h * g^(-km) until one is a stored baby step.

    Args:
        G: the group.
        g, h: elements of G.
        n: the order of g, or any multiple of it. Default |G|.

    Returns:
        x with g^x = h, or None if h is not a power of g.
    """
    n = n or G.order()
    m = isqrt(n) + 1
    # baby steps: g^j -> j, keeping the smallest j for each element
    baby, e = {}, G.identity
    for j in range(m):
        baby.setdefault(e, j)
        e = G.op(e, g)
    # giant steps: h, h g^-m, h g^-2m, ...; a match h g^-km = g^j gives x = km + j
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

    Returns:
        x with g^x = h, or None if h is not a power of g.
    """
    if G.power(g, n) != G.identity or G.power(h, n) != G.identity:
        return None                              # h is not in <g>
    if n < 50:                                   # walks too short to be useful
        return dlog_bsgs(G, g, h, n)

    def step(x, a, b):
        """One step of the walk, keeping track of x = g^a h^b."""
        s = hash(x) % 3
        if s == 0:
            return G.op(x, g), (a + 1) % n, b
        if s == 1:
            return G.op(x, x), 2 * a % n, 2 * b % n
        return G.op(x, h), a, (b + 1) % n

    # a walk can end in a useless collision (B = b); then start again elsewhere
    while True:
        a, b = prng.randrange(n), prng.randrange(n)
        x = G.op(G.power(g, a), G.power(h, b))
        X, A, B = x, a, b
        # tortoise x takes one step, hare X takes two, until they meet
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

    Returns:
        x with g^x = h, or None if h is not a power of g.
    """
    n = n or G.order()
    # cut n down to the order of g: if g^(n/q) = 1, then n/q is also a
    # multiple of the order. Otherwise a q that g lacks would be searched for.
    factors = factorize(n)
    for q in list(factors):
        while factors[q] and G.power(g, n // q) == G.identity:
            n //= q
            factors[q] -= 1
    x, mod = 0, 1
    for q, e in factors.items():
        if e == 0:
            continue
        gq = G.power(g, n // q)                  # order exactly q
        xq = 0
        for i in range(e):
            # strip the digits found so far, then push into the order-q subgroup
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
        # CRT: combine x mod `mod` with xq mod q^e
        qe = q ** e
        x += mod * ((xq - x) * pow(mod, -1, qe) % qe)
        mod *= qe
    x %= mod
    # a final check catches h outside <g>
    return x if G.power(g, x) == h else None
