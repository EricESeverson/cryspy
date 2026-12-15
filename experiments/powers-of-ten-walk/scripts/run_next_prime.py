"""Next prime after 10^d for d = 1 .. D_MAX, then (phase 2) a factorization of each p - 1.

Claude Opus 5.5, Dec 10 2026, at Eric's direction. Phase 1 walks up from 10^d with
cryspy's is_prime (Miller-Rabin: a "composite" answer is proved by its witness,
a "prime" answer is probable) and only cheap trial division by primes below 10^4,
so the log stacks have something to show; a part still unsplit is marked
"untried". Phase 2 attacks each p - 1 (the number before p) with p - 1, rho and
the quadratic sieve, CAP seconds each target, in parallel, smallest first; a
fully factored p - 1 makes p provable. Writes
Visualizations/powers-of-ten-walk-data-nextprime.js after every step.

    PYTHONPATH=<cryspy checkout> python3 run_next_prime.py D_MAX CAP [WORKERS]
"""
import json, multiprocessing as mp, pathlib, signal, sys, time

import cryspy as cp
from cryspy.factoring import factor_p_minus_1, factor_quadratic_sieve

D_MAX, CAP = int(sys.argv[1]), float(sys.argv[2])
WORKERS = int(sys.argv[3]) if len(sys.argv) > 3 else 9
OUT = pathlib.Path(__file__).resolve().parents[2] / "Visualizations" / "powers-of-ten-walk-data-nextprime.js"
SMALL = [q for q in range(2, 10**4) if all(q % r for r in range(2, int(q ** .5) + 1))]


class OutOfTime(Exception):
    pass


def _alarm(*a):
    raise OutOfTime


TIMEOUT = object()


def with_limit(fn, s):
    if s <= 0:
        return TIMEOUT
    signal.setitimer(signal.ITIMER_REAL, s)
    try:
        return fn()
    except OutOfTime:
        return TIMEOUT
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def trial(n):
    f = {}
    for q in SMALL:
        if q * q > n:
            break
        while n % q == 0:
            f[q] = f.get(q, 0) + 1; n //= q
    if n > 1 and n < 10**8:   # what is left below 10^8 after trial division to 10^4 is prime
        f[n] = f.get(n, 0) + 1; n = 1
    return f, n


def row_for(k, n):
    f, rest = trial(n)
    r = {"k": k, "factors": [[str(p), e] for p, e in sorted(f.items())], "unresolved": [], "method": "trial division"}
    if rest > 1:
        if cp.is_prime(rest):
            r["factors"] = sorted(r["factors"] + [[str(rest), 1]], key=lambda t: int(t[0])); r["probable"] = [str(rest)]
        else:
            r["unresolved"] = [str(rest)]; r["untried"] = True
    return r


def split(job):   # phase 2: one p - 1
    signal.signal(signal.SIGALRM, _alarm)
    d, c = job
    t0 = time.time(); deadline = t0 + CAP
    primes, left, used = {}, [], []
    pieces = [int(c)]
    while pieces:
        m = pieces.pop()
        if cp.is_prime(m):
            primes[str(m)] = primes.get(str(m), 0) + 1; continue
        f = None
        for name, fn, lim in [("p - 1", lambda: factor_p_minus_1(m, 10**6), 20), ("rho", lambda: cp.factor_rho(m), 30),
                              ("quadratic sieve", lambda: factor_quadratic_sieve(m), None)]:
            lt = deadline - time.time()
            r = with_limit(fn, lt if lim is None else min(lim, lt))
            if r is not TIMEOUT and r and 1 < r < m:
                f = r; used.append(name); break
        if f is None:
            left.append(str(m))
        else:
            pieces += [f, m // f]
    return d, c, primes, left, " + ".join(dict.fromkeys(used)), round(time.time() - t0, 2)


def save(data):
    OUT.write_text("window.WALK_DATA = window.WALK_DATA || [];\nwindow.WALK_DATA.push(" + json.dumps(data) + ");\n")


if __name__ == "__main__":
    data = {"label": f"next prime to 10^{D_MAX} (Miller-Rabin walk, then p - 1)", "cryspy": "main (PR #47)", "cap": CAP,
            "h": 67, "walks": {}}
    t0 = time.time()
    for d in range(1, D_MAX + 1):   # phase 1
        rows, k = [], 0
        while True:
            n = 10**d + k
            if k > 0 and cp.is_prime(n):
                rows.append({"k": k, "prime": True}); break
            rows.append(row_for(k, n)); k += 1
        data["walks"][str(d)] = {"rows": rows, "gap": k}
        save(data)
        print(f"d={d}: next prime 10^{d} + {k} ({time.time() - t0:.0f}s)", flush=True)
    print("phase 1 done", flush=True)
    jobs = sorted(((d, w["rows"][-2]["unresolved"][0]) for d, w in ((int(a), b) for a, b in data["walks"].items())
                   if len(w["rows"]) > 1 and w["rows"][-2].get("unresolved")), key=lambda t: len(t[1]))
    print(f"phase 2: {len(jobs)} p - 1 to split", flush=True)
    with mp.Pool(WORKERS) as pool:
        for d, c, primes, left, used, secs in pool.imap_unordered(split, jobs):
            r = data["walks"][str(d)]["rows"][-2]
            fac = {p: e for p, e in r["factors"]}
            for p, e in primes.items():
                fac[p] = fac.get(p, 0) + e
            r["factors"] = sorted(([p, e] for p, e in fac.items()), key=lambda t: int(t[0]))
            r["unresolved"] = left
            r.pop("untried", None)
            r["seconds"], r["method"] = secs, used or r["method"]
            if primes and not left:
                r["cracked"] = {"method": used, "seconds": secs}
            save(data)
            print(f"p - 1 for d={d} ({len(c)} digits): {'factored' if not left else 'still open'} {used} {secs}s", flush=True)
    print("all done", flush=True)
