"""How fast is cryspy/finite_field.py as the field gets bigger?

Run from the top of the repo:

    python finite_field_scaling.py            # default: 2 seconds per step
    python finite_field_scaling.py --limit 10
    python finite_field_scaling.py --compare is_irreducible_trial is_irreducible_rabin

Comparison mode calls two Polynomial methods with the same inputs over F_2.
It reports median times for known irreducible polynomials and for x^n.

For F_(2^n) with n = 2, 3, 4, ..., 256 it times:

    construct   FiniteField(2, f)   (this includes the irreducibility check)
    add         F.add(a, b)
    multiply    F.multiply(a, b)
    power       F.power(a, e)       with e a random exponent below 2^n
    inverse     F.inverse(a)

for random elements a, b. Each step that takes longer than the limit is
stopped and shown as "> limit"; after that, the same column is skipped for
bigger n, since it will only get slower.

The irreducible polynomials f come from the table below, so the script does
not depend on searching for them. If constructing the field is too slow,
the script still times the arithmetic by building the field object without
the irreducibility check (marked "skipped check").

Timing uses signal.alarm, which works on Mac, Linux and Colab.
"""

import argparse
import os
import random
import signal
import sys
import time
from statistics import median

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cryspy.finite_field import FiniteField, Polynomial

# Irreducible polynomials over F_2, as the exponents of their nonzero terms:
# [8, 4, 3, 1, 0] means x^8 + x^4 + x^3 + x + 1.
IRREDUCIBLE_OVER_F2 = {
    2: [2, 1, 0], 3: [3, 1, 0], 4: [4, 1, 0], 5: [5, 2, 0], 6: [6, 1, 0],
    7: [7, 1, 0], 8: [8, 4, 3, 1, 0], 9: [9, 1, 0], 10: [10, 3, 0],
    11: [11, 2, 0], 12: [12, 3, 0], 13: [13, 5, 2, 1, 0], 14: [14, 5, 0],
    15: [15, 1, 0], 16: [16, 6, 2, 1, 0], 17: [17, 3, 0], 18: [18, 3, 0],
    19: [19, 5, 2, 1, 0], 20: [20, 3, 0], 21: [21, 2, 0], 22: [22, 1, 0],
    23: [23, 5, 0], 24: [24, 7, 2, 1, 0], 25: [25, 3, 0],
    26: [26, 6, 2, 1, 0], 27: [27, 5, 2, 1, 0], 28: [28, 1, 0],
    29: [29, 2, 0], 30: [30, 1, 0], 31: [31, 3, 0], 32: [32, 22, 2, 1, 0],
    40: [40, 27, 2, 1, 0], 48: [48, 17, 2, 1, 0], 56: [56, 21, 2, 1, 0],
    64: [64, 11, 2, 1, 0], 80: [80, 54, 2, 1, 0], 96: [96, 19, 2, 1, 0],
    128: [128, 7, 2, 1, 0], 160: [160, 117, 2, 1, 0], 192: [192, 7, 2, 1, 0],
    224: [224, 159, 2, 1, 0], 256: [256, 155, 2, 1, 0],
}


def polynomial_from_exponents(exponents):
    coeffs = [0] * (max(exponents) + 1)
    for e in exponents:
        coeffs[e] = 1
    return Polynomial(coeffs)


class TooSlow(Exception):
    pass


def _alarm(signum, frame):
    raise TooSlow


def timed(function, limit):
    """Seconds taken by function(), or None if it ran past the limit."""
    signal.signal(signal.SIGALRM, _alarm)
    signal.setitimer(signal.ITIMER_REAL, limit)
    start = time.perf_counter()
    try:
        function()
        return time.perf_counter() - start
    except TooSlow:
        return None
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def field_without_check(p, f):
    """A FiniteField object built without running the irreducibility check.

    Only used when the real constructor is too slow. It copies what
    FiniteField.__init__ stores, so if those attribute names change, change
    them here too.
    """
    F = object.__new__(FiniteField)
    F.p = p
    F.n = f.deg()
    F.f = f
    F.size = p ** F.n
    return F


def show(seconds, limit):
    if seconds is None:
        return f"> {limit:g} s"
    if seconds < 1e-3:
        return f"{seconds * 1e6:.0f} us"
    if seconds < 1:
        return f"{seconds * 1e3:.1f} ms"
    return f"{seconds:.2f} s"


def compare_irreducibility(names, limit):
    """Check and time two Polynomial methods with signature (self, p)."""
    methods = [getattr(Polynomial, name) for name in names]
    timed_out = set()
    print("   n  input         " + "  ".join(f"{name:>12}" for name in names))
    for n, exponents in IRREDUCIBLE_OVER_F2.items():
        for label, powers, expected in (
            ("irreducible", exponents, True),
            ("reducible", [n], False),
        ):
            row = []
            for index, (name, method) in enumerate(zip(names, methods)):
                key = (index, label)
                if key in timed_out:
                    row.append("skipped")
                    continue

                samples = []
                for _ in range(3):
                    f = polynomial_from_exponents(powers)
                    answers = []
                    seconds = timed(lambda: answers.append(method(f, 2)), limit)
                    if seconds is None:
                        timed_out.add(key)
                        break
                    if answers[0] != expected:
                        raise ValueError(
                            f"{name} returned {answers[0]!r} for {label} "
                            f"degree-{n} polynomial {f}; expected {expected}"
                        )
                    samples.append(seconds)
                row.append(show(None if key in timed_out else median(samples), limit))

            cells = "  ".join(
                f"{value:>{max(12, len(name))}}" for value, name in zip(row, names)
            )
            print(f"{n:4}  {label:12}  {cells}", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=float, default=2.0,
                        help="seconds allowed for each step (default 2)")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--compare", nargs=2, metavar=("METHOD_A", "METHOD_B"),
                        help="compare two Polynomial irreducibility methods")
    args = parser.parse_args()
    if args.limit <= 0:
        parser.error("--limit must be positive")
    if args.compare:
        for name in args.compare:
            if not callable(getattr(Polynomial, name, None)):
                parser.error(f"unknown Polynomial method: {name}")
        compare_irreducibility(args.compare, args.limit)
        return
    random.seed(args.seed)
    limit = args.limit

    columns = ["construct", "add", "multiply", "power", "inverse"]
    gave_up = set()
    print(f"{'n':>4} " + " ".join(f"{c:>12}" for c in columns))
    for n, exponents in IRREDUCIBLE_OVER_F2.items():
        f = polynomial_from_exponents(exponents)
        row = {}

        F = None
        if "construct" in gave_up:
            row["construct"] = "skipped"
        else:
            box = []
            seconds = timed(lambda: box.append(FiniteField(2, f)), limit)
            row["construct"] = show(seconds, limit)
            if seconds is None:
                gave_up.add("construct")
            else:
                F = box[0]
        note = ""
        if F is None:
            F = field_without_check(2, f)
            note = "  (skipped check)"

        a = F.element([random.randrange(2) for _ in range(n)])
        b = F.element([random.randrange(2) for _ in range(n)])
        e = random.randrange(2 ** n)
        steps = {
            "add": lambda: F.add(a, b),
            "multiply": lambda: F.multiply(a, b),
            "power": lambda: F.power(a, e),
            "inverse": lambda: F.inverse(a),
        }
        for name, step in steps.items():
            if name in gave_up:
                row[name] = "skipped"
                continue
            seconds = timed(step, limit)
            row[name] = show(seconds, limit)
            if seconds is None:
                gave_up.add(name)

        print(f"{n:>4} " + " ".join(f"{row[c]:>12}" for c in columns) + note,
              flush=True)
        if len(gave_up) == len(columns):
            print("Every step is past the limit; stopping.")
            break


if __name__ == "__main__":
    main()
