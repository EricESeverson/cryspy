"""Run a known-answer discrete log ladder with one student branch per process."""
import argparse
from contextlib import contextmanager
from datetime import datetime
import json
from math import isqrt
from pathlib import Path
from random import Random
import signal
import sys
from time import monotonic

FIELD_DEGREES = (8, 12, 16, 17, 19, 20, 24, 28, 31, 32, 40, 48, 56, 64, 80, 96)
ROUNDS = (5, 60, 600, 2400)
GRIND_FIELD_DEGREES = (64, 96, 128, 160, 192, 224, 256)


class TimeLimit(Exception):
    pass


def alarm_handler(_signum, _frame):
    raise TimeLimit


@contextmanager
def time_limit(seconds):
    signal.setitimer(signal.ITIMER_REAL, max(0.001, seconds))
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def search(base, target, identity, combine, scale, key, bound, memory_limit):
    width = min(memory_limit, isqrt(bound - 1) + 1)
    table = {}
    value = identity
    for j in range(width):
        table.setdefault(key(value), j)
        value = combine(value, base)
    shift = scale(base, -width)
    value = target
    for i in range((bound + width - 1) // width):
        j = table.get(key(value))
        if j is not None and i * width + j < bound:
            return i * width + j, len(table), i + 1
        value = combine(value, shift)
    raise ValueError("Known target was missing from the search interval")


def curve_case(d):
    from cryspy import EllipticPoint
    from cryspy.number_theory import is_prime

    p = 10**d + 3
    while not is_prime(p):
        p += 4
    a, b = 324, 1287
    if (4 * a**3 + 27 * b**2) % p == 0:
        raise ValueError(f"Singular curve at {p}")
    for x in range(p):
        y_squared = (x**3 + a*x + b) % p
        y = pow(y_squared, (p + 1) // 4, p)
        if y and y*y % p == y_squared:
            y = min(y, p - y)
            break
    base = EllipticPoint(x, y, a, b, p)
    info = {"parameter": d, "p": str(p), "base": [str(x), str(y)]}
    return (info, base, 0*base, lambda a, b: a + b, lambda a, n: n*a,
            lambda a: (a.X, a.Y), p + 1 + isqrt(4*p), None)


def field_case(degree):
    from cryspy.finite_field import FiniteField
    from cryspy.finite_field.dlog import dlog_pohlig_hellman_iterative
    from cryspy.finite_field.dlog_profile import first_irreducible
    from cryspy.number_theory import factorize

    field = FiniteField(2, first_irreducible(2, degree))
    order = field.size - 1
    factors = factorize(order)
    identity = field.element([1])

    rng = Random(20261214 + degree)
    # Use x if it generates the field's multiplicative group.
    value = 2
    while True:
        base = field.element([(value >> i) & 1 for i in range(degree)])
        if all(field.power(base, order // q).coeffs != [1] for q in factors):
            break
        value = rng.randrange(2, field.size)

    info = {"parameter": degree, "order": str(order), "base": value,
            "modulus_terms": [i for i, coefficient in enumerate(field.f.coeffs) if coefficient],
            "order_factors": factors}
    ph = None
    # Riley's solver uses square-root storage for each prime-order step.
    if max(factors) <= 2**34:
        ph = lambda target: dlog_pohlig_hellman_iterative(field, base, target)
    return (info, base, identity, field.multiply, field.power, lambda a: tuple(a.coeffs), order, ph)


def write_result(log, result):
    log.write(json.dumps(result) + "\n")
    print(" ".join(f"{key}={result[key]}" for key in
                   ("parameter", "method", "status", "seconds") if key in result), flush=True)


def prior_verified(paths):
    verified = set()
    for path in paths:
        with path.open() as log:
            for line in log:
                try:
                    result = json.loads(line)
                except json.JSONDecodeError:
                    if line.endswith("\n"):
                        raise
                    break
                if result.get("status") == "verified":
                    verified.add((result["parameter"], result["method"]))
    return verified


def run(args):
    sys.path.insert(0, str(args.source.resolve()))
    make_case = curve_case if args.family == "curve" else field_case
    if args.parameters:
        parameters = args.parameters
    elif args.family == "curve":
        parameters = range(3, 27 if args.grind else 19)
    else:
        parameters = sorted(set(FIELD_DEGREES + GRIND_FIELD_DEGREES)) if args.grind else FIELD_DEGREES
    verified = prior_verified(args.resume_from)
    deadline = monotonic() + (args.stop_at - datetime.now()).total_seconds()
    signal.signal(signal.SIGALRM, alarm_handler)
    examples = {}
    pending = []
    with args.output.open("x", buffering=1) as log:
        for param in parameters:
            if monotonic() >= deadline:
                break
            t0 = monotonic()
            try:
                with time_limit(min(30, deadline - t0)):
                    info, base, identity, combine, scale, key, bound, ph = make_case(param)
                    secret = Random(31077 + param).randrange(1, bound)
                    target = scale(base, secret)
            except TimeLimit:
                write_result(log, {"parameter": param, "method": "setup",
                                   "status": "timeout", "seconds": round(monotonic() - t0, 3)})
                continue
            examples[param] = base, identity, combine, scale, key, bound, ph, target, secret
            info["target"] = key(target)
            info["bound"] = str(bound)
            write_result(log, dict(info, method="setup", status="ready",
                                   seconds=round(monotonic() - t0, 3)))
            pending.extend((param, method) for method in
                           ("baby-step giant-step", "Pohlig-Hellman" if ph is not None else None)
                           if method and (param, method) not in verified)

        rounds = (*ROUNDS[:-1], None) if args.grind else ROUNDS
        for limit in rounds:
            if not pending or monotonic() >= deadline:
                break
            if limit is None:
                pending.sort(key=lambda case: (-case[0], case[1] != "baby-step giant-step"))
            retry = []
            for param, method in pending:
                base, identity, combine, scale, key, bound, ph, target, secret = examples[param]
                t0 = monotonic()
                remaining = deadline - t0
                budget = remaining if limit is None else min(limit, remaining)
                if budget <= 0:
                    retry.append((param, method))
                    continue
                result = {"parameter": param, "method": method, "budget_seconds": round(budget, 2),
                          "grind": limit is None}
                if limit is None:
                    write_result(log, dict(result, status="running"))
                try:
                    with time_limit(budget):
                        if method == "Pohlig-Hellman":
                            found = ph(target)
                        else:
                            found, babies, giants = search(base, target, identity, combine, scale,
                                                            key, bound, args.memory_limit)
                            result.update(babies=babies, giants=giants)
                    if found is None or key(scale(base, found)) != key(target):
                        raise ValueError("Wrong logarithm for the generated target")
                    result.update(status="verified", exponent_matches=(found == secret))
                except TimeLimit:
                    result["status"] = "timeout"
                    retry.append((param, method))
                result["seconds"] = round(monotonic() - t0, 4)
                write_result(log, result)
            pending = retry
        write_result(log, {"method": "run", "status": "finished",
                           "pending": pending, "finished_at": datetime.now().isoformat(timespec="seconds")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("family", choices=("curve", "field"))
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("stop_at", type=datetime.fromisoformat)
    parser.add_argument("--parameters", nargs="+", type=int)
    parser.add_argument("--memory-limit", type=int, default=131_072)
    parser.add_argument("--grind", action="store_true", help="give the hardest unfinished case the final time budget")
    parser.add_argument("--resume-from", type=Path, action="append", default=[],
                        help="skip verified cases from an earlier JSONL; use a fresh output file")
    run(parser.parse_args())
