"""The Powers of Ten Walk bounty board, attacked with cryspy.speedups.

Claude Opus 5.5, Dec 12 2026, at Eric's direction. Every open `factor` and
`discrete log` entry of ../powers-of-ten-walk/challenges.json, cheapest first,
with factor_qs_fast and dlog_index_calculus_fast on several cores. Each one
gets a time limit; whatever runs out of time goes to the back of the queue
with twice the limit. Sieve relations are saved in relations/, so a stopped
sieve (time limit, Ctrl-C, laptop asleep) picks up where it left off.
Index calculus also saves its relation batches and completed factor-base tables.

    PYTHONPATH=<cryspy checkout> python3 run_bounty_fast.py \\
        [--cores 10] [--limit 1800] [--rounds 3] [--only factor|dlog] \\
        [--min-digits 26] [--max-digits 70] [--patch-dir <course Visualizations folder>] \\
        [--dlog-relations random|halves|sieve] [--dlog-sieve-size S] [--dlog-c 0.5]

Writes results-fast.json here after every problem (one entry per attempt:
status solved / stopped / failed, seconds, cores, B), and with --patch-dir
the same powers-of-ten-walk-patch-*.js files the website page reads.
"""
import argparse
import json
import math
import pathlib
import re
import sys
import time

import cryspy as cp
from cryspy.factoring import L
from cryspy.speedups import dlog_index_calculus_fast, factor_qs_fast

HERE = pathlib.Path(__file__).resolve().parent
CHALLENGES = HERE.parent / "powers-of-ten-walk" / "challenges.json"
RESULTS = HERE / "results-fast.json"
RELATIONS = HERE / "relations"


def cost(c):
    """Rough order: a d-digit discrete log costs about what a 2.4 d-digit sieve does."""
    return c["digits"] * (2.4 if c["kind"] == "discrete log" else 1)


def where(c):
    """(D, K) from '10^59 + 17', or (D, None) from 'next prime after 10^24'."""
    m = re.match(r"10\^(\d+) \+ (\d+)", c["from"])
    if m:
        return int(m[1]), int(m[2])
    return int(re.search(r"10\^(\d+)", c["from"])[1]), None


def save_results(results):
    RESULTS.write_text(json.dumps(results, indent=1) + "\n")


def patch(args, name, record):
    if args.patch_dir:
        (pathlib.Path(args.patch_dir) / name).write_text(
            "window.WALK_PATCHES = window.WALK_PATCHES || [];\nwindow.WALK_PATCHES.push("
            + json.dumps(record) + ");\n")


def attack_factor(c, limit, args, log):
    n = int(c["n"])
    D, K = where(c)
    name = f"powers-of-ten-walk-patch-factor-d{D}-k{K}-qs_fast.js"
    started = time.strftime("%H:%M")
    method = f"quadratic sieve (fast, {args.cores} cores)"

    def write(status, primes=None, seconds=None):
        patch(args, name, {"kind": "factor", "d": D, "k": K, "c": str(n), "method": method,
                           "status": status, "primes": primes, "seconds": seconds,
                           "started": started})

    write("running")
    t0 = time.time()
    primes, pieces = {}, [n]
    while pieces:
        m = pieces.pop()
        if cp.is_prime(m):
            primes[str(m)] = primes.get(str(m), 0) + 1
            continue
        left = limit - (time.time() - t0)
        d = factor_qs_fast(m, cores=args.cores, width=1 << 21,
                           save=str(RELATIONS / f"d{D}-k{K}-{len(str(m))}.jsonl"),
                           time_limit=max(left, 1), log=log)
        if not d:
            secs = round(time.time() - t0, 1)
            write("stopped", None, secs)
            return {"status": "stopped", "seconds": secs}
        pieces += [d, m // d]
    secs = round(time.time() - t0, 1)
    write("solved", primes, secs)
    return {"status": "solved", "primes": primes, "seconds": secs}


def attack_dlog(c, limit, args, log):
    p, g, h = int(c["p"]), c["g"], c.get("h", 67)
    D, _ = where(c)
    mode = args.dlog_relations
    suffix = "" if mode == "random" else f"-{mode}"
    name = f"powers-of-ten-walk-patch-dlog-d{D}-ic_fast{suffix}.js"
    checkpoint = RELATIONS / f"dlog-d{D}-{mode}-c{args.dlog_c}-s{args.dlog_sieve_size}.sqlite"
    started = time.strftime("%H:%M")
    fn = "dlog_index_calculus_fast"

    def write(status, x=None, seconds=None, note=""):
        patch(args, name, {"d": D, "fn": fn, "status": status, "x": None if x is None else str(x),
                           "seconds": seconds, "g": g, "started": started, "note": note})

    note = f"{mode}, {args.cores} cores"
    write("running", note=note)
    t0 = time.time()
    x = dlog_index_calculus_fast(
        g, h, p, cores=args.cores, time_limit=limit, log=log, save=checkpoint,
        relations=mode, c=args.dlog_c, sieve_size=args.dlog_sieve_size,
    )
    secs = round(time.time() - t0, 1)
    result = {"seconds": secs, "relations": mode, "checkpoint": str(checkpoint.relative_to(HERE))}
    if x is None or pow(g, x, p) != h % p:
        write("stopped", None, secs, f"{note}, limit {limit} s")
        return {**result, "status": "stopped"}
    write("solved", x, secs, note)
    return {**result, "status": "solved", "x": str(x)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cores", type=int, default=10)
    ap.add_argument("--limit", type=float, default=1800)
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--only", choices=["factor", "dlog"])
    ap.add_argument("--min-digits", type=int, default=1)
    ap.add_argument("--max-digits", type=int, default=1000)
    ap.add_argument("--patch-dir")
    ap.add_argument("--dlog-relations", choices=("random", "halves", "sieve"), default="random")
    ap.add_argument("--dlog-c", type=float, default=0.5)
    ap.add_argument("--dlog-sieve-size", type=int)
    args = ap.parse_args()
    if not 1 <= args.min_digits <= args.max_digits:
        ap.error("Choose a positive digit range")
    RELATIONS.mkdir(exist_ok=True)

    todo = [c for c in json.loads(CHALLENGES.read_text())["challenges"]
            if c["kind"] in ("factor", "discrete log") and args.min_digits <= c["digits"] <= args.max_digits
            and not (args.only == "factor" and c["kind"] != "factor")
            and not (args.only == "dlog" and c["kind"] != "discrete log")]
    todo.sort(key=cost)
    results = json.loads(RESULTS.read_text()) if RESULTS.exists() else []
    solved = {r["from"] for r in results if r["status"] == "solved"}
    todo = [c for c in todo if c["from"] not in solved]
    print(f"{len(todo)} problems, {args.cores} cores, limit {args.limit} s", flush=True)

    limit = args.limit
    for rnd in range(args.rounds):
        stopped = []
        for c in todo:
            print(f"\n[{time.strftime('%H:%M')}] {c['kind']} {c['from']} "
                  f"({c['digits']} digits), limit {limit:.0f} s", flush=True)
            log = lambda s: print("   ", s, flush=True)
            attack = attack_factor if c["kind"] == "factor" else attack_dlog
            out = attack(c, limit, args, log)
            n_or_p = c.get("n") or c.get("p")
            results.append({"kind": c["kind"], "from": c["from"], "digits": c["digits"],
                            "value": str(n_or_p), "cores": args.cores, "limit": limit,
                            "round": rnd + 1, "finished": time.strftime("%Y-%m-%d %H:%M"), **out})
            save_results(results)
            print(f"    -> {out}", flush=True)
            if out["status"] != "solved":
                stopped.append(c)
        if not stopped:
            break
        todo, limit = stopped, limit * 2


if __name__ == "__main__":
    main()
