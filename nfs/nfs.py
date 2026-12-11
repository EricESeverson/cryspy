"""The whole number field sieve, one step after another.

    factor(n, f, m)    f monic, f(m) = 0 mod n; returns a factor of n or None

For GNFS get (f, m) from base_m(n, d); for SNFS write them down by hand,
or use power_form for numbers like 10^e + k.
"""
import time
from math import gcd, log

from .factor_bases import algebraic_base, character_base, rational_base
from .linear_algebra import column_index, dependencies, row_bits
from .polynomials import evaluate
from .sieve import find_relations
from .square_root import inert_prime, try_dependency


def factor(n, f, m, B=1000, A=10000, chars=20, extra=20, slack=None,
           max_b=100000, verbose=True, show_relations=0):
    """Number field sieve on n with polynomial f and root m.

    B       factor base bound (both sides)
    A       sieve half-width: a runs over [-A, A) on each line b
    chars   number of quadratic character columns
    extra   relations beyond the number of columns, so dependencies exist
    slack   how far (in natural log) a sieved total may fall short of
            log|value| and still be trial-divided; default 1.2 log B
    """
    say = print if verbose else (lambda *args: None)
    t0 = time.time()
    if evaluate(f, m, n) != 0:
        raise ValueError("f(m) is not 0 mod n")
    if f[-1] != 1:
        raise ValueError("f must be monic")

    say(f"n = {n}  ({len(str(n))} digits)")
    say(f"f(x) = {_show(f)},  m = {m}")

    rat = rational_base(B)
    for p in rat:                               # a factor base prime may divide n
        if n % p == 0:
            say(f"{p} divides n (found while building the factor base)")
            return p
    alg = algebraic_base(f, B)
    ch = character_base(f, B, chars)
    index = column_index(rat, alg, ch)
    columns = len(index)
    say(f"factor bases: {len(rat)} rational primes, {len(alg)} algebraic pairs (p, r), "
        f"{len(ch)} characters; {columns} columns in all")

    say(f"sieving a in [-{A}, {A}) for b = 1, 2, ... until {columns + extra} relations")
    relations, b_end = find_relations(f, m, A, rat, alg, columns + extra,
                                      slack=slack, max_b=max_b, verbose=verbose)
    t1 = time.time()
    say(f"  done at b = {b_end - 1}, {t1 - t0:.1f} s")
    for rel in relations[:show_relations]:
        say(f"  (a, b) = ({rel.a}, {rel.b}):  a - bm = {_show_factored(rel.rational)},"
            f"  norm = {_show_factored({p: e for (p, _), e in rel.algebraic.items()})}")

    rows = [row_bits(rel, index, ch) for rel in relations]
    deps = dependencies(rows)
    t2 = time.time()
    say(f"linear algebra: {len(deps)} dependencies, {t2 - t1:.1f} s")

    p = inert_prime(f, B + 1)
    say(f"square roots in Z[alpha] via the field F_p[x]/(f), p = {p}")
    for k, dep in enumerate(deps, 1):
        g, x, y = try_dependency(relations, dep, f, m, n, p)
        if y is None:
            say(f"  dependency {k} ({len(dep)} relations): not a square in Z[alpha]")
            continue
        say(f"  dependency {k} ({len(dep)} relations): x = {x}, y = {y}, "
            f"gcd(x - y, n) = {gcd(x - y, n)}")
        if g:
            say(f"n = {g} * {n // g}   ({time.time() - t0:.1f} s in all)")
            return g
    say("no dependency split n; try more relations or more characters")
    return None


def _show(f):
    terms = []
    for i in range(len(f) - 1, -1, -1):
        c = f[i]
        if c == 0:
            continue
        x = "" if i == 0 else "x" if i == 1 else f"x^{i}"
        coef = str(c) if (c != 1 or i == 0) else ""
        terms.append(f"{coef}{x}")
    return " + ".join(terms).replace("+ -", "- ")


def _show_factored(exps):
    parts = []
    for p in sorted(exps):
        e = exps[p]
        parts.append(str(p) if e == 1 else f"{p}^{e}")
    return " * ".join(parts) if parts else "1"
