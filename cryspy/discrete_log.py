"""Discrete logs mod p: find x with g^x = h (mod p).

Every dlog here returns None when h is not a power of g. In the order we
met them:

    dlog_slow                        try x = 0, 1, 2, ...                 about p steps
    dlog_window                      jump into window                     about sqrt(p) steps and memory
    dlog_split                       x mod each prime power of p - 1      about the biggest prime power
    dlog_pohlig_hellman_recursive    x mod q, then recurse                about sqrt(q), q the biggest prime
    dlog_pohlig_hellman_iterative    the same steps, as a loop
    dlog_rho                         Pollard rho, tortoise and hare       about sqrt(p) steps, no memory
    dlog_index_calculus              smooth relations, linear algebra     about L(p)^2

dlog(g, h, p) picks a method for you (see its docstring). p may also be a
group, such as ZpStar(p) or Zn(n): then g and h are its elements, and
groups other than ZpStar use the methods written once for every group
(group_dlog.py). Every method here is also cryspy.<name>, for example
cp.dlog_window(g, h, p).
"""
import random

from .factoring import L, is_smooth
from .group_dlog import dlog_pohlig_hellman as dlog_pohlig_hellman_group
from .group_dlog import dlog_rho as dlog_rho_group
from .groups import Group
from .integer_groups import ZpStar
from .number_theory import (crt, factorize, find_gen, gcd, is_gen, isqrt,
                            mult_inverse, primes_under)


# ---------------------------------------------------------------------------
# Brute force. Kept for timing comparisons.
# ---------------------------------------------------------------------------

def dlog_slow(g: int, h: int, p: int) -> int | None:
    """Discrete log mod p by trying x = 0, 1, 2, ..., multiplying by g each time.

    Args:
        g: log base
        h: log value
        p: modulus

    Returns:
        The smallest x with g^x = h mod p, or None if h is not a power of g
    """
    h %= p
    product = 1
    for i in range(p):
        if product == h:
            return i
        product *= g
        product %= p


# Recomputes g^i from scratch each time: slower than dlog_slow.
def dlog_slowest(g: int, h: int, p: int) -> int | None:
    """Discrete log mod p by trying x = 0, 1, 2, ..., computing each g^x from scratch.

    Args:
        g: log base
        h: log value
        p: modulus

    Returns:
        The smallest x with g^x = h mod p, or None if h is not a power of g
    """
    h %= p
    for i in range(p):
        if pow(g, i, p) == h:
            return i


# ---------------------------------------------------------------------------
# Window search (baby-step giant-step, "jump into window").
# ---------------------------------------------------------------------------

def dlog_window(g: int, h: int, p: int, order: int | None = None) -> int:
    """Finds x such that g^x = h mod p, by baby-step giant-step.

    Args:
        g: log base
        h: log value
        p: prime modulus
        order: a number n with g^n = 1 mod p, if one is known; then the
            window only needs to be about sqrt(n) wide. Defaults to p.

    Returns:
        an exponent x with g^x = h mod p
    """
    window_size = isqrt(order or p) + 1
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

# Each piece is brute force over the whole prime power. The Pohlig-Hellman
# functions below go one prime at a time instead, each step a window search.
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


# ---------------------------------------------------------------------------
# Pohlig-Hellman, one prime at a time. Let n be the order of g.
#   x mod q:  raise both sides to n / q. Then g^(n/q) has order q, so this
#             is a dlog of size q: a window search.
#   the rest: write x = x0 + q j. Then (g^q)^j = h g^(-x0), and g^q has
#             order n / q: the same problem, one prime smaller.
# This walks up the divisors of n, 1 -> q -> ..., one prime per step.
# Written twice, recursively and as a loop.
# ---------------------------------------------------------------------------

def order_of(g: int, p: int) -> int:
    """The order of g mod p: the smallest n > 0 with g^n = 1 mod p.

    Starts from n = p - 1 and divides out each prime q of p - 1 for as long
    as g^(n / q) is still 1.
    """
    n = p - 1
    for q in factorize(p - 1):
        while n % q == 0 and pow(g, n // q, p) == 1:
            n //= q
    return n


def prime_list(n: int) -> list[int]:
    """The primes of n with repeats, smallest first: prime_list(40) is [2, 2, 2, 5]."""
    return [q for q, e in factorize(n).items() for _ in range(e)]


def dlog_pohlig_hellman_recursive(g: int, h: int, p: int) -> int:
    """Discrete log mod p by Pohlig-Hellman, written recursively.

    Args:
        g: log base
        h: log value
        p: prime modulus

    Returns:
        x with g^x = h mod p, or None if h is not a power of g
    """
    h %= p
    n = order_of(g, p)
    if h == 0 or pow(h, n, p) != 1:
        return None                      # h is not a power of g
    return _pohlig_hellman(g, h, p, n, prime_list(n))


def _pohlig_hellman(g: int, h: int, p: int, n: int, primes: list[int]) -> int:
    """log_g(h) mod p, where g has order n = the product of primes."""
    if n == 1:
        return 0
    q = primes[0]
    x0 = dlog_window(pow(g, n // q, p), pow(h, n // q, p), p, order=q)
    # x = x0 + q j, where (g^q)^j = h g^(-x0) and g^q has order n / q
    h_rest = h * mult_inverse(pow(g, x0, p), p) % p
    j = _pohlig_hellman(pow(g, q, p), h_rest, p, n // q, primes[1:])
    return x0 + q * j


def dlog_pohlig_hellman_iterative(g: int, h: int, p: int) -> int:
    """Discrete log mod p by Pohlig-Hellman, written as a loop.

    Keeps x mod m, starting from x = 0 mod 1. Each step takes one more
    prime q of the order of g and finds x mod m q.

    Args:
        g: log base
        h: log value
        p: prime modulus

    Returns:
        x with g^x = h mod p, or None if h is not a power of g
    """
    h %= p
    n = order_of(g, p)
    if h == 0 or pow(h, n, p) != 1:
        return None                      # h is not a power of g
    x, m = 0, 1
    for q in prime_list(n):
        # x = x + m j, where (g^m)^j = h g^(-x) and g^m has order n / m
        g_m = pow(g, m, p)
        h_m = h * mult_inverse(pow(g, x, p), p) % p
        k = n // m // q
        j = dlog_window(pow(g_m, k, p), pow(h_m, k, p), p, order=q)
        x, m = x + m * j, m * q
    return x


# ---------------------------------------------------------------------------
# Pollard rho for discrete logs: walk through numbers g^a h^b, keeping
# track of a and b, until the tortoise meets the hare. The same sqrt(p)
# time as the window search, but no table to store.
# ---------------------------------------------------------------------------

def dlog_rho(g: int, h: int, p: int) -> int:
    """Discrete log mod p, by Pollard rho.

    Walks y = g^a h^b with the three-piece step
        y -> y^2    if y = 0 mod 3
        y -> g y    if y = 1 mod 3
        y -> h y    if y = 2 mod 3.
    When the tortoise and the hare meet, g^a h^b = g^A h^B, so
    (b - B) x = A - a mod n, where n is the order of g.

    Args:
        g: log base
        h: log value
        p: prime modulus

    Returns:
        x with g^x = h mod p, or None if h is not a power of g
    """
    h %= p
    n = order_of(g, p)
    if h == 0 or pow(h, n, p) != 1:
        return None                      # h is not a power of g

    def step(y, a, b):
        if y % 3 == 0:
            return y * y % p, 2 * a % n, 2 * b % n
        if y % 3 == 1:
            return y * g % p, (a + 1) % n, b
        return y * h % p, a, (b + 1) % n

    while True:
        a, b = random.randrange(n), random.randrange(n)
        start = (pow(g, a, p) * pow(h, b, p) % p, a, b)
        tortoise, hare = step(*start), step(*step(*start))
        while tortoise[0] != hare[0]:
            tortoise = step(*tortoise)
            hare = step(*step(*hare))
        _, a, b = tortoise
        _, A, B = hare
        # solve u x = v mod n: there are d = gcd(u, n) answers to check
        u, v = (b - B) % n, (A - a) % n
        d = gcd(u, n)
        if v % d != 0 or d > 1000:
            continue                     # an unlucky walk: start again
        x0 = (v // d) * mult_inverse(u // d, n // d) % (n // d)
        for i in range(d):
            x = x0 + i * (n // d)
            if pow(g, x, p) == h:
                return x


# ---------------------------------------------------------------------------
# Index calculus, for g a generator.
#   1. The table: the logs of the primes up to B. Try random y; each g^y
#      that is B-smooth gives a linear equation
#          y = e_1 log(p_1) + ... + e_d log(p_d)   mod p - 1.
#      Enough equations pin down every log(p_i).
#   2. Descent: try random j until h g^(-j) is B-smooth. Then
#          log(h) = e_1 log(p_1) + ... + e_d log(p_d) + j.
# The table only depends on g and p, so once it is built, every h is cheap
# (the security tip: don't reuse g and p).
#
# Z mod p - 1 is not a field. So the equations are solved mod each prime
# power q^e of p - 1 separately (there, anything not divisible by q can be
# divided by), and crt puts the answers together.
# ---------------------------------------------------------------------------

class EquationsMod:
    """Linear equations mod a prime power m = q^e, by Gaussian elimination.

    Each equation is a list of coefficients and a right-hand side. A new
    equation is reduced by the pivot equations found so far; if what is
    left has an entry not divisible by q, it becomes a new pivot equation.
    """

    def __init__(self, unknowns: int, q: int, e: int):
        self.unknowns, self.q, self.m = unknowns, q, q ** e
        self.pivots = {}                 # pivot column -> (row, rhs)

    def solved(self) -> bool:
        """True once there is a pivot equation for every unknown."""
        return len(self.pivots) == self.unknowns

    def add(self, row: list[int], rhs: int) -> None:
        """Adds the equation row[0] x_0 + row[1] x_1 + ... = rhs mod m."""
        m = self.m
        row, rhs = [a % m for a in row], rhs % m
        for j, (prow, prhs) in self.pivots.items():
            t = row[j]
            if t:
                row = [(a - t * b) % m for a, b in zip(row, prow)]
                rhs = (rhs - t * prhs) % m
        for j, a in enumerate(row):
            if a % self.q:               # not divisible by q: divide by it
                inv = mult_inverse(a, m)
                row = [b * inv % m for b in row]
                rhs = rhs * inv % m
                # clear column j from the pivot equations we already have
                for k, (prow, prhs) in self.pivots.items():
                    t = prow[j]
                    if t:
                        self.pivots[k] = ([(b - t * c) % m for b, c in zip(prow, row)],
                                          (prhs - t * rhs) % m)
                self.pivots[j] = (row, rhs)
                return

    def answer(self) -> list[int]:
        """The unknowns mod m, once solved(): each pivot row is then x_j = rhs."""
        return [self.pivots[j][1] for j in range(self.unknowns)]


def index_calculus_table(g: int, p: int, B: int | None = None) -> dict[int, int]:
    """Step 1 of index calculus: the logs, base g, of the primes up to B.

    Args:
        g: a generator mod p
        p: prime modulus
        B: the smoothness bound; by default L(p)^(1/2)

    Returns:
        {prime: log_g(prime) mod p - 1}
    """
    if B is None:
        B = int(L(p) ** 0.5)
    primes = [q for q in primes_under(max(B, 10)) if q < p]
    systems = [EquationsMod(len(primes), q, e) for q, e in factorize(p - 1).items()]
    while not all(s.solved() for s in systems):
        y = random.randrange(p - 1)
        e = is_smooth(pow(g, y, p), primes)
        if e is not None:
            for s in systems:
                s.add(e, y)
    logs = [s.answer() for s in systems]
    return {q: crt(*((answer[i], s.m) for answer, s in zip(logs, systems)))[0]
            for i, q in enumerate(primes)}


def index_calculus_descent(g: int, h: int, p: int, table: dict[int, int]) -> int:
    """Step 2 of index calculus: log_g(h), given the table of logs of small primes.

    Args:
        g: the generator the table was built with
        h: log value, not divisible by p
        p: prime modulus
        table: index_calculus_table(g, p)

    Returns:
        x with g^x = h mod p
    """
    primes = sorted(table)
    while True:
        j = random.randrange(p - 1)
        e = is_smooth(h * pow(g, -j, p) % p, primes)
        if e is not None:
            return (sum(a * table[q] for a, q in zip(e, primes)) + j) % (p - 1)


def dlog_index_calculus(g: int, h: int, p: int, B: int | None = None) -> int:
    """Discrete log mod p, by index calculus.

    Builds the table, then does one descent. If g is not a generator,
    it logs both g and h to a generator r instead, and solves
    log_r(h) = x log_r(g) mod p - 1 for x.

    Args:
        g: log base
        h: log value
        p: prime modulus
        B: the smoothness bound; by default L(p)^(1/2)

    Returns:
        x with g^x = h mod p, or None if h is not a power of g
    """
    h %= p
    if h == 0:
        return None
    if p < 20:
        return dlog_slow(g, h, p)        # too small to have a factor base
    r = g if is_gen(g, p) else find_gen(p)
    table = index_calculus_table(r, p, B)
    log_h = index_calculus_descent(r, h, p, table)
    if r == g:
        return log_h
    log_g = index_calculus_descent(r, g, p, table)
    n = p - 1                            # solve x log_g = log_h mod n
    d = gcd(log_g, n)
    if log_h % d != 0:
        return None                      # h is not a power of g
    return (log_h // d) * mult_inverse(log_g // d, n // d) % (n // d)


# ---------------------------------------------------------------------------
# The front door.
# ---------------------------------------------------------------------------

def dlog(g, h, p) -> int | None:
    """Discrete log, choosing the method. Mod a prime p, or in any group.

    Mod p (p a number, or the group ZpStar(p)): Pohlig-Hellman
    (dlog_pohlig_hellman_iterative) when every prime of the order of g is
    below 10^10, since each prime q then costs about sqrt(q) steps.
    Otherwise index calculus (dlog_index_calculus_fast), whose cost depends
    on the size of p rather than on the primes of p - 1.

    In any other group G (see groups.py): Pohlig-Hellman in the group, with
    rho for each prime (group_dlog.py). Index calculus needs a factor base of
    small primes, which only the integers have, so it is not an option there.

    Args:
        g: log base: a number mod p, or an element of the group
            (a plain value or an Element).
        h: log value, the same kind as g.
        p: prime modulus, or a group.

    Returns:
        x with g^x = h, or None if h is not a power of g (or, mod p, g or h
        is a multiple of p)

    Raises:
        ValueError: if p - 1, or p itself, is too big for the methods here
    """
    # Elements (G(x)) carry their value inside; the methods take plain values
    g = getattr(g, "value", g)
    h = getattr(h, "value", h)
    if isinstance(p, Group):
        if not isinstance(p, ZpStar):
            return dlog_pohlig_hellman_group(p, g, h, solve=dlog_rho_group)
        # numbers mod p have the faster integer methods below
        p = p.p
    g, h = g % p, h % p
    if g == 0 or h == 0:
        return None
    if max(prime_list(order_of(g, p)), default=1) < 10 ** 10:
        return dlog_pohlig_hellman_iterative(g, h, p)
    from .speedups import dlog_index_calculus_fast
    return dlog_index_calculus_fast(g, h, p)
