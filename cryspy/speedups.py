"""Faster quadratic sieve and index calculus, one change at a time.

The versions in factoring.py and discrete_log.py are the ones from the board. This
module keeps their ideas and changes how the work is done, so that each
change can be switched on and off and timed:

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

    cp.factor_qs_fast(n, cores=8, save="relations.jsonl")
"""
import itertools
import json
import math
import os
import sqlite3
import tempfile
import time
from collections import deque
from contextlib import closing, nullcontext

from . import prng
from .factoring import L, MIN_B, is_smooth
from .number_theory import (crt, factor, factorize, gcd, is_gen,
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
# Smoothness with a quick test first.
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

# The biggest smoothness bound these methods will build a factor base for.
# primes_under(B) keeps a list of B entries, so a bound much past this runs
# out of memory before any work starts.
MAX_B = 2 * 10 ** 7


def _check_bound(B: int, what: str) -> None:
    """Raise ValueError when the smoothness bound B is too big to sieve up to."""
    if B > MAX_B:
        raise ValueError(f"{what}: the smoothness bound B = {B} is bigger than "
                         f"MAX_B = {MAX_B}, so the number is too big for this method")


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
        c: the exponent for the default B
        roots, numpy, powers, small, slack, width: see the module docstring
        cores: processes collecting relations
        save: file for relations; a run with the same n, B and width resumes
        time_limit: give up (returning None) after this many seconds; with
            save, the next run picks up from there. Checked between blocks
            of the sieve, so a run can go a little past it. Numbers below
            10^12 are factored directly and ignore it.
        log: a function to call with progress lines (for example print)

    Returns:
        a factor d of n with 1 < d < n, or None if n is prime or time ran out

    Raises:
        ValueError: if B is bigger than MAX_B, or save holds a different run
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
    _check_bound(B, "factor_qs_fast")
    if time_limit is not None and time_limit <= 0:
        return None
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
        if lines and lines[0] != header:
            raise ValueError(f"{save} holds relations for a different run "
                             f"({lines[0]}); pass a new file name")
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
            if time_limit is not None and time.time() - t0 > time_limit:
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
            if time_limit is not None and time.time() - t0 > time_limit:
                pool.terminate()
                return None


# ---------------------------------------------------------------------------
# Index calculus experiments. Workers collect relations. The parent reduces
# them over the prime powers dividing p - 1, and owns the checkpoint file.


_I = {}
_SIEVE_LINES = 8


def _half_size_ratio(a, p, root):
    """Return r, t with r = a*t mod p and r, abs(t) <= floor(sqrt(p))."""
    old_r, r, old_t, t = p, a, 0, 1
    while r > root:
        q, remainder = divmod(old_r, r)
        old_r, r, old_t, t = r, remainder, t, old_t - q * t
    return r, t


def _half_size_relation(a, y, p, root, primes, product):
    r, t = _half_size_ratio(a, p, root)
    numerator = is_smooth_fast(r, primes, product)
    if numerator is None:
        return None
    denominator = is_smooth_fast(abs(t), primes, product)
    if denominator is None:
        return None
    rhs = y - ((p - 1) // 2 if t < 0 else 0)
    return rhs, [up - down for up, down in zip(numerator, denominator)]


def _ic_context(g, p, primes, step, mode, sieve_size):
    settings = {"g": g, "p": p, "primes": primes, "product": math.prod(primes),
                "step": step, "mode": mode, "root": isqrt(p), "sieve_size": sieve_size}
    if mode == "sieve":
        import numpy as np

        H = settings["root"] + 1
        settings.update(np=np, H=H, J=H * H - p, log_primes=[math.log(q) for q in primes])
    return settings


def _ic_init(*args):
    _I.update(_ic_context(*args))


def _linear_sieve_hits(intercept, slope, width, primes, log_primes, np):
    """Sieve all prime powers, then return positions that could be smooth."""
    scores = np.zeros(width, dtype=np.float64)
    for q, log_q in zip(primes, log_primes):
        a, b = intercept, slope
        while a % q == 0 and b % q == 0:
            scores += log_q
            a, b = a // q, b // q
        if b % q == 0:
            continue
        modulus = q
        while True:
            first = -a * pow(b, -1, modulus) % modulus
            if first >= width:
                break
            if modulus >= width:
                # Only one candidate in this progression. Finish its valuation.
                value = (a + b * first) // (modulus // q)
                while value % q == 0:
                    scores[first] += log_q
                    value //= q
                break
            scores[first::modulus] += log_q
            modulus *= q
    targets = np.log(float(intercept) + float(slope) * np.arange(width))
    return np.flatnonzero(scores >= targets - 1e-6).tolist()


def _ic_sieve_batch(number, settings):
    """The smooth products (H + a)(H + b), for a short block of rows a."""
    H, J, size = settings["H"], settings["J"], settings["sieve_size"]
    primes, product = settings["primes"], settings["product"]
    found = []
    start = number * _SIEVE_LINES
    for a in range(start, min(start + _SIEVE_LINES, size)):
        slope = H + a
        intercept = J + a * H + a * slope
        hits = _linear_sieve_hits(intercept, slope, size - a, primes,
                                  settings["log_primes"], settings["np"])
        for offset in hits:
            exponents = is_smooth_fast(intercept + slope * offset, primes, product)
            if exponents is not None:
                found.append((a, a + offset, [(i, e) for i, e in enumerate(exponents) if e]))
    return found


def _ic_batch(args, settings=None):
    if settings is None:
        settings = _I
    number, seed, tries = args
    if settings["mode"] == "sieve":
        return _ic_sieve_batch(number, settings)
    rng = prng.ChaCha20Random(seed + number)
    g, p, primes, product = (settings[key] for key in ("g", "p", "primes", "product"))
    step, halves, root = settings["step"], settings["mode"] == "halves", settings["root"]
    y = rng.randrange(p - 1)
    a = pow(g, y, p)
    found = []
    for _ in range(tries):
        if halves:
            relation = _half_size_relation(a, y, p, root, primes, product)
        else:
            exponents = is_smooth_fast(a, primes, product)
            relation = (y, exponents) if exponents is not None else None
        if relation is not None:
            found.append(relation)
        if step == "multiply":
            a, y = a * g % p, y + 1
        else:
            y = rng.randrange(p - 1)
            a = pow(g, y, p)
    return found


def _add_weights(left, right, scale):
    for column, value in right.items():
        new = left.get(column, 0) + scale * value
        if new:
            left[column] = new
        else:
            left.pop(column, None)


class _SieveRelations:
    """Eliminate auxiliary logs using a signed spanning forest.

    A tree edge writes one auxiliary log as +/- another plus prime logs.
    Even cycles give equations on prime logs directly. An odd cycle gives
    twice a root log. Keep one of these per component and subtract others
    from it, so elimination never divides by 2, even modulo a power of 2.
    """

    def __init__(self):
        self.parents = {}
        self.sizes = {}
        self.odd_cycles = {}

    def _root(self, node):
        if node not in self.parents:
            self.sizes.setdefault(node, 1)
            return node, 1, {}
        parent, sign, weight = self.parents[node]
        root, parent_sign, parent_weight = self._root(parent)
        if parent != root:
            weight = weight.copy()
            _add_weights(weight, parent_weight, sign)
            self.parents[node] = root, sign * parent_sign, weight
        return root, sign * parent_sign, weight

    def _odd_cycle(self, root, weight):
        previous = self.odd_cycles.get(root)
        if previous is None:
            self.odd_cycles[root] = weight
            return None
        _add_weights(weight, previous, -1)
        return weight

    def add(self, a, b, exponents):
        left, left_sign, left_weight = self._root(a)
        right, right_sign, right_weight = self._root(b)
        weight = dict(exponents)
        _add_weights(weight, left_weight, -1)
        _add_weights(weight, right_weight, -1)
        if left == right:
            if left_sign != right_sign:
                return weight
            return self._odd_cycle(left, {j: left_sign * v for j, v in weight.items()})

        # Attach the smaller tree to the larger, expressing its root in
        # terms of the surviving root. Transfer any odd cycle as well.
        if self.sizes[left] < self.sizes[right]:
            left, right, left_sign, right_sign = right, left, right_sign, left_sign
        sign = -left_sign * right_sign
        weight = {j: right_sign * v for j, v in weight.items()}
        self.parents[right] = left, sign, weight
        self.sizes[left] += self.sizes.pop(right)
        odd = self.odd_cycles.pop(right, None)
        if odd is not None:
            _add_weights(odd, weight, -2)
            return self._odd_cycle(left, {j: sign * v for j, v in odd.items()})
        return None


def _ic_normalization(g, p, primes, seed, deadline):
    product = math.prod(primes)
    exponents = is_smooth_fast(g, primes, product)
    if exponents is not None:
        return 1, exponents
    # For a generator outside the factor base, use a known power whose
    # smooth fraction gives a unit right-hand side modulo p - 1.
    rng = prng.ChaCha20Random(seed)
    for _ in range(4096):
        if time.monotonic() >= deadline:
            break
        y = rng.randrange(p - 1)
        relation = _half_size_relation(pow(g, y, p), y, p, isqrt(p), primes, product)
        if relation is not None and math.gcd(relation[0], p - 1) == 1:
            return relation
    return None


def _ic_checkpoint(connection, config, seed):
    """Create or validate the checkpoint and return its original seed."""
    with connection:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute("CREATE TABLE IF NOT EXISTS metadata (config TEXT, seed INTEGER)")
        connection.execute("CREATE TABLE IF NOT EXISTS batches (number INTEGER PRIMARY KEY, rows TEXT)")
        row = connection.execute("SELECT config, seed FROM metadata").fetchone()
        encoded = json.dumps(config, sort_keys=True)
        if row is None:
            connection.execute("INSERT INTO metadata VALUES (?, ?)", (encoded, seed))
            return seed
        if row[0] != encoded:
            raise ValueError("Checkpoint belongs to a different index-calculus problem or configuration")
        return row[1]


def _ic_write_table(path, document):
    path = os.fspath(path)
    with tempfile.NamedTemporaryFile(mode="w", dir=os.path.dirname(path) or ".",
                                     delete=False) as target:
        try:
            json.dump(document, target, indent=2)
            target.write("\n")
            target.close()
            os.replace(target.name, path)
        finally:
            if os.path.exists(target.name):
                os.unlink(target.name)


def _ic_collect(g, p, primes, order, config, cores, tries, step, seed, deadline,
                started, log, connection, metrics=None):
    from .discrete_log import EquationsMod

    mode, width = config["mode"], config["sieve_size"]
    count = len(primes)
    systems = [EquationsMod(count, q, e) for q, e in order.items()]
    forest = _SieveRelations() if mode == "sieve" else None
    found = equations = 0
    collection_seconds = elimination_seconds = 0.0
    last_report = started

    def report(force=False):
        nonlocal last_report
        now = time.monotonic()
        if force or now - last_report >= 60:
            last_report = now
            pivots = min((len(system.pivots) for system in systems), default=count)
            if metrics is not None:
                metrics.update(relations=found, equations=equations, pivots=pivots,
                               needed=count, collection_seconds=collection_seconds,
                               elimination_seconds=elimination_seconds)
            if log:
                log(f"{found} relations, {pivots} of {count} pivots, {now - started:.1f} s")

    def add(rhs, row):
        nonlocal equations
        equations += 1
        for system in systems:
            if not system.solved():
                system.add(row, rhs)

    def take(rows):
        nonlocal found, elimination_seconds
        tick = time.monotonic()
        for relation in rows:
            if time.monotonic() >= deadline or solved():
                break
            found += 1
            if forest is None:
                rhs, row = relation
            else:
                projected = forest.add(*relation)
                if not projected:
                    continue
                rhs, row = 0, [0] * count
                for column, coefficient in projected.items():
                    row[column] = coefficient
            add(rhs, row)
        elimination_seconds += time.monotonic() - tick
        report()

    def solved():
        return all(system.solved() for system in systems)

    if forest is not None:
        normalization = _ic_normalization(g, p, primes, seed, deadline)
        if normalization is None:
            if log:
                log("No smooth normalization found for this generator and bound")
            report(force=True)
            return None
        add(*normalization)

    first = 0
    if connection is not None:
        for number, rows in connection.execute("SELECT number, rows FROM batches ORDER BY number"):
            take(json.loads(rows))
            first = number + 1
            if solved() or time.monotonic() >= deadline:
                break
        if first and log:
            log(f"resumed: {found} relations from {first} batches")

    def batches():
        numbers = (itertools.count(first) if forest is None
                   else range(first, (width + _SIEVE_LINES - 1) // _SIEVE_LINES))
        return ((number, seed, tries) for number in numbers)

    def keep(task, rows):
        if connection is not None:
            with connection:
                cursor = connection.execute("INSERT OR IGNORE INTO batches VALUES (?, ?)",
                                            (task[0], json.dumps(rows, separators=(",", ":"))))
                if not cursor.rowcount:
                    stored, = connection.execute("SELECT rows FROM batches WHERE number = ?",
                                                 (task[0],)).fetchone()
                    rows = json.loads(stored)
        take(rows)

    if not solved() and time.monotonic() < deadline:
        init_args = (g, p, primes, step, mode, width)
        tasks = batches()
        if cores <= 1:
            settings = _ic_context(*init_args)
            for task in tasks:
                tick = time.monotonic()
                rows = _ic_batch(task, settings)
                collection_seconds += time.monotonic() - tick
                keep(task, rows)
                if solved() or time.monotonic() >= deadline:
                    break
        else:
            import multiprocessing as mp

            with mp.get_context("spawn").Pool(cores, _ic_init, init_args) as pool:
                pending = deque()
                while not solved() and time.monotonic() < deadline:
                    for task in itertools.islice(tasks, 2 * cores - len(pending)):
                        pending.append((task, pool.apply_async(_ic_batch, (task,))))
                    if not pending:
                        break
                    task, result = pending[0]
                    tick = time.monotonic()
                    try:
                        rows = result.get(timeout=max(0, min(1, deadline - tick)))
                    except mp.TimeoutError:
                        collection_seconds += time.monotonic() - tick
                        report()
                    else:
                        collection_seconds += time.monotonic() - tick
                        pending.popleft()
                        keep(task, rows)

    report(force=True)
    if not solved():
        if forest is not None and time.monotonic() < deadline and log:
            log(f"Sieve exhausted at S={width}. Try a larger sieve_size or a different B.")
        return None
    answers = [system.answer() for system in systems]
    table = {q: crt(*((answer[i], system.m) for answer, system in zip(answers, systems)))[0]
             for i, q in enumerate(primes)}
    if any(pow(g, x, p) != q for q, x in table.items()):
        raise ArithmeticError("Index-calculus relations produced an invalid log table")
    return table


def index_calculus_table_fast(g: int, p: int, B: int | None = None, c: float = 0.5,
                              cores: int = 1, tries: int = 20000, step: str = "multiply",
                              time_limit: float | None = None, log=None, *,
                              relations: str = "random", sieve_size: int | None = None,
                              save=None, table_path=None, metrics=None) -> dict[int, int] | None:
    """Build a factor-base log table for a generator of the prime field.

    "random" samples powers of g, "halves" tests their smooth fractions, and
    "sieve" uses a NumPy line sieve on products of values near sqrt(p).
    cores controls the number of collection processes. sieve_size controls
    the number of offsets used by the sieve. A finite sieve can exhaust its
    search region before solving the table.

    Supply save for a resumable SQLite relation file. Its matching g, p, B,
    mode, and sieve range identify a run. A solved table is written to
    table_path, or alongside save as "<save>.table.json". log receives
    progress lines, and metrics can receive the final counters and timings.
    Return None on the time limit, sieve exhaustion, or failed normalization.
    """
    if relations not in ("random", "halves", "sieve"):
        raise ValueError("relations must be random, halves, or sieve")
    if step not in ("multiply", "random"):
        raise ValueError("step must be multiply or random")
    if tries <= 0 or (sieve_size is not None and sieve_size <= 0):
        raise ValueError("tries and sieve_size must be positive")
    started = time.monotonic()
    deadline = started + time_limit if time_limit is not None else math.inf
    if deadline <= started:
        return None
    if B is None:
        B = int(L(p) ** c)
    _check_bound(B, "index_calculus_table_fast")
    primes = [q for q in primes_under(max(B, 10)) if q < p]
    if relations == "sieve":
        width = min(p - isqrt(p) - 1, sieve_size or max(4096, 16 * len(primes)))
    else:
        width = None
    g %= p
    config = {"version": 1, "g": g, "p": p, "B": B, "mode": relations, "sieve_size": width}
    seed = prng.randrange(1 << 60)
    order = factorize(p - 1)
    if metrics is not None:
        metrics.update(B=B, sieve_size=width)
    with closing(sqlite3.connect(save)) if save is not None else nullcontext() as connection:
        if connection is not None:
            seed = _ic_checkpoint(connection, config, seed)
        table = _ic_collect(g, p, primes, order, config, cores, tries, step, seed,
                            deadline, started, log, connection, metrics)
    if table is not None and (table_path is not None or save is not None):
        path = table_path if table_path is not None else f"{os.fspath(save)}.table.json"
        _ic_write_table(path, {**config, "seconds": time.monotonic() - started, "logs": table})
    return table


def index_calculus_descent_fast(g: int, h: int, p: int, table: dict[int, int], *,
                                time_limit: float | None = None) -> int | None:
    """Get a log from a factor-base table using the fast smoothness test."""
    h %= p
    if h == 0:
        return None
    if h == 1:
        return 0
    if h in table:
        return table[h]
    primes = sorted(table)
    product = math.prod(primes)
    deadline = time.monotonic() + time_limit if time_limit is not None else math.inf
    j = 0
    while time.monotonic() < deadline:
        e = is_smooth_fast(h * pow(g, -j, p) % p, primes, product)
        if e is not None:
            return (sum(a * table[q] for a, q in zip(e, primes)) + j) % (p - 1)
        j = prng.randrange(p - 1)
    return None


def dlog_from_table(g, h, p, table, *, time_limit=None):
    """Use a plain log table, or the document loaded from a saved table JSON."""
    if "logs" in table:
        if table["p"] != p or table["g"] != g % p:
            raise ValueError("The saved table uses a different generator or modulus")
        table = table["logs"]
    logs = {int(q): int(x) for q, x in table.items()}
    return index_calculus_descent_fast(g, h, p, logs, time_limit=time_limit)


def dlog_index_calculus_fast(g: int, h: int, p: int, B: int | None = None,
                             c: float = 0.5, cores: int = 1, step: str = "multiply",
                             time_limit: float | None = None, log=None, *,
                             relations: str = "random", sieve_size: int | None = None,
                             save=None, table_path=None) -> int | None:
    """Solve g**x = h mod p with a selectable index-calculus collector.

    See index_calculus_table_fast for the collection options. If g is not
    a generator, build the table for a generator and solve for x afterwards.
    """
    from .discrete_log import dlog_slow

    started = time.monotonic()
    deadline = started + time_limit if time_limit is not None else math.inf
    g, h = g % p, h % p
    if not g or not h:
        return None
    if g == 1:
        return 0 if h == 1 else None
    if p < 20:
        return dlog_slow(g, h, p)
    order = factorize(p - 1)
    r = g
    if not is_gen(g, p, order):
        r = next(candidate for candidate in range(2, p) if is_gen(candidate, p, order))
    table = index_calculus_table_fast(
        r, p, B, c, cores, step=step, time_limit=deadline - time.monotonic(), log=log,
        relations=relations, sieve_size=sieve_size, save=save, table_path=table_path,
    )
    if table is None:
        return None
    log_h = index_calculus_descent_fast(r, h, p, table, time_limit=deadline - time.monotonic())
    if r == g or log_h is None:
        return log_h
    log_g = index_calculus_descent_fast(r, g, p, table, time_limit=deadline - time.monotonic())
    if log_g is None:
        return None
    n = p - 1
    d = gcd(log_g, n)
    if log_h % d != 0:
        return None
    return (log_h // d) * mult_inverse(log_g // d, n // d) % (n // d)
