"""Time-boxed ECM passes on the open composites in the local Walk snapshot.

Uses local stage-one ECM and cryspy primality checks. macOS JavaScriptCore is
used to load the Walk snapshot on fresh runs.
"""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from datetime import datetime
import json
from pathlib import Path
import random
import re
import signal
import subprocess
import tempfile
import time

from cryspy.number_theory import is_prime

from ecm_stage_one import find_factor
from ecm_montgomery import find_factor as montgomery_factor

HERE = Path(__file__).resolve().parent
VIS = HERE.parents[1] / "Visualizations"
JSC = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
PASSES = [(1_000, 1_000, 4), (10_000, 10_000, 6), (40_000, 40_000, 8)]
CONTINUATION_PASSES = [(40_000, 40_000, 8), (100_000, 100_000, 8)]


def load_targets():
    # Reuse the widget's actual patch order and merge logic without starting its UI.
    html = (VIS / "powers-of-ten-walk.html").read_text()
    start = html.index("const RAW =")
    end = html.index("const FONT =", start)
    sources = re.findall(r'<script src="(powers-of-ten-walk-[^"]+\.js)"></script>', html[:start])
    code = "var window = {};\n"
    code += "\n".join("load(" + json.dumps(src) + ");" for src in sources)
    code += "\n" + html[start:end]
    code += "\nprint(JSON.stringify(SETS.at(-1).walks));\n"
    with tempfile.NamedTemporaryFile(mode="w", suffix=".js") as script:
        script.write(code)
        script.flush()
        result = subprocess.run([JSC, script.name], cwd=VIS, capture_output=True, text=True, check=True)
    targets = defaultdict(list)
    for d, walk in json.loads(result.stdout).items():
        for row in walk["rows"]:
            for n in set(map(int, row.get("unresolved", []))):
                k = row["k"]
                if n <= 1 or (10 ** int(d) + k) % n:
                    raise ValueError(f"Invalid cofactor at d={d}, k={k}: {n}")
                if not is_prime(n):
                    targets[n].append([int(d), k])
    return targets


class SlotExpired(Exception):
    pass


def slot_expired(_signal, _frame):
    raise SlotExpired


def try_ecm(n, B1, B2, curves, seed, deadline=None, montgomery=False):
    started = time.monotonic()
    result = {"n": str(n), "B1": B1, "B2": B2, "curve_cap": curves,
              "seed": seed, "backend": "montgomery-stage-one" if montgomery else "affine-stage-one", "status": "finished"}
    try:
        if deadline is not None:
            remaining = deadline - started
            if remaining <= 0:
                raise SlotExpired
            signal.signal(signal.SIGALRM, slot_expired)
            signal.setitimer(signal.ITIMER_REAL, remaining)
        factor = montgomery_factor if montgomery else find_factor
        divisor = factor(n, B1, curves, seed)
    except SlotExpired:
        result["status"] = "deadline"
        divisor = None
    finally:
        if deadline is not None:
            signal.setitimer(signal.ITIMER_REAL, 0)
    result["seconds"] = round(time.monotonic() - started, 4)
    if divisor is not None:
        divisor = int(divisor)
        if not 1 < divisor < n or n % divisor:
            raise ValueError(f"Invalid divisor {divisor} of {n}")
        quotient = n // divisor
        result["parts"] = [{"n": str(x), "test": "prime/probable prime" if is_prime(x) else "composite"}
                           for x in (divisor, quotient)]
    return result


def write_summary(folder, started, targets, attempts, hits, attempted, state):
    info = {"state": state, "updated": datetime.now().isoformat(timespec="seconds"),
            "elapsed_seconds": round(time.monotonic() - started), "original_cofactors": len(targets),
            "original_cofactors_attempted": len(attempted), "attempts_by_B1": dict(attempts),
            "verified_splits_by_B1": dict(hits)}
    tmp = folder / "summary.tmp"
    tmp.write_text(json.dumps(info, indent=2) + "\n")
    tmp.replace(folder / "summary.json")


def read_attempts(path):
    if not path.exists():
        return
    with path.open() as log:
        for line in log:
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                if line.endswith("\n"):
                    raise
                # A forced stop can interrupt the final write.
                break


def read_targets(folder):
    return {int(n): rows for n, rows in json.loads((folder / "targets.json").read_text()).items()}


def remaining_after(prior):
    targets = read_targets(prior)
    splits = {}
    completed = defaultdict(set)
    history = prior / "pass_history.json"
    if history.exists():
        for key, subjects in json.loads(history.read_text()).items():
            completed[tuple(map(int, key.split(":")))].update(map(int, subjects))
    for attempt in read_attempts(prior / "attempts.jsonl"):
        n = int(attempt["n"])
        key = attempt["B1"], attempt["B2"], attempt["curve_cap"]
        if attempt.get("status") != "deadline":
            completed[key].add(n)
        if "parts" in attempt:
            splits[n] = [int(part["n"]) for part in attempt["parts"]
                         if part["test"] == "composite"]
    remaining = defaultdict(set)
    for n, rows in targets.items():
        pieces = [n]
        while pieces:
            piece = pieces.pop()
            if piece in splits:
                pieces.extend(splits[piece])
            else:
                remaining[piece].update(map(tuple, rows))
    return {n: sorted(rows) for n, rows in remaining.items()}, completed


def scheduled_passes(passes, escalate, max_bound):
    yield from passes
    if not escalate:
        return
    bound, _, curves = passes[-1]
    while True:
        if bound < max_bound:
            bound = min(2*bound, max_bound)
        else:
            # Keep the sieve bounded and try fresh sets of curves.
            curves += passes[-1][2]
        yield bound, bound, curves


def run(folder, workers, minutes, prior=None, passes=None, manifest=None, escalate=False,
        max_bound=2_000_000, montgomery=False):
    if prior:
        targets, completed = remaining_after(prior)
    else:
        targets = read_targets(manifest) if manifest else load_targets()
        completed = defaultdict(set)
    passes = passes or (CONTINUATION_PASSES if prior else PASSES)
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "targets.json").write_text(json.dumps({str(n): rows for n, rows in targets.items()}) + "\n")
    history = {":".join(map(str, key)): sorted(map(str, subjects)) for key, subjects in completed.items()}
    (folder / "pass_history.json").write_text(json.dumps(history) + "\n")
    started = time.monotonic()
    deadline = started + 60 * minutes
    attempts, hits = Counter(), Counter()
    attempted = set()
    active = dict(targets)
    exponents = [d for rows in targets.values() for d, _ in rows]
    if not exponents:
        write_summary(folder, started, targets, attempts, hits, attempted, "finished")
        return
    print(f"{len(targets)} distinct composite cofactors, d={min(d for rows in targets.values() for d, _ in rows)}"
          f" to {max(d for rows in targets.values() for d, _ in rows)}, {workers} workers, {minutes:g} minutes",
          flush=True)
    write_summary(folder, started, targets, attempts, hits, attempted, "running")
    with (folder / "attempts.jsonl").open("a", buffering=1) as log, ProcessPoolExecutor(workers) as pool:
        for B1, B2, curves in scheduled_passes(passes, escalate, max_bound):
            if time.monotonic() >= deadline or not active:
                break
            key = B1, B2, curves
            order = sorted(active.keys() - completed[key])
            rng = random.Random(f"2026-12-14-order-{B1}-{B2}-{curves}")
            rng.shuffle(order)
            if order:
                print(f"Pass B1={B1}, curve cap={curves}, {len(order)} pending cofactors", flush=True)
            pending = {}
            for n in [*order, *([None] * workers)]:
                while pending and (len(pending) >= workers or n is None):
                    done, _ = wait(pending, return_when=FIRST_COMPLETED)
                    for job in done:
                        subject = pending.pop(job)
                        result = job.result()
                        result["rows"] = active[subject]
                        log.write(json.dumps(result) + "\n")
                        if result["status"] == "finished":
                            completed[key].add(subject)
                            attempts[B1] += 1
                        if subject in targets:
                            attempted.add(subject)
                        if "parts" in result:
                            hits[B1] += 1
                            rows = active.pop(subject)
                            for part in result["parts"]:
                                if part["test"] == "composite":
                                    part_n = int(part["n"])
                                    active[part_n] = sorted({tuple(row) for row in active.get(part_n, []) + rows})
                            print(f"Verified split at {rows[0]} (B1={B1}): {subject} = "
                                  + " * ".join(p["n"] for p in result["parts"]), flush=True)
                        if "parts" in result or sum(attempts.values()) % 25 == 0:
                            write_summary(folder, started, targets, attempts, hits, attempted, "running")
                if n is not None and time.monotonic() < deadline:
                    seed = random.Random(f"2026-12-14-curve-{B1}-{B2}-{curves}-{n}").randrange(2**63)
                    job = pool.submit(try_ecm, n, B1, B2, curves, seed, deadline, montgomery)
                    pending[job] = n
            if time.monotonic() >= deadline or not active:
                break
    write_summary(folder, started, targets, attempts, hits, attempted, "finished")
    print((folder / "summary.json").read_text(), flush=True)


def parse_pass(value):
    try:
        B1, B2, curves = map(int, value.split(":"))
    except ValueError as error:
        raise argparse.ArgumentTypeError("expected B1:B2:curves") from error
    if B1 < 2 or B2 != B1 or curves < 1:
        raise argparse.ArgumentTypeError("stage one requires B1 >= 2, B2 = B1 and at least one curve")
    return B1, B2, curves


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("--workers", type=int, default=2)
    cli.add_argument("--minutes", type=float, default=45)
    source = cli.add_mutually_exclusive_group()
    source.add_argument("--continue-from", type=Path)
    source.add_argument("--targets-from", type=Path)
    cli.add_argument("--stage-one", action="store_true", required=True)
    cli.add_argument("--pass", dest="passes", type=parse_pass, action="append",
                     help="B1:B2:curves; repeat to specify successive passes")
    cli.add_argument("--escalate", action="store_true", help="keep raising B1 within the slot")
    cli.add_argument("--max-bound", type=int, default=2_000_000,
                     help="largest automatic B1 before increasing the curve budget instead")
    cli.add_argument("--montgomery", action="store_true",
                     help="use Montgomery stage one for remaining work, retaining completed passes")
    args = cli.parse_args()
    if args.workers < 1 or args.minutes <= 0 or args.max_bound < 2:
        cli.error("workers and minutes must be positive and max-bound must be at least two")
    run(args.output, args.workers, args.minutes, args.continue_from, args.passes,
        args.targets_from, args.escalate, args.max_bound, args.montgomery)
