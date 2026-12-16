"""How long do the finite field discrete logs take? (issue #71)

Run from the top of the repo:

    python -m cryspy.finite_field.dlog_profile               # 5 seconds per solve
    python -m cryspy.finite_field.dlog_profile --limit 20

Every target is made from a known exponent, h = g^x, and the answer is
checked. Building the field and h is not timed; only the solve is. Each
time is the median of 3 solves. A solve past the limit shows "> limit" and
that algorithm is skipped for the bigger fields of the same characteristic.

Tables:

  1. F_(2^n) for several n, plus odd characteristic F_(3^n) and F_(5^n):
     dlog_slow, dlog_window and dlog_pohlig_hellman_iterative.
  2. A proper subgroup: g of small order, dlog_window with and without order=.
  3. Degree-one fields F_p next to the integer solvers in cryspy.dlog,
     to see what the Polynomial layer costs.

Columns: field size q, the order of g, the algorithm, median seconds, and
"entries", the size of the biggest window table the solve built.
"""

import argparse
import random
from itertools import product
from statistics import median

from .. import discrete_log as int_dlog
from ..number_theory import factorize, isqrt, next_prime
from . import FiniteField, Polynomial
from .dlog import dlog_window, dlog_pohlig_hellman_iterative, dlog_slow, order_of
from .scaling import show, timed


def first_irreducible(p, n):
    """The first monic irreducible degree-n polynomial over F_p, in counting order
    of its lower coefficients (so the choice is reproducible)."""
    for low in product(range(p), repeat=n):
        f = Polynomial(list(reversed(low)) + [1])
        if f.is_irreducible(p):
            return f


def describe(f):
    terms = [("x^%d" % i if i > 1 else "x" if i == 1 else "1") if c == 1 else
             (f"{c}x^{i}" if i > 1 else f"{c}x" if i == 1 else str(c))
             for i, c in reversed(list(enumerate(f.coeffs))) if c]
    return " + ".join(terms)


def peak_entries(algorithm, field, g):
    """Table size: m for the window, the biggest m over the primes for Pohlig-Hellman."""
    if algorithm == "slow":
        return 0
    if algorithm == "window":                 # no order= given: searches all of F_q^*
        return isqrt(field.size - 2) + 1
    return max((isqrt(q - 1) + 1 for q in factorize(order_of(field, g))), default=0)


def solve_timed(function, answer_check, limit):
    samples = []
    for _ in range(3):
        box = []
        seconds = timed(lambda: box.append(function()), limit)
        if seconds is None:
            return None
        if not answer_check(box[0]):
            raise AssertionError(f"wrong answer {box[0]!r}")
        samples.append(seconds)
    return median(samples)


def row(q, order, algorithm, seconds, entries, limit, note=""):
    print(f"{q:>16,}  {order:>16,}  {algorithm:<14} {show(seconds, limit):>10}  "
          f"{entries:>10,}  {note}", flush=True)


def header(title):
    print()
    print(title)
    print(f"{'q':>16}  {'order of g':>16}  {'algorithm':<14} {'median':>10}  {'entries':>10}")


def field_table(limit, rng):
    header("1. Fields F_q, g = x")
    cases = [(2, n) for n in (8, 12, 16, 20, 24, 28, 32, 40, 48)] + [(3, 5), (3, 10), (5, 6), (5, 8)]
    solvers = {
        "slow": lambda F, g, h, n: dlog_slow(F, g, h),
        "window": lambda F, g, h, n: dlog_window(F, g, h),
        "pohlig-hellman": lambda F, g, h, n: dlog_pohlig_hellman_iterative(F, g, h),
    }
    gave_up = set()
    for p, n in cases:
        f = first_irreducible(p, n)
        F = FiniteField(p, f)
        g = F.element([0, 1])
        order = order_of(F, g)
        x = rng.randrange(order)
        h = F.power(g, x)
        primes = "*".join(str(r) if e == 1 else f"{r}^{e}" for r, e in sorted(factorize(order).items()))
        print(f"   F_({p}^{n}), f = {describe(f)}, order of g = {primes}")
        for name, solve in solvers.items():
            entries = peak_entries(name, F, g)
            if (p, name) in gave_up or entries > 2 ** 22:
                row(F.size, order, name, None, entries, limit, "skipped")
                continue
            seconds = solve_timed(lambda: solve(F, g, h, order),
                                  lambda y: y is not None and y % order == x, limit)
            if seconds is None:
                gave_up.add((p, name))        # bigger fields of this characteristic are slower still
            row(F.size, order, name, seconds, entries, limit)


def subgroup_table(limit, rng):
    header("2. A proper subgroup: F_(2^24), g = x^(3^2 * 5 * 7 * 13), order 17 * 241 = 4097")
    F = FiniteField(2, first_irreducible(2, 24))
    g = F.power(F.element([0, 1]), 3 ** 2 * 5 * 7 * 13)
    order = order_of(F, g)
    x = rng.randrange(order)
    h = F.power(g, x)
    for label, kwargs in (("window", {}), ("window order=", {"order": order})):
        bound = kwargs.get("order", F.size - 1)
        seconds = solve_timed(lambda: dlog_window(F, g, h, **kwargs),
                              lambda y: y == x, limit)
        row(F.size, order, label, seconds, isqrt(bound - 1) + 1, limit)


def integer_table(limit, rng):
    header("3. Degree-one fields F_p next to cryspy.dlog (same p, g, h)")
    for digits in (4, 6, 8, 10):
        p = next_prime(rng.randrange(10 ** (digits - 1), 10 ** digits))
        g = 2
        order = int_dlog.order_of(g, p)
        x = rng.randrange(order)
        h = pow(g, x, p)
        F = FiniteField(p, Polynomial([0, 1]))
        gF, hF = F.element([g]), F.element([h])
        check = lambda y: y is not None and y % order == x
        m = isqrt(p - 2) + 1
        tests = [
            ("int window", lambda: int_dlog.dlog_window(g, h, p), isqrt(p) + 1),
            ("field window", lambda: dlog_window(F, gF, hF), m),
            ("int p-h", lambda: int_dlog.dlog_pohlig_hellman_iterative(g, h, p),
             max(isqrt(q - 1) + 1 for q in factorize(order))),
            ("field p-h", lambda: dlog_pohlig_hellman_iterative(F, gF, hF),
             peak_entries("p-h", F, gF)),
        ]
        for label, solve, entries in tests:
            row(p, order, label, solve_timed(solve, check, limit), entries, limit)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=float, default=5.0,
                        help="seconds allowed for each solve (default 5)")
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    field_table(args.limit, random.Random(args.seed))
    subgroup_table(args.limit, random.Random(args.seed))
    integer_table(args.limit, random.Random(args.seed))


if __name__ == "__main__":
    main()
