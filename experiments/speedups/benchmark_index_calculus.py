"""Compare the three index-calculus collectors on the same prime fields."""

import argparse
import contextlib
import itertools
import json
import os
from pathlib import Path
import platform
import random
import signal
import statistics
import subprocess
import sys
import time


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
MODES = ("random", "halves", "sieve")


def write_json(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n")
    temporary.replace(path)


def worker(spec, target):
    from cryspy.speedups import dlog_from_table, index_calculus_table_fast

    random.seed(spec["seed"])
    p, g, h = spec["p"], spec["g"], 67
    started = time.monotonic()
    table_path = target.parent.parent / "tables" / f"{target.stem}.json"
    metrics = {}
    table = index_calculus_table_fast(
        g, p, c=spec["c"], cores=spec["cores"], relations=spec["mode"],
        sieve_size=spec["sieve_size"], time_limit=spec["cap_seconds"], metrics=metrics,
        table_path=table_path, log=lambda message: print(message, flush=True),
    )
    elapsed = time.monotonic() - started
    tick = time.monotonic()
    x = None if table is None else dlog_from_table(g, h, p, table, time_limit=5)
    descent = time.monotonic() - tick
    verified = x is not None and pow(g, x, p) == h % p
    if table is not None and not verified:
        raise ArithmeticError("A solved table did not verify the benchmark logarithm")
    write_json(target, {
        **spec, **metrics, "status": "solved" if verified else "stopped",
        "table_seconds": elapsed, "descent_seconds": descent if table is not None else None,
        "wall_seconds": elapsed + descent,
        "relations_per_second": metrics.get("relations", 0) / elapsed if elapsed else None,
        "table_size": len(table) if table is not None else None,
        "table_path": str(table_path.relative_to(target.parent.parent)) if table is not None else None,
        "verified": verified, "x": x,
    })


def run_trial(spec, directory):
    name = (f"{spec['stage']}-d{spec['d']}-{spec['mode']}-c{spec['c']}"
            f"-S{spec['sieve_size']}-cores{spec['cores']}-seed{spec['seed']}"
            f"-cap{spec['cap_seconds']}")
    result_file = directory / f"{name}.json"
    if result_file.exists():
        row = json.loads(result_file.read_text())
        if row["status"] != "error":
            return row

    print(name, flush=True)
    command = [sys.executable, "-B", str(Path(__file__).resolve()),
               "--worker", json.dumps(spec), str(result_file)]
    env = {**os.environ, "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1",
           "VECLIB_MAXIMUM_THREADS": "1"}
    started = time.monotonic()
    with (directory / "logs" / f"{name}.log").open("w") as log:
        process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,
                                   env=env, start_new_session=True)
        try:
            code = process.wait(timeout=spec["cap_seconds"] + 10)
            status = "error" if code else None
        except (subprocess.TimeoutExpired, KeyboardInterrupt) as error:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGKILL)
            process.wait()
            if isinstance(error, KeyboardInterrupt):
                raise
            status = "timeout"
    if status is not None:
        write_json(result_file, {**spec, "status": status, "verified": False,
                                 "wall_seconds": time.monotonic() - started})
    row = json.loads(result_file.read_text())
    print(f"  {row['status']} in {row['wall_seconds']:.2f}s", flush=True)
    return row


def summary(rows):
    groups = {}
    for row in rows:
        if row["stage"] != "comparison":
            continue
        key = (row["d"], row["mode"], row["cores"], row["c"], row["sieve_size"])
        groups.setdefault(key, []).append(row)
    result = []
    for (d, mode, cores, c, sieve_size), trials in sorted(groups.items()):
        solved = [row for row in trials if row["verified"]]
        seconds = [row["wall_seconds"] for row in solved]
        result.append({
            "d": d, "mode": mode, "cores": cores, "c": c, "sieve_size": sieve_size,
            "solved": len(solved), "trials": len(trials),
            "median_seconds": statistics.median(seconds) if seconds else None,
            "range_seconds": [min(seconds), max(seconds)] if seconds else None,
            "median_relations": statistics.median(row["relations"] for row in solved) if solved else None,
            "median_relations_per_second": statistics.median(row["relations_per_second"] for row in solved) if solved else None,
            "median_pivots": statistics.median(row["pivots"] for row in solved) if solved else None,
            "table_size": solved[0]["table_size"] if solved else None,
            "median_descent_seconds": statistics.median(row["descent_seconds"] for row in solved) if solved else None,
            "median_elimination_seconds": statistics.median(row["elimination_seconds"] for row in solved) if solved else None,
        })
    return result


def notebook_source(overview, machine):
    lines = [
        "# Index calculus benchmarks\n", "\n",
        f"{machine['system']} {machine['architecture']}, {machine['logical_cores']} logical cores. "
        f"Jobs ran sequentially. {machine['idle_note']}\n\n",
        "| Exponent | Method | Cores | Solved | Median s | Range s | Relations/s | Linear algebra s |\n",
        "|---:|---|---:|---:|---:|---:|---:|---:|\n",
    ]
    for row in overview:
        median = row["median_seconds"]
        span = row["range_seconds"]
        timing = f"{median:.3f} | {span[0]:.3f} to {span[1]:.3f}" if median is not None else "n/a | n/a"
        rate = row["median_relations_per_second"]
        elimination = row["median_elimination_seconds"]
        rates = f"{rate:,.0f} | {elimination:.3f}" if rate is not None else "n/a | n/a"
        lines.append(f"| {row['d']} | {row['mode']} | {row['cores']} | "
                     f"{row['solved']}/{row['trials']} | {timing} | {rates} |\n")
    notes = [
        "- **Random** collects relations by testing full-size powers of the generator.\n",
        "- **Halves** tests the numerator and denominator of a short Euclidean fraction.\n",
        "- **Sieve** collects smooth linear values and eliminates the auxiliary logs before solving.\n",
    ]
    return [
        {"cell_type": "markdown", "metadata": {}, "id": "measurements", "source": lines},
        {"cell_type": "markdown", "metadata": {}, "id": "methods", "source": notes},
    ]


def publish(directory, rows, machine):
    overview = summary(rows)
    write_json(directory / "results-index-calculus.json", {
        "machine": machine, "runs": rows, "summary": overview,
    })
    write_json(directory / "index-calculus-results.ipynb", {
        "cells": notebook_source(overview, machine), "metadata": {}, "nbformat": 4,
        "nbformat_minor": 5,
    })


def problem(d):
    from cryspy.number_theory import find_gen, next_prime

    p = next_prime(10 ** d)
    return {"d": d, "p": p, "g": find_gen(p)}


def sweep(problem_spec, cap_seconds, run):
    chosen = {}
    for mode in ("halves", "sieve"):
        sizes = (None,) if mode == "halves" else (2048, 4096, 8192)
        exponents = ((0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7)
                     if mode == "halves" else (0.45, 0.5, 0.55, 0.6))
        rows = [run({**problem_spec, "stage": "sweep", "mode": mode, "c": c,
                     "sieve_size": width, "seed": 0, "cores": 1, "cap_seconds": cap_seconds})
                for c, width in itertools.product(exponents, sizes)]
        solved = [row for row in rows if row["verified"]]
        if solved:
            best = min(solved, key=lambda row: row["wall_seconds"])
            chosen[mode] = (best["c"], best["sieve_size"])
    return chosen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--digits", type=int, nargs="+", default=[16, 18, 20],
                        help="exponents for the next-prime problems")
    parser.add_argument("--cores", type=int, nargs="+", default=[1, 10])
    parser.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    parser.add_argument("--modes", choices=MODES, nargs="+", default=list(MODES))
    parser.add_argument("--cap", type=float, default=900)
    parser.add_argument("--sweep", action="store_true")
    parser.add_argument("--sweep-cap", type=float, default=30)
    parser.add_argument("--idle-note", default="Background CPU activity was not independently verified.")
    parser.add_argument("--output", type=Path, default=HERE)
    parser.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        spec, target = args.worker
        worker(json.loads(spec), Path(target))
        return
    if (any(d < 2 for d in args.digits) or any(cores < 1 for cores in args.cores)
            or not 0 < args.cap <= 1800 or not 0 < args.sweep_cap <= 1800):
        parser.error("Use exponents >= 2, positive cores, and a cap of at most 1800 seconds")
    directory = args.output.resolve()
    raw = directory / "trials"
    for folder in (directory / "tables", raw / "logs"):
        folder.mkdir(parents=True, exist_ok=True)
    machine = {"system": platform.system(), "architecture": platform.machine(),
               "logical_cores": os.cpu_count(), "python": platform.python_version(),
               "idle_note": args.idle_note}
    if hasattr(os, "getloadavg"):
        machine["starting_load_average"] = os.getloadavg()
    rows = []

    def run(spec):
        result = run_trial(spec, raw)
        rows.append(result)
        publish(directory, rows, machine)
        return result

    settings = {}
    for d in sorted(set(args.digits)):
        field = problem(d)
        if args.sweep and d in (16, 18):
            settings.update(sweep(field, args.sweep_cap, run))
        for mode, cores, seed in itertools.product(args.modes, args.cores, args.seeds):
            c, width = settings.get(mode, (0.5, None))
            run({**field, "stage": "comparison", "mode": mode, "cores": cores,
                 "seed": seed, "c": c, "sieve_size": width, "cap_seconds": args.cap})

    publish(directory, rows, machine)


if __name__ == "__main__":
    main()
