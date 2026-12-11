"""Line sieve: find pairs (a, b) where both sides are smooth.

For each b = 1, 2, 3, ... we look at a in [-A, A) and want
    rational side   a - b*m              to be B-smooth, and
    algebraic side  F(a, b) = b^d f(a/b) to be B-smooth,
with gcd(a, b) = 1.

Like the quadratic sieve, we never divide until the end. For each prime
p, the a's where p divides a - b*m form one residue class, a = b*m mod p,
so we add log p along that arithmetic progression. On the algebraic side
p divides F(a, b) exactly when a = b*r mod p for a root r of f mod p.
Positions whose added logs come close to log|value| on both sides are
candidates, and only those get trial-divided.
"""
from math import gcd, log

import numpy as np

from .polynomials import homogeneous


class Relation:
    """One pair (a, b) with both sides fully factored."""

    def __init__(self, a, b, rational, algebraic):
        self.a, self.b = a, b
        self.rational = rational    # {p: exponent}, with -1 for the sign
        self.algebraic = algebraic  # {(p, r): exponent}

    def __repr__(self):
        return f"Relation(a={self.a}, b={self.b})"


def _factor_over(value, primes):
    """Exponents of `value` over `primes` (Python ints), or None if not smooth."""
    exps = {}
    for p in primes:
        e = 0
        while value % p == 0:
            value //= p
            e += 1
        if e:
            exps[p] = e
    return exps if abs(value) == 1 else None


def sieve_line(b, f, m, A, rat_primes, alg_pairs, slack, arrays):
    """All relations with this b and -A <= a < A."""
    P, logP, m_mod, Q, R, logQ = arrays
    a0 = -A
    width = 2 * A
    a = np.arange(a0, a0 + width, dtype=np.float64)

    # Rational side: p | a - b*m  <=>  a = b*m (mod p).
    rat = np.zeros(width, dtype=np.float32)
    starts = (b * m_mod - a0) % P
    for p, s, lp in zip(P.tolist(), starts.tolist(), logP.tolist()):
        rat[s::p] += lp

    # Algebraic side: p | F(a, b)  <=>  a = b*r (mod p) for a root r.
    alg = np.zeros(width, dtype=np.float32)
    starts = (b * R - a0) % Q
    for q, s, lq in zip(Q.tolist(), starts.tolist(), logQ.tolist()):
        alg[s::q] += lq

    # Sizes of the two values, in floating point (only logs are needed).
    rat_size = np.log(np.abs(a - float(b) * float(m)) + 1)
    d = len(f) - 1
    v = np.full(width, float(f[d]))
    for i in range(d - 1, -1, -1):
        v = v * a + float(f[i]) * float(b) ** (d - i)
    alg_size = np.log(np.abs(v) + 1)

    hits = np.nonzero((rat >= rat_size - slack) & (alg >= alg_size - slack))[0]

    relations = []
    for i in hits.tolist():
        a_val = a0 + i
        if gcd(a_val, b) != 1:
            continue
        r_val = a_val - b * m
        n_val = homogeneous(f, a_val, b)
        if r_val == 0 or n_val == 0:
            continue
        # Only the primes whose progression passes through this a.
        rp = P[(a_val - b * m_mod) % P == 0].tolist()
        rexps = _factor_over(abs(r_val), rp)
        if rexps is None:
            continue
        hit = (a_val - b * R) % Q == 0
        aq, ar = Q[hit].tolist(), R[hit].tolist()
        aexps = _factor_over(abs(n_val), aq)
        if aexps is None:
            continue
        if r_val < 0:
            rexps[-1] = 1
        algebraic = {(q, r): aexps[q] for q, r in zip(aq, ar)}
        relations.append(Relation(a_val, b, rexps, algebraic))
    return relations


def find_relations(f, m, A, rat_primes, alg_pairs, needed, slack=None,
                   b_start=1, max_b=100000, verbose=False, report_every=50):
    """Sieve b = b_start, b_start + 1, ... until `needed` relations are found.

    Stops with an error past max_b: the values grow with b, so a run that
    is far short by then needs a bigger B or A, not more lines.
    """
    B = max(rat_primes[-1], alg_pairs[-1][0])
    if slack is None:
        slack = 1.2 * log(B)
    P = np.array(rat_primes, dtype=np.int64)
    m_mod = np.array([m % p for p in rat_primes], dtype=np.int64)
    Q = np.array([p for p, _ in alg_pairs], dtype=np.int64)
    R = np.array([r for _, r in alg_pairs], dtype=np.int64)
    arrays = (P, np.log(P).astype(np.float32), m_mod, Q, R,
              np.log(Q).astype(np.float32))

    relations, b = [], b_start
    while len(relations) < needed:
        relations += sieve_line(b, f, m, A, rat_primes, alg_pairs, slack, arrays)
        if verbose and b % report_every == 0:
            print(f"  b = {b}: {len(relations)} of {needed} relations")
        b += 1
        if b > max_b:
            raise RuntimeError(f"only {len(relations)} of {needed} relations by b = {max_b}; "
                               "raise B or A")
    return relations[:needed], b
