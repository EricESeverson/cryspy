"""Bounty pass: attack only what the earlier run left open, with newer cryspy code.

Claude Opus 5.5, Dec 10 2026, at Eric's direction. Reads the earlier run
(Visualizations/powers-of-ten-walk-data-before.js), and writes a copy with the
cracks filled in to Visualizations/powers-of-ten-walk-data-after.js after every
result, so the page fills in live. Two kinds of job, quick ones first:

  dlog   for each d whose p - 1 is factored: the newer dlog functions race on
         g^x = 67 mod p (g the smallest generator), DLOG_CAP seconds each;
  split  each open composite, smallest first: p - 1, then rho, then the
         quadratic sieve, CAP seconds in all (pieces that come back composite
         are attacked again inside the same budget).

    PYTHONPATH=<cryspy checkout> python3 run_bounty.py LABEL CAP DLOG_CAP [WORKERS]
"""
import copy, json, multiprocessing as mp, pathlib, signal, sys, time

import cryspy as cp
from cryspy import discrete_log as dlog
from cryspy.factoring import factor_p_minus_1, factor_quadratic_sieve

LABEL, CAP, DLOG_CAP = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
WORKERS = int(sys.argv[4]) if len(sys.argv) > 4 else 9
H = 67
NEW_DLOGS = [f for f in ["dlog_pohlig_hellman_recursive", "dlog_pohlig_hellman_iterative",
                         "dlog_rho", "dlog_index_calculus"] if hasattr(dlog, f)]
VIS = pathlib.Path(__file__).resolve().parents[2] / "Visualizations"
SRC, OUT = VIS / "powers-of-ten-walk-data-before.js", VIS / "powers-of-ten-walk-data-after.js"


class OutOfTime(Exception):
    pass


def _alarm(*args):
    raise OutOfTime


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


def split_job(job):
    signal.signal(signal.SIGALRM, _alarm)
    d, i, u = job
    t0 = time.time(); deadline = t0 + CAP
    primes, left, used = {}, [], []
    pieces = [int(u)]
    while pieces:
        m = pieces.pop()
        if cp.is_prime(m):
            primes[m] = primes.get(m, 0) + 1
            continue
        f = None
        for name, fn, lim in [("p - 1", lambda: factor_p_minus_1(m, 10**5), 4),
                              ("rho", lambda: cp.factor_rho(m), 6),
                              ("quadratic sieve", lambda: factor_quadratic_sieve(m), None)]:
            left_t = deadline - time.time()
            r = with_limit(fn, left_t if lim is None else min(lim, left_t))
            if r is not TIMEOUT and r and 1 < r < m:
                f = r; used.append(name); break
        if f is None:
            left.append(m)
        else:
            pieces += [f, m // f]
    return ("split", d, i, u, {str(p): e for p, e in primes.items()}, [str(m) for m in left],
            " + ".join(dict.fromkeys(used)), round(time.time() - t0, 3))


def smallest_generator(p, qs):
    g = 2
    while any(pow(g, (p - 1) // q, p) == 1 for q in qs):
        g += 1
    return g


def dlog_job(job):
    signal.signal(signal.SIGALRM, _alarm)
    d, k, qs = job
    p = 10**d + k
    g = smallest_generator(p, qs)
    race, x = {}, None
    for fn in NEW_DLOGS:
        t = time.time()
        r = with_limit(lambda: getattr(dlog, fn)(g, H % p, p), DLOG_CAP)
        if r is TIMEOUT:
            race[fn] = "gave up"
        elif isinstance(r, int) and pow(g, r, p) == H % p:
            race[fn] = round(time.time() - t, 4); x = str(r)
        else:
            race[fn] = "wrong"
    return ("dlog", d, g, x, race)


def run(job):
    return dlog_job(job[1]) if job[0] == "dlog" else split_job(job[1])


def apply_dlog(data, res):
    _, d, g, x, race = res
    w = data["walks"][str(d)]
    w["g"] = g
    if x:
        w["x"] = x
    w["race"].update(race)


def load():
    s = SRC.read_text()
    return json.loads(s[s.index("push(") + 5:s.rindex(")")])


def save(data):
    OUT.write_text("window.WALK_DATA = window.WALK_DATA || [];\nwindow.WALK_DATA.push(" + json.dumps(data) + ");\n")


def dlog_jobs(data):
    jobs = []
    for d, w in data["walks"].items():
        rows = w["rows"]
        if not rows[-1].get("prime") or len(rows) < 2 or rows[-2].get("unresolved"):
            continue
        k = rows[-1]["k"]
        if 10**int(d) + k <= H:
            continue
        jobs.append((int(d), k, [int(p) for p, _ in rows[-2]["factors"]]))
    return sorted(jobs)


if __name__ == "__main__":
    data = copy.deepcopy(load())
    data.update(label=LABEL, cryspy="main (PR #47)", cap=CAP, dlog_cap=DLOG_CAP)
    for w in data["walks"].values():
        w["race"] = {k: v for k, v in (w.get("race") or {}).items()}
    targets = sorted(((int(d), i, u) for d, w in data["walks"].items() for i, r in enumerate(w["rows"])
                      for u in (r.get("unresolved") or [])), key=lambda t: (len(t[2]), t[0], t[1]))
    jobs = [("dlog", j) for j in dlog_jobs(data)] + [("split", t) for t in targets]
    print(f"{len(jobs) - len(targets)} dlog races, {len(targets)} composites", flush=True)
    save(data)
    start, done, later = time.time(), 0, []

    with mp.Pool(WORKERS) as pool:
        for res in pool.imap_unordered(run, jobs):
            done += 1
            if res[0] == "dlog":
                apply_dlog(data, res)
                print(f"[{done}/{len(jobs)} {time.time() - start:.0f}s] dlog d={res[1]}: {res[4]}", flush=True)
            else:
                _, d, i, u, primes, left, used, secs = res
                row = data["walks"][str(d)]["rows"][i]
                fac = {p: e for p, e in row["factors"]}
                for p, e in primes.items():
                    fac[p] = fac.get(p, 0) + e
                row["factors"] = sorted(([p, e] for p, e in fac.items()), key=lambda t: int(t[0]))
                row["unresolved"] = [x for x in row["unresolved"] if x != u] + left
                if primes and not left:
                    row["cracked"] = {"method": used, "seconds": secs}
                elif primes:
                    row["cracked"] = {"method": used + " (partly)", "seconds": secs}
                print(f"[{done}/{len(jobs)} {time.time() - start:.0f}s] d={d} row {i}: {len(u)} digits -> "
                      f"{'cracked' if not left else 'still open'} {used} {secs}s", flush=True)
                # a newly factored p - 1 makes the next prime provable: queue its dlog race too
                rows = data["walks"][str(d)]["rows"]
                if not left and i == len(rows) - 2 and rows[-1].get("prime"):
                    later.append((d, rows[-1]["k"], [int(p) for p, _ in row["factors"]]))
            save(data)
        for res in pool.imap_unordered(dlog_job, later):
            apply_dlog(data, res); save(data)
            print(f"newly provable d={res[1]}: g = {res[2]}, {res[4]}", flush=True)
    print("all done", flush=True)
