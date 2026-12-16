"""Overnight experiments on the dlog / factoring code from class (Claude, Dec 9 2026).

Run on the board versions of the algorithms. Every result is appended
to overnight/<phase>.jsonl the moment it finishes, so a partial run is usable.
4 worker processes (the Mac's 4 performance cores), so timings stay clean.

    cd <the cryspy repo>
    caffeinate -i python3 "<this file>" A B D E     # phases, in order
    uv run --with line_profiler python3 "<this file>" C

    A  standard tables: both profilers' cases, every function, 60 s cap
    B  B sweeps: time against c in B = L^c, vs the board's c = 1/2
    C  line profiles: where the time goes, one mid-size case per algorithm
    D  variance: 10 trials of the random algorithms
    E  walls: bigger cases with a 20 min cap
"""
import importlib, io, json, math, os, random, sys, time
from multiprocessing import get_context

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, REPO)
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "overnight")
os.makedirs(OUT, exist_ok=True)

FACTOR_FNS = ["number_theory.factor", "number_theory.factor_rho",
              "number_theory.factor_diff_squares", "number_theory.factorize",
              "factoring.factor_p_minus_1", "factoring.factor_lehmer_sieve",
              "factoring.factor_dixon", "factoring.factor_dixon_near_sqrt",
              "factoring.factor_quadratic_sieve"]
DLOG_FNS = ["dlog.dlog_slow", "dlog.dlog_window", "dlog.dlog_split",
            "dlog.dlog_pohlig_hellman_recursive",
            "dlog.dlog_pohlig_hellman_iterative", "dlog.dlog_rho",
            "dlog.dlog_index_calculus"]
OLD = {"number_theory.factor", "number_theory.factor_rho",
       "number_theory.factor_diff_squares", "number_theory.factorize",
       "dlog.dlog_slow", "dlog.dlog_window", "dlog.dlog_split"}


# The labels are the names from when these runs were made. Since v0.7.0 the
# dlog module is discrete_log and trial division is factor_trial.
RENAMED = {"number_theory.factor": "number_theory.factor_trial"}


def fn(name):
    mod, attr = RENAMED.get(name, name).rsplit(".", 1)
    if mod == "dlog":
        mod = "discrete_log"
    return getattr(importlib.import_module("cryspy." + mod), attr)


def check(kind, args, x):
    if x is None:
        return "none"
    if kind == "factor":
        n = args[0]
        if isinstance(x, dict):
            prod = 1
            for q, e in x.items():
                prod *= q ** e
            return "ok" if prod == n and x != {n: 1} else "wrong"
        return "ok" if isinstance(x, int) and 1 < x < n and n % x == 0 else "wrong"
    g, h, p = args[:3]
    return "ok" if isinstance(x, int) and pow(g, x, p) == h % p else "wrong"


def task(t):
    """One timed call. t = dict(kind, fn, args, kwargs, cap, seed, ...)."""
    from cryspy.profiling import run
    random.seed(t.get("seed", 0))
    f = fn(t["fn"])
    kwargs = t.get("kwargs") or {}
    g = (lambda *a: f(*a, **kwargs)) if kwargs else f
    t0 = time.time()
    try:
        status, x, sec = run(g, tuple(t["args"]), t["cap"])
    except Exception as e:                      # noqa
        status, x, sec = "error", f"{type(e).__name__}: {e}", time.time() - t0
    if status == "ok":
        status = check(t["kind"], t["args"], x)
    elif status == "error":
        x = str(x)[:200]
    r = {k: v for k, v in t.items() if k != "args"}
    r.update(status=status, seconds=round(sec, 4),
             error=x if status == "error" else None)
    return r


def _child(f, t, conn):
    try:
        conn.send(f(t))
    except Exception as e:                      # noqa
        conn.send(e)
    conn.close()


def isolated(f, tasks, limit, workers=4):
    """Like Pool.imap_unordered(f, tasks), but each task gets its own forked
    process, killed after limit(t) seconds (the Pool deadlocked Dec 9).
    Yields (t, result), result None when the task was killed or died."""
    ctx = get_context("fork")
    todo, running = list(tasks), []
    while todo or running:
        while todo and len(running) < workers:
            t = todo.pop(0)
            a, b = ctx.Pipe(duplex=False)
            p = ctx.Process(target=_child, args=(f, t, b))
            p.start()
            b.close()
            running.append((t, p, a, time.time()))
        time.sleep(0.2)
        for item in list(running):
            t, p, a, t0 = item
            r = "pending"
            if a.poll():
                try:
                    r = a.recv()
                except EOFError:
                    r = None
            elif not p.is_alive():
                r = None
            elif time.time() - t0 > limit(t):
                p.kill()
                r = None
            if r != "pending":
                p.join(5)
                a.close()
                running.remove(item)
                yield t, (None if isinstance(r, Exception) else r)


def run_tasks(phase, tasks, workers=4):
    path = os.path.join(OUT, f"{phase}.jsonl")
    done = set()
    if os.path.exists(path):
        for line in open(path):
            done.add(json.loads(line)["key"])
    tasks = [t for t in tasks if t["key"] not in done]
    print(f"[{phase}] {len(tasks)} tasks ({len(done)} already done)", flush=True)
    with open(path, "a") as out:
        for t, r in isolated(task, tasks, lambda t: t["cap"] + 120, workers):
            if r is None:
                r = {k: v for k, v in t.items() if k != "args"}
                r.update(status="hung", seconds=None, error="killed or died")
            out.write(json.dumps(r) + "\n")
            out.flush()
            print(f"[{phase}] {r['key']}: {r['status']} {r['seconds']}s", flush=True)


# ------------------------------------------------------------------ cases

def balanced(digits, seed):
    from cryspy.number_theory import next_prime
    rng = random.Random(seed)
    h = digits // 2
    p = next_prime(rng.randrange(10 ** (h - 1), 10 ** h))
    q = next_prime(rng.randrange(10 ** (digits - h - 1), 10 ** (digits - h)))
    return p * q


def safe_prime(bits, seed):
    from cryspy.number_theory import is_prime, find_gen
    rng = random.Random(seed)
    while True:
        q = rng.getrandbits(bits - 1) | (1 << (bits - 2)) | 1
        if is_prime(q) and is_prime(2 * q + 1):
            p = 2 * q + 1
            g = find_gen(p) if bits < 20 else next(c for c in range(2, 100)
                                                    if pow(c, 2, p) != 1 and pow(c, q, p) != 1)
            return g, rng.randrange(2, p - 1), p


def profiler_cases(kind):
    if kind == "factor":
        from cryspy.factor_profile import CASES
        return [(c["id"], c["family"], c["label"], (c["n"],)) for c in CASES]
    from cryspy.dlog_profile import CASES
    return [(c["id"], c["family"], c["label"], (c["g"], c["h"], c["p"])) for c in CASES]


# ------------------------------------------------------------------ phases

def phase_A():
    """Every profiler case, every function, 60 s cap (puzzles 10 min).
    Within a family, after a function's second cap in a row it gets only a
    5 s try on the rest (like the profiler's give-up rule)."""
    for kind, fns in (("dlog", DLOG_FNS), ("factor", FACTOR_FNS)):
        cases = profiler_cases(kind)
        # one task list per (function, family) is sequential by nature (the
        # give-up rule), so run families as separate tasks of a mini-driver
        tasks = []
        for f in fns:
            for fam in dict.fromkeys(c[1] for c in cases):
                fc = [c for c in cases if c[1] == fam]
                tasks.append(dict(key=f"{kind}|{f}|{fam}", kind=kind, fn=f, family=fam,
                                  cases=[(c[0], c[2], [str(a) for a in c[3]]) for c in fc]))
        run_family_tasks("A", tasks)


def family_task(t):
    from cryspy.profiling import run
    out, streak = [], 0
    f = fn(t["fn"])
    for cid, label, args in t["cases"]:
        args = tuple(int(a) for a in args)
        cap = 600 if t["family"] == "puzzles" else (5 if streak >= 2 else 60)
        random.seed(cid)
        try:
            status, x, sec = run(f, args, cap)
        except Exception as e:                  # noqa
            status, x, sec = "error", f"{type(e).__name__}: {e}", 0.0
        if status == "ok":
            status = check(t["kind"], args, x)
            if t["kind"] == "dlog" and x is None and label == "h not a power of g":
                status = "ok"
        if status == "slow" and cap == 5:
            status = "skip"
        streak = streak + 1 if status in ("slow", "skip") else 0
        out.append(dict(id=cid, label=label, bits=max(a.bit_length() for a in args),
                        status=status, seconds=round(sec, 4), cap=cap,
                        error=str(x)[:200] if status == "error" else None))
    return dict(key=t["key"], kind=t["kind"], fn=t["fn"], family=t["family"], cells=out)


def run_family_tasks(phase, tasks, workers=4):
    path = os.path.join(OUT, f"{phase}.jsonl")
    done = set()
    if os.path.exists(path):
        done = {json.loads(l)["key"] for l in open(path)}
    tasks = [t for t in tasks if t["key"] not in done]
    print(f"[{phase}] {len(tasks)} family tasks", flush=True)
    lim = lambda t: sum(600 if t["family"] == "puzzles" else 60 for _ in t["cases"]) + 300
    with open(path, "a") as out:
        for t, r in isolated(family_task, tasks, lim, workers):
            if r is None:
                r = dict(key=t["key"], kind=t["kind"], fn=t["fn"], family=t["family"],
                         cells=[dict(id=c[0], label=c[1], status="hung", seconds=None)
                                for c in t["cases"]])
            out.write(json.dumps(r) + "\n")
            out.flush()
            ok = sum(c["status"] == "ok" for c in r["cells"])
            print(f"[{phase}] {r['key']}: {ok}/{len(r['cells'])}", flush=True)


CS = [0.3, 0.4, 0.5, 0.6, 0.7, 0.85, 1.0]


def phase_B():
    """Time against c, B = L^c. Same n (or p) for every c."""
    from cryspy.factoring import L
    plan = {"factoring.factor_dixon": [12, 15, 18, 21],
            "factoring.factor_dixon_near_sqrt": [16, 20, 24, 28],
            "factoring.factor_quadratic_sieve": [20, 25, 30, 35, 40]}
    tasks = []
    for f, sizes in plan.items():
        for d in sizes:
            n = balanced(d, seed=d)
            for c in CS:
                B = max(int(L(n) ** c), 50)
                tasks.append(dict(key=f"{f}|{d}|{c}", kind="factor", fn=f, size=d, c=c, B=B,
                                  args=[n], kwargs={"B": B}, cap=600))
    for bits in (32, 40, 48, 56):
        g, h, p = safe_prime(bits, seed=bits)
        for c in CS:
            B = max(int(L(p) ** c), 10)
            for trial in range(2):
                tasks.append(dict(key=f"ic|{bits}|{c}|{trial}", kind="dlog",
                                  fn="dlog.dlog_index_calculus", size=bits, c=c, B=B,
                                  args=[g, h, p], kwargs={"B": B}, cap=600, seed=trial))
    run_tasks("B", tasks)


def phase_C():
    """Line profiles with the profilers' own line_profile helper."""
    from cryspy import factor_profile, dlog_profile
    jobs = [("number_theory.factor_rho", (balanced(20, 1),)),
            ("factoring.factor_p_minus_1", (factor_profile.CASES[55]["n"],)),
            ("factoring.factor_lehmer_sieve", (factor_profile.CASES[44]["n"],)),
            ("factoring.factor_dixon", (balanced(16, 2),)),
            ("factoring.factor_dixon_near_sqrt", (balanced(22, 3),)),
            ("factoring.factor_quadratic_sieve", (balanced(30, 4),)),
            ("dlog.dlog_window", safe_prime(36, 5)),
            ("dlog.dlog_pohlig_hellman_recursive", (2, 1000, 1979)),
            ("dlog.dlog_pohlig_hellman_iterative", (2, 1000, 1979)),
            ("dlog.dlog_rho", safe_prime(36, 6)),
            ("dlog.dlog_index_calculus", safe_prime(48, 7))]
    path = os.path.join(OUT, "C_line_profiles.txt")
    with open(path, "w") as out:
        for name, args in jobs:
            random.seed(0)
            f = fn(name)
            buf = io.StringIO()
            if name.startswith("dlog"):
                dlog_profile.line_profile(f, *args, out=buf, time_limit=900)
            else:
                factor_profile.line_profile(f, *args, out=buf, time_limit=900)
            out.write(f"\n{'=' * 78}\n{name}{tuple(args)}\n{buf.getvalue()}")
            out.flush()
            print("[C]", name, flush=True)


def phase_D():
    """10 trials of each random algorithm, on fixed inputs."""
    tasks = []
    for d in (14, 16):
        for k in range(10):
            tasks.append(dict(key=f"rho|{d}|{k}", kind="factor", fn="number_theory.factor_rho",
                              size=d, args=[balanced(d, 100 + d)], cap=600, seed=k))
    for d in (12, 15):
        for k in range(10):
            tasks.append(dict(key=f"dixon|{d}|{k}", kind="factor", fn="factoring.factor_dixon",
                              size=d, args=[balanced(d, 100 + d)], cap=600, seed=k))
    for bits in (28, 32):
        g, h, p = safe_prime(bits, 200 + bits)
        for k in range(10):
            tasks.append(dict(key=f"dlogrho|{bits}|{k}", kind="dlog", fn="dlog.dlog_rho",
                              size=bits, args=[g, h, p], cap=600, seed=k))
    for bits in (40, 48):
        g, h, p = safe_prime(bits, 300 + bits)
        for k in range(10):
            tasks.append(dict(key=f"ic|{bits}|{k}", kind="dlog", fn="dlog.dlog_index_calculus",
                              size=bits, args=[g, h, p], cap=600, seed=k))
    run_tasks("D", tasks)


def phase_E():
    """Walls: bigger cases, 20 min cap."""
    tasks = []
    for d in (35, 40, 45, 50):
        tasks.append(dict(key=f"qs|{d}", kind="factor", fn="factoring.factor_quadratic_sieve",
                          size=d, args=[balanced(d, 400 + d)], cap=1200))
    for d in (24, 28, 32):
        tasks.append(dict(key=f"near|{d}", kind="factor", fn="factoring.factor_dixon_near_sqrt",
                          size=d, args=[balanced(d, 400 + d)], cap=1200))
    for d in (22, 24, 26):
        tasks.append(dict(key=f"rho|{d}", kind="factor", fn="number_theory.factor_rho",
                          size=d, args=[balanced(d, 400 + d)], cap=1200))
    for bits in (56, 60, 64):
        g, h, p = safe_prime(bits, 500 + bits)
        tasks.append(dict(key=f"ic|{bits}", kind="dlog", fn="dlog.dlog_index_calculus",
                          size=bits, args=[g, h, p], cap=1200))
    for bits in (40, 44, 48):
        g, h, p = safe_prime(bits, 500 + bits)
        tasks.append(dict(key=f"dlogrho|{bits}", kind="dlog", fn="dlog.dlog_rho",
                          size=bits, args=[g, h, p], cap=1200))
    run_tasks("E", tasks)


if __name__ == "__main__":
    os.chdir(REPO)
    for ph in sys.argv[1:]:
        t0 = time.time()
        globals()["phase_" + ph]()
        print(f"phase {ph} done in {time.time() - t0:.0f} s", flush=True)
