"""How much does each change in cryspy.speedups buy? (issues #44, #45, #46)

Claude Opus 5.5, Dec 12 2026, at Eric's direction. Fixed random semiprimes
(two primes of half the digits, seed per size). For each size: the board
factor_quadratic_sieve (up to 40 digits), factor_qs_fast with everything on,
then with one change switched back off at a time, a sweep of c in B = L(n)^c,
and the same on several cores. One core unless the row says otherwise.
Index calculus: the board version against the fast one, step by step.

    PYTHONPATH=<cryspy checkout> python3 toggles.py [--sizes 40 45 50] [--cores 10]

Writes results-toggles.json here and prints a table as it goes.
"""
import argparse
import json
import pathlib
import random
import time

from cryspy.discrete_log import dlog_index_calculus
from cryspy.factoring import factor_quadratic_sieve
from cryspy.number_theory import find_gen, next_prime
from cryspy.speedups import dlog_index_calculus_fast, factor_qs_fast

HERE = pathlib.Path(__file__).resolve().parent


def semiprime(d, seed):
    rng = random.Random(seed)
    p = next_prime(rng.randrange(10 ** (d // 2 - 1), 10 ** (d // 2)))
    q = next_prime(rng.randrange(10 ** (d - d // 2 - 1), 10 ** (d - d // 2)))
    return p * q


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sizes", type=int, nargs="+", default=[40, 45, 50])
    ap.add_argument("--cores", type=int, default=10)
    ap.add_argument("--dlog-sizes", type=int, nargs="+", default=[14, 16, 18])
    args = ap.parse_args()
    rows = []

    def run(label, f, *a, check, **kw):
        t = time.time()
        out = f(*a, **kw)
        secs = round(time.time() - t, 2)
        assert check(out), (label, out)
        rows.append({**label, "seconds": secs})
        print(f"{label}  {secs:8.2f} s", flush=True)
        (HERE / "results-toggles.json").write_text(json.dumps(rows, indent=1) + "\n")

    for d in args.sizes:
        n = semiprime(d, d)
        ok = lambda f: bool(f) and 1 < f < n and n % f == 0
        if d <= 40:
            run({"digits": d, "version": "board"}, factor_quadratic_sieve, n, check=ok)
        configs = [("all on", {}),
                   ("roots by trying every r", {"roots": "wheel"}),
                   ("no prime powers", {"powers": False}),
                   ("sieve small primes too", {"small": 0}),
                   ("blocks of 2^18", {"width": 1 << 18})]
        if d <= 40:
            configs.append(("Python loop, no numpy", {"numpy": False, "width": 1 << 16}))
        configs += [(f"slack {t}", {"slack": t}) for t in (1.0, 1.5, 2.5, 3.0)]
        configs += [(f"c = {c}", {"c": c}) for c in (0.4, 0.45, 0.55, 0.6, 0.7)]
        configs += [(f"{args.cores} cores", {"cores": args.cores, "width": 1 << 21})]
        for name, kw in configs:
            run({"digits": d, "version": "fast", "change": name}, factor_qs_fast, n, check=ok, **kw)

    for d in args.dlog_sizes:
        p = next_prime(10 ** d)
        g = find_gen(p)
        ok = lambda x: x is not None and pow(g, x, p) == 67
        if d <= 16:
            run({"digits": d, "dlog": "board"}, dlog_index_calculus, g, 67, p, check=ok)
        run({"digits": d, "dlog": "fast, random y"}, dlog_index_calculus_fast, g, 67, p, step="random", check=ok)
        run({"digits": d, "dlog": "fast, y + 1"}, dlog_index_calculus_fast, g, 67, p, check=ok)
        run({"digits": d, "dlog": f"fast, y + 1, {args.cores} cores"}, dlog_index_calculus_fast, g, 67, p,
            cores=args.cores, check=ok)


if __name__ == "__main__":
    main()
