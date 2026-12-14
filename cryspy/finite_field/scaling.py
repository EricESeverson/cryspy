"""How fast is finite-field arithmetic as the field gets bigger?

Run from the top of the repo:

    python -m cryspy.finite_field.scaling            # default: 2 seconds per step
    python -m cryspy.finite_field.scaling --limit 10
    python -m cryspy.finite_field.scaling --compare is_irreducible_slow is_irreducible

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
import random
import signal
import time
from itertools import product
from statistics import median

from ..number_theory import is_prime
from . import FiniteField, Polynomial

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


# ---------------------------------------------------------------------------
# Irreducibility timings over several base primes (issue #70; plotted by
# python -m cryspy.finite_field.plotting).
# ---------------------------------------------------------------------------

def first_irreducible(p, n, avoid=None):
    """The first monic irreducible degree-n polynomial over F_p, counting
    through the lower coefficients, so every run uses the same one. The
    constant term starts at 1, so degree 1 gives x + 1 rather than x.
    Polynomials equal to `avoid` are passed over; returns None if none is left."""
    for low in product(range(p), repeat=n):
        coeffs = list(reversed(low))
        if coeffs[0] == 0:
            continue
        f = Polynomial(coeffs + [1])
        if (avoid is None or f.coeffs != avoid.coeffs) and f.is_irreducible(p):
            return f


def known_irreducible(p, n):
    """A fixed irreducible degree-n polynomial over F_p: from the table above
    when p = 2, otherwise first_irreducible(p, n)."""
    if p == 2 and n in IRREDUCIBLE_OVER_F2:
        return polynomial_from_exponents(IRREDUCIBLE_OVER_F2[n])
    return first_irreducible(p, n)


def field_cases(max_size=256, primes=None):
    """Every (p, n) with p prime, n >= 2 and p^n <= max_size, smallest q first."""
    cases = []
    p = 2
    while p * p <= max_size:
        if is_prime(p) and (primes is None or p in primes):
            n = 2
            while p ** n <= max_size:
                cases.append((p, n))
                n += 1
        p += 1
    return sorted(cases, key=lambda case: case[0] ** case[1])


def degree_cases(p=2, min_degree=2, max_degree=32):
    """(p, n) for one fixed base prime p and n = min_degree, ..., max_degree."""
    return [(p, n) for n in range(min_degree, max_degree + 1)]


INPUTS = ["irreducible", "x^n", "product"]


def irreducibility_inputs(p, n):
    """The three degree-n inputs over F_p, as (label, polynomial, expected):

    irreducible  a known irreducible polynomial;
    x^n          reducible, and trial division finds the factor x at once;
    product      reducible: two different known irreducibles of degrees
                 floor(n/2) and ceil(n/2) multiplied, so trial division has to
                 search up to degree floor(n/2) before it finds a factor.
    """
    low, high = n // 2, n - n // 2
    g = known_irreducible(p, low)
    if low == high:
        # two different factors, so the product is not a square; over F_2 the
        # only degree-1 choice without the factor x is x + 1, so n = 2 gives (x + 1)^2
        h = first_irreducible(p, high, avoid=g) or g
    else:
        h = known_irreducible(p, high)
    return [
        ("irreducible", known_irreducible(p, n), True),
        ("x^n", Polynomial([0] * n + [1]), False),
        ("product", g.multiply(h, p), False),
    ]


def time_per_call(call, limit, repeats=5, target=0.005, max_batch=10_000):
    """Time call() and return (answer, seconds_per_call, batch).

    The first call is timed on its own, and its return value is the answer
    (so the caller can check it without calling again). If that single call
    runs past the limit, returns (None, None, 1): a real timeout.

    Then `repeats` samples are timed, and the median time per call is
    returned. A fast call is timed in batches: one sample is `batch` calls in
    a row, with batch chosen so that a sample takes about `target` seconds,
    and the sample time is divided by batch. If a batch runs past the limit,
    the batch is halved and that sample retried; only a batch of one call
    running past the limit counts as a timeout (seconds_per_call None).
    """
    answers = []
    first = timed(lambda: answers.append(call()), limit)
    if first is None:
        return None, None, 1
    batch = 1 if first >= target else min(max_batch, max(1, round(target / max(first, 1e-7))))

    def run_batch():
        for _ in range(batch):
            call()

    samples = []
    while len(samples) < repeats:
        seconds = timed(run_batch, limit)
        if seconds is not None:
            samples.append(seconds / batch)
        elif batch > 1:
            batch //= 2                  # a slow batch, not a slow call: retry smaller
        else:
            return answers[0], None, 1
    return answers[0], median(samples), batch


def time_irreducibility(names, cases, limit, repeats=5, skip_after_timeout=False,
                        progress=False):
    """Check and time Polynomial methods on the same inputs for each (p, n).

    Inputs come from irreducibility_inputs and are built before any timing.
    The answer of the first timed call is checked; a wrong answer raises
    ValueError naming the method, polynomial and expected result.

    Returns one dict per (method, input, p, n) with keys method, input, p, n,
    q, polynomial, batch and seconds: the median time per call, None if a
    single call went past the limit, or "skipped". With skip_after_timeout
    (used for the fixed-p mode, where cases grow), a method that timed out on
    an input is skipped for that input in every later case; the other method
    and inputs go on. With progress, prints one line per case as it finishes.
    """
    methods = {name: getattr(Polynomial, name) for name in names}
    timed_out = set()
    records = []
    for index, (p, n) in enumerate(cases, start=1):
        new_timeouts = []
        for label, f, expected in irreducibility_inputs(p, n):
            for name, method in methods.items():
                record = {"method": name, "input": label, "p": p, "n": n, "q": p ** n,
                          "polynomial": str(f), "batch": 1}
                records.append(record)
                if (name, label) in timed_out:
                    record["seconds"] = "skipped"
                    continue
                answer, seconds, batch = time_per_call(lambda: method(f, p), limit, repeats)
                if seconds is not None and answer != expected:
                    raise ValueError(
                        f"{name} returned {answer!r} for {f} over F_{p}; expected {expected}"
                    )
                record["seconds"], record["batch"] = seconds, batch
                if seconds is None:
                    new_timeouts.append(f"{name} on {label}")
                    if skip_after_timeout:
                        timed_out.add((name, label))
        if progress:
            where = f"degree {n}/{cases[-1][1]}" if skip_after_timeout else f"field {p}^{n} ({index}/{len(cases)})"
            line = f"[{where}] done"
            if new_timeouts:
                line += f"; past {limit:g} s limit: " + ", ".join(new_timeouts)
            if skip_after_timeout and timed_out:
                line += "; skipping from now on: " + ", ".join(f"{a} on {b}" for a, b in sorted(timed_out))
            print(line, flush=True)
    return records


def print_irreducibility_table(records, limit):
    """One row per (field, input), one column per method, then the ratio of
    the first method's time to the second's (above 1: the second is faster)."""
    names = list(dict.fromkeys(r["method"] for r in records))
    rows = {}
    for r in records:
        rows.setdefault((r["q"], r["p"], r["n"], r["input"]), {})[r["method"]] = r["seconds"]

    def cell(seconds):
        return "" if seconds == "skipped" else show(seconds, limit)

    header = f"{'q':>12} {'p':>3} {'n':>3}  {'input':<12} " + "  ".join(f"{name:>20}" for name in names)
    if len(names) == 2:
        header += f"  {names[0] + ' / ' + names[1]:>40}"
    print(header)
    for (q, p, n, label), times in sorted(rows.items(), key=lambda item: (item[0][0], INPUTS.index(item[0][3]))):
        line = f"{q:>12} {p:>3} {n:>3}  {label:<12} " + "  ".join(f"{cell(times[name]):>20}" for name in names)
        if len(names) == 2:
            a, b = times[names[0]], times[names[1]]
            if isinstance(a, float) and isinstance(b, float):
                ratio = f"{a / b:.2f}"
            elif a is None and isinstance(b, float):
                ratio = f"> {limit / b:.0f}"     # the first method ran past the limit
            else:
                ratio = ""
            line += f"  {ratio:>40}"
        print(line, flush=True)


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
