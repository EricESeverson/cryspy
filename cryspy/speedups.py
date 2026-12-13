"""Faster quadratic sieve and index calculus, one change at a time.

The versions in factoring.py and dlog.py are the ones from the board. This
module keeps their ideas and changes how the work is done, so that each
change can be switched on and off and timed (issues #44, #45, #46):

    factor_qs_fast(n, ...)                 the quadratic sieve
    dlog_index_calculus_fast(g, h, p, ...) index calculus
    is_smooth_fast(a, primes)              smoothness, with a quick test first

The changes, each a keyword argument of factor_qs_fast:

    roots="tonelli"   square roots of n mod q by Tonelli-Shanks, not by
                      trying every r (the old way: roots="wheel")
    numpy=True        add ln q to a whole stride of the sieve array at
                      once, instead of one x at a time in a Python loop
    powers=True       also sieve by q^2, q^3, ... (the old slack of 2 ln B
                      was there to make up for skipping them)
    small=30          do not sieve by primes below 30: they add little and
                      cost the most steps (they still count when checking)
    slack=2.0         keep x when the logs add up to ln(x^2 - n) - slack ln B
    cores=1           how many processes collect relations
    save="file"       relations go to this file as they are found, and a
                      stopped run picks up where it left off

Two changes are always on: an x that passes the sieve is only divided by
the primes the sieve says divide it, and the linear algebra mod 2 keeps
each row as one Python int (bit j set when prime j has an odd exponent)
and runs as the relations come in.

    from cryspy.speedups import factor_qs_fast
    factor_qs_fast(n, cores=8, save="relations.jsonl")
"""
import json
import math
import os
import random
import time
from collections import deque

from .factoring import L, MIN_B, is_smooth
from .number_theory import (crt, factor, factorize, find_gen, gcd, is_gen,
                            is_prime, isqrt, mult_inverse, primes_under)


# ---------------------------------------------------------------------------
# Square roots mod q.
# ---------------------------------------------------------------------------

def sqrt_mod_prime(a: int, q: int) -> list[int]:
    """The r mod q with r^2 = a mod q, by Tonelli-Shanks (q prime).

    Args:
        a: any integer
        q: a prime

    Returns:
        the square roots, smallest first (empty if a is not a square mod q)
    """
    a %= q
    if q == 2 or a == 0:
        return [a]
    if pow(a, (q - 1) // 2, q) != 1:
        return []                        # Euler's criterion: not a square
    if q % 4 == 3:
        r = pow(a, (q + 1) // 4, q)
    else:
        s, t = 0, q - 1                  # q - 1 = 2^s t, t odd
        while t % 2 == 0:
            s, t = s + 1, t // 2
        z = 2
        while pow(z, (q - 1) // 2, q) != q - 1:
            z += 1                       # a non-square
        m, c, u, r = s, pow(z, t, q), pow(a, t, q), pow(a, (t + 1) // 2, q)
        while u != 1:
            i, u2 = 0, u
            while u2 != 1:
                u2, i = u2 * u2 % q, i + 1
            b = pow(c, 1 << (m - i - 1), q)
            m, c, u, r = i, b * b % q, u * b * b % q, r * b % q
    return sorted({r, q - r})


def square_roots_mod_wheel(n: int, q: int) -> list[int]:
    """The old way: try every r mod q."""
    return [r for r in range(q) if r * r % q == n % q]


def lift_root(n: int, q: int, k: int, r: int) -> int:
    """Hensel: from r^2 = n mod q^k (q odd, q not dividing r), the root mod q^(k+1)."""
    m = q ** (k + 1)
    return (r - (r * r - n) * pow(2 * r, -1, m)) % m


# ---------------------------------------------------------------------------
# Smoothness with a quick test first (issue #44).
# a is B-smooth exactly when a divides a big enough power of P, the product
# of the primes up to B. So compute P mod a, square it a few times mod a,
# and see if that is 0. Only the few a that pass are divided out.
# ---------------------------------------------------------------------------

def is_smooth_fast(a: int, primes: list[int], product: int | None = None) -> list[int] | None:
    """Like is_smooth, but almost every non-smooth a is thrown out after one
    reduction mod a and a few squarings.

    Args:
        a: a positive integer
        primes: the factor base
        product: the product of the primes (pass it in to save recomputing it)

    Returns:
        a list e with a = product of primes[i] ** e[i], or None
    """
    if a <= 1:
        return [0] * len(primes) if a == 1 else None
    if product is None:
        product = math.prod(primes)
    r = product % a
    for _ in range(max(1, (a.bit_length()).bit_length())):
        if r == 0:
            break
        r = r * r % a
    if r != 0:
        return None
    return is_smooth(a, primes)


# ---------------------------------------------------------------------------
# Linear algebra mod 2, one relation at a time.
# Each row is an int: bit j is 1 when prime j has an odd exponent. Adding
# rows mod 2 is ^. A row that reduces to 0 is a set of relations that
# multiply to a square, and we try it at once.
# ---------------------------------------------------------------------------

class SquareFinder:
    """Gaussian elimination mod 2, fed one relation at a time."""

    def __init__(self):
        self.pivots = {}                 # top bit -> (row, which relations)
        self.count = 0

    def add(self, row: int) -> int | None:
        """Adds a row; returns the set of relations (as bits) when it reduces to 0."""
        used = 1 << self.count
        self.count += 1
        while row:
            top = row.bit_length() - 1
            if top not in self.pivots:
                self.pivots[top] = (row, used)
                return None
            prow, pused = self.pivots[top]
            row, used = row ^ prow, used ^ pused
        return used


def try_square(n: int, relations: list, used: int, primes: list[int]) -> int | None:
    """X = product of x, Y = product of q^(half the total exponent); gcd(X - Y, n)."""
    X, total, i = 1, {}, 0
    while used:
        if used & 1:
            x, exps = relations[i]
            X = X * x % n
            for j, e in exps:
                total[j] = total.get(j, 0) + e
        used >>= 1
        i += 1
    Y = 1
    for j, t in total.items():
        Y = Y * pow(primes[j], t // 2, n) % n
    d = gcd(X - Y, n)
    return d if 1 < d < n else None


# ---------------------------------------------------------------------------
# The sieve. Block b covers x = start + b width, ..., start + (b + 1) width - 1,
# start = isqrt(n) + 1. Blocks are independent, so processes can take
# different blocks. The setup is a module-level dict so that each process
# builds it once.
# ---------------------------------------------------------------------------

_S = {}


def _setup(n, B, roots="tonelli", powers=True, small=30, slack=2.0,
           width=1 << 20, numpy=True):
    """Factor base, roots, and everything a block needs."""
    find_roots = sqrt_mod_prime if roots == "tonelli" else square_roots_mod_wheel
    primes, rts = [], []
    for q in primes_under(max(B, MIN_B)):
        r = find_roots(n, q)
        if r:
            primes.append(q)
            rts.append(r)
    # what gets sieved: (modulus, roots, ln q)
    sieve = []
    for q, r in zip(primes, rts):
        if q < small or n % q == 0:
            continue
        lq = math.log(q)
        sieve.append((q, r, lq))
        if powers and q > 2:
            k, roots_k, qk = 1, list(r), q
            while qk * q <= max(B, width):
                roots_k = [lift_root(n, q, k, x) for x in roots_k]
                k, qk = k + 1, qk * q
                sieve.append((qk, roots_k, lq))
    _S.clear()
    _S.update(n=n, primes=primes, roots=rts, sieve=sieve, width=width,
              start=isqrt(n) + 1, slack=slack * math.log(primes[-1]),
              numpy=numpy)
    if numpy:
        import numpy as np
        _S["np"] = np
        _S["Q"] = np.array(primes, dtype=np.int64)
        _S["R1"] = np.array([r[0] for r in rts], dtype=np.int64)
        _S["R2"] = np.array([r[-1] for r in rts], dtype=np.int64)


def _block(b):
    """The relations (x, [(j, e), ...]) with x in block b."""
    S = _S
    n, width, primes = S["n"], S["width"], S["primes"]
    start = S["start"] + b * width
    r0 = start - 1                       # x = r0 + 1 + i
    if S["numpy"]:
        np = S["np"]
        logs = np.zeros(width, dtype=np.float32)
        for q, rs, lq in S["sieve"]:
            s = start % q
            for r in rs:
                logs[(r - s) % q::q] += lq
        # ln(x^2 - n) for each x in the block, in floating point
        i = np.arange(width, dtype=np.float64)
        base = float(start * start - n)
        target = np.log(base + i * (2.0 * start + i)) - S["slack"]
        hits = np.nonzero(logs > target)[0].tolist()
        # which primes divide x^2 - n: exactly those with x = a root mod q
        Q, s = S["Q"], np.array([start % q for q in primes], dtype=np.int64)
        o1, o2 = (S["R1"] - s) % Q, (S["R2"] - s) % Q
    else:
        logs = [0.0] * width
        for q, rs, lq in S["sieve"]:
            s = start % q
            for r in rs:
                for k in range((r - s) % q, width, q):
                    logs[k] += lq
        hits = [k for k in range(width)
                if logs[k] > math.log((start + k) ** 2 - n) - S["slack"]]
    found = []
    for k in hits:
        x = start + k
        v = x * x - n
        if S["numpy"]:
            js = np.nonzero(((k - o1) % Q == 0) | ((k - o2) % Q == 0))[0].tolist()
        else:
            js = [j for j, q in enumerate(primes) if v % q == 0]
        exps = []
        for j in js:
            q, e = primes[j], 0
            while v % q == 0:
                v //= q
                e += 1
            exps.append((j, e))
        if v == 1:
            found.append((x, exps))
    return found


def _init_worker(args):
    _setup(*args)


def factor_qs_fast(n: int, B: int | None = None, c: float = 0.5, *,
                   roots: str = "tonelli", numpy: bool = True,
                   powers: bool = True, small: int = 30, slack: float = 2.0,
                   width: int = 1 << 20, cores: int = 1,
                   save: str | None = None, time_limit: float | None = None,
                   log=None) -> int | None:
    """Finds a factor of n by the quadratic sieve, with the changes above.

    Args:
        n: the number to factor
        B: the smoothness bound; by default L(n)^c
        c: the exponent for the default B (issue #46)
        roots, numpy, powers, small, slack, width: see the module docstring
        cores: processes collecting relations
        save: file for relations; a run with the same n, B and width resumes
        time_limit: give up (returning None) after this many seconds; with
            save, the next run picks up from there
        log: a function to call with progress lines (for example print)

    Returns:
        a factor d of n with 1 < d < n, or None if n is prime or time ran out
    """
    if n < 10 ** 12:
        d = factor(n)
        return d if d and 1 < d < n else None
    if n % 2 == 0:
        return 2
    s = isqrt(n)
    if s * s == n:
        return s
    if is_prime(n):
        return None
    if B is None:
        B = int(L(n) ** c)
    t0 = time.time()
    args = (n, B, roots, powers, small, slack, width, numpy)
    _setup(*args)
    primes = _S["primes"]
    for q in primes:
        if n % q == 0:
            return q
    if log:
        log(f"{len(str(n))} digits, B = {B}, {len(primes)} primes, "
            f"setup {time.time() - t0:.1f} s")

    relations, finder, loaded = [], SquareFinder(), []
    first = 0
    header = {"n": str(n), "B": B, "width": width}
    if save and os.path.exists(save):
        with open(save) as f:
            lines = [json.loads(line) for line in f if line.strip()]
        if lines and lines[0] == header:
            for rec in lines[1:]:
                loaded += [(int(x), [tuple(p) for p in e]) for x, e in rec["rels"]]
                first = rec["block"] + 1
            if log:
                log(f"resumed: {len(loaded)} relations, from block {first}")
    if save and first == 0:
        with open(save, "w") as f:
            f.write(json.dumps(header) + "\n")

    def take(rels):
        for x, exps in rels:
            relations.append((x, exps))
            row = 0
            for j, e in exps:
                if e % 2:
                    row |= 1 << j
            used = finder.add(row)
            if used is not None:
                d = try_square(n, relations, used, primes)
                if d:
                    return d
        return None

    d = take(loaded)
    if d:
        return d

    said = [0.0]

    def record(b, rels):
        if save:
            with open(save, "a") as f:
                f.write(json.dumps({"block": b, "rels": [[str(x), e] for x, e in rels]}) + "\n")
        if log and time.time() - said[0] > 60:
            said[0] = time.time()
            log(f"block {b}: {len(relations)} relations of {len(primes)}, "
                f"{time.time() - t0:.0f} s")

    if cores <= 1:
        b = first
        while True:
            rels = _block(b)
            record(b, rels)
            d = take(rels)
            if d:
                return d
            if time_limit and time.time() - t0 > time_limit:
                return None
            b += 1
    import multiprocessing as mp
    with mp.get_context("spawn").Pool(cores, _init_worker, (args,)) as pool:
        pending, b = deque(), first
        while True:
            while len(pending) < 2 * cores:
                pending.append((b, pool.apply_async(_block, (b,))))
                b += 1
            bb, job = pending.popleft()
            rels = job.get()
            record(bb, rels)
            d = take(rels)
            if d:
                pool.terminate()
                return d
            if time_limit and time.time() - t0 > time_limit:
                pool.terminate()
                return None


# ---------------------------------------------------------------------------
# Index calculus with the quick smoothness test, and relations collected by
# several processes.
# ---------------------------------------------------------------------------

_I = {}


def _ic_init(g, p, primes, step="multiply"):
    _I.update(g=g, p=p, primes=primes, product=math.prod(primes), step=step)


def _ic_batch(args):
    """Try `tries` values of y; return the (y, exponents) with g^y smooth.

    step="random": a new random y each time, so one pow per try.
    step="multiply": a random start y, then y + 1, y + 2, ..., so going
    from g^y to g^(y+1) is one multiplication by g.
    """
    seed, tries = args
    rng = random.Random(seed)
    g, p, primes, product = _I["g"], _I["p"], _I["primes"], _I["product"]
    found = []
    if _I["step"] == "multiply":
        y = rng.randrange(p - 1)
        a = pow(g, y, p)
        for _ in range(tries):
            e = is_smooth_fast(a, primes, product)
            if e is not None:
                found.append((y, e))
            a, y = a * g % p, y + 1
        return found
    for _ in range(tries):
        y = rng.randrange(p - 1)
        e = is_smooth_fast(pow(g, y, p), primes, product)
        if e is not None:
            found.append((y, e))
    return found


def index_calculus_table_fast(g: int, p: int, B: int | None = None, c: float = 0.5,
                              cores: int = 1, tries: int = 20000, step: str = "multiply",
                              time_limit: float | None = None, log=None) -> dict[int, int] | None:
    """index_calculus_table, with is_smooth_fast and several processes.

    Args:
        g: a generator mod p
        p: prime modulus
        B: the smoothness bound; by default L(p)^c
        c: the exponent for the default B
        cores: processes collecting relations
        tries: values of y per batch
        step: "multiply" (y, y + 1, ...) or "random" (a new random y each try)
        time_limit: give up (returning None) after this many seconds
        log: a function to call with progress lines

    Returns:
        {prime: log_g(prime) mod p - 1}, or None if time ran out
    """
    from .dlog import EquationsMod
    if B is None:
        B = int(L(p) ** c)
    primes = [q for q in primes_under(max(B, 10)) if q < p]
    systems = [EquationsMod(len(primes), q, e) for q, e in factorize(p - 1).items()]
    t0, found, said = time.time(), 0, 0.0

    def take(rels):
        nonlocal found, said
        for y, e in rels:
            found += 1
            for s in systems:
                if not s.solved():
                    s.add(e, y)
        if log and time.time() - said > 60:
            said = time.time()
            log(f"{found} relations, {min(len(s.pivots) for s in systems)} of "
                f"{len(primes)} pivots, {time.time() - t0:.0f} s")
        if time_limit and time.time() - t0 > time_limit:
            raise TimeoutError
        return all(s.solved() for s in systems)

    seeds = (random.randrange(1 << 60) for _ in iter(int, 1))
    try:
        if cores <= 1:
            _ic_init(g, p, primes, step)
            while not take(_ic_batch((next(seeds), tries))):
                pass
        else:
            import multiprocessing as mp
            with mp.get_context("spawn").Pool(cores, _ic_init, (g, p, primes, step)) as pool:
                for rels in pool.imap_unordered(_ic_batch, ((next(seeds), tries) for _ in range(10 ** 9))):
                    if take(rels):
                        pool.terminate()
                        break
    except TimeoutError:
        return None
    logs = [s.answer() for s in systems]
    return {q: crt(*((answer[i], s.m) for answer, s in zip(logs, systems)))[0]
            for i, q in enumerate(primes)}


def index_calculus_descent_fast(g: int, h: int, p: int, table: dict[int, int]) -> int:
    """index_calculus_descent, with is_smooth_fast."""
    primes = sorted(table)
    product = math.prod(primes)
    while True:
        j = random.randrange(p - 1)
        e = is_smooth_fast(h * pow(g, -j, p) % p, primes, product)
        if e is not None:
            return (sum(a * table[q] for a, q in zip(e, primes)) + j) % (p - 1)


def dlog_index_calculus_fast(g: int, h: int, p: int, B: int | None = None,
                             c: float = 0.5, cores: int = 1, step: str = "multiply",
                             time_limit: float | None = None, log=None) -> int | None:
    """dlog_index_calculus, with the table built by index_calculus_table_fast.

    Args:
        g: log base
        h: log value
        p: prime modulus
        B: the smoothness bound; by default L(p)^c
        c: the exponent for the default B
        cores: processes collecting relations
        step: how to choose y, see index_calculus_table_fast
        time_limit: give up (returning None) after this many seconds of
            collecting relations
        log: a function to call with progress lines

    Returns:
        x with g^x = h mod p, or None if h is not a power of g or time ran out
    """
    from .dlog import dlog_slow
    h %= p
    if h == 0:
        return None
    if p < 20:
        return dlog_slow(g, h, p)
    r = g if is_gen(g, p) else find_gen(p)
    table = index_calculus_table_fast(r, p, B, c, cores, step=step,
                                      time_limit=time_limit, log=log)
    if table is None:
        return None
    log_h = index_calculus_descent_fast(r, h, p, table)
    if r == g:
        return log_h
    log_g = index_calculus_descent_fast(r, g, p, table)
    n = p - 1
    d = gcd(log_g, n)
    if log_h % d != 0:
        return None
    return (log_h // d) * mult_inverse(log_g // d, n // d) % (n // d)
