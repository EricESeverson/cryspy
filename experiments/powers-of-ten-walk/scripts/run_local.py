"""Local Powers of Ten Walk run, for the visualizer.

Claude Opus 5.5, Dec 10 2026, at Eric's direction. Same walk as the Colab
notebooks (build_notebook.py), but keeps partial factorizations when a number
gives up, and writes Internal Materials/Visualizations/powers-of-ten-walk-data.js
after every d, so the page can be opened while this runs.

    PYTHONPATH=<cryspy checkout> python3 run_local.py SLUG LABEL CAP DLOG_CAP BUDGET_MIN [D_MAX]
writes Visualizations/powers-of-ten-walk-data-SLUG.js
"""
import json, pathlib, signal, sys, time

import cryspy as cp
from cryspy import discrete_log as dlog
try:
    from cryspy.factoring import factor_quadratic_sieve
except ImportError:
    factor_quadratic_sieve = None

SLUG, LABEL = sys.argv[1], sys.argv[2]
CAP, DLOG_CAP, BUDGET = float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]) * 60
D_MAX = int(sys.argv[6]) if len(sys.argv) > 6 else 200
H, RHO_FIRST = 67, 2
WORKERS = int(__import__("os").environ.get("WORKERS", 4))
# skip a dlog function above these sizes of p (bits): past where the overnight run (PR #47) saw it give out
LIMIT_BITS = {"dlog_slowest": 26, "dlog_slow": 30, "dlog_split": 28, "dlog_window": 50,
              "dlog_rho": 60, "dlog_index_calculus": 66}
DLOGS = [f for f in ["dlog_slowest", "dlog_slow", "dlog_window", "dlog_split",
                     "dlog_pohlig_hellman_recursive", "dlog_pohlig_hellman_iterative",
                     "dlog_rho", "dlog_index_calculus"] if hasattr(dlog, f)]
OUT = pathlib.Path(__file__).resolve().parents[2] / "Visualizations" / f"powers-of-ten-walk-data-{SLUG}.js"


class OutOfTime(Exception):
    pass


def _alarm(*args):
    raise OutOfTime


signal.signal(signal.SIGALRM, _alarm)
TIMEOUT = object()


def with_limit(fn, seconds):
    if seconds <= 0:
        return TIMEOUT
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        return fn()
    except OutOfTime:
        return TIMEOUT
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def factor_number(n, cap):
    """Returns (primes dict, unresolved composites list, method)."""
    deadline = time.time() + cap
    f, left, method = {}, [], "trial"
    for q in range(2, 1000):
        while n % q == 0:
            f[q] = f.get(q, 0) + 1
            n //= q
    pieces = [n] if n > 1 else []
    while pieces:
        m = pieces.pop()
        if cp.is_prime(m):
            f[m] = f.get(m, 0) + 1
            continue
        remaining = deadline - time.time()
        if factor_quadratic_sieve:
            d = with_limit(lambda: cp.factor_rho(m), min(RHO_FIRST, remaining))
            if d is TIMEOUT:
                d = with_limit(lambda: factor_quadratic_sieve(m), deadline - time.time())
                method = "rho, then sieve"
            elif method == "trial":
                method = "rho"
        else:
            d = with_limit(lambda: cp.factor_rho(m), remaining)
            method = "rho"
        if d is TIMEOUT:
            left.append(m)
        else:
            pieces += [d, m // d]
    return dict(sorted(f.items())), sorted(left), method


def smallest_generator(p, f):
    g = 2
    while any(pow(g, (p - 1) // q, p) == 1 for q in f):
        g += 1
    return g


data = {"label": LABEL, "cryspy": cp.__version__, "cap": CAP, "dlog_cap": DLOG_CAP, "h": H,
        "dlogs": DLOGS, "walks": {}}


def save():
    OUT.write_text("window.WALK_DATA = window.WALK_DATA || [];\n"
                   "window.WALK_DATA.push(" + json.dumps(data) + ");\n")


def one_d(d):
    rows, k, prev = [], 0, None
    while True:
        n = 10**d + k
        if k > 0 and cp.is_prime(n):
            rows.append({"k": k, "prime": True})
            break
        t = time.time()
        f, left, method = factor_number(n, CAP)
        rows.append({"k": k, "factors": [[str(p), e] for p, e in f.items()],
                     "unresolved": [str(m) for m in left],
                     "seconds": round(time.time() - t, 4), "method": method})
        prev = None if left else f
        k += 1
    w = {"rows": rows}
    p = 10**d + k
    if prev and p > H:
        g = smallest_generator(p, prev)
        w["g"], w["race"] = g, {}
        for fn in DLOGS:
            if p.bit_length() > LIMIT_BITS.get(fn, 10**9):
                w["race"][fn] = None
                continue
            t = time.time()
            x = with_limit(lambda: getattr(dlog, fn)(g, H % p, p), DLOG_CAP)
            if x is TIMEOUT:
                w["race"][fn] = "gave up"
            elif pow(g, x, p) == H % p:
                w["race"][fn] = round(time.time() - t, 4)
                w["x"] = str(x)
            else:
                w["race"][fn] = "wrong"
    return d, w


if __name__ == "__main__":
    import multiprocessing as mp
    start = time.time()
    with mp.Pool(WORKERS) as pool:
        for d, w in pool.imap_unordered(one_d, range(1, D_MAX + 1)):
            data["walks"][str(d)] = w
            data["walks"] = dict(sorted(data["walks"].items(), key=lambda t: int(t[0])))
            save()
            print(f"d={d} k={len(w['rows'])} {time.time() - start:.0f}s", flush=True)
            if time.time() - start > BUDGET:
                pool.terminate()
                break
