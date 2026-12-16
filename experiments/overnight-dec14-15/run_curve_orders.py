"""Determine base-point orders on the same unscreened curves as run_walk.py."""

import argparse
from datetime import datetime
import json
from math import isqrt
from pathlib import Path
import signal
import sys
from time import monotonic

from run_walk import TimeLimit, alarm_handler, curve_case, search, time_limit


def measure(exponent, limit, memory_limit, batch=False):
    from cryspy.number_theory import factorize
    from curve_batches import search_batched
    search_fn = search_batched if batch else search

    started = monotonic()
    result = {"parameter": exponent, "budget_seconds": limit, "batched": batch}
    phase = "choose_base"
    try:
        with time_limit(limit):
            info, base, identity, combine, scale, key, upper, _ = curve_case(exponent)
            p = int(info["p"])
            lower = p + 1 - isqrt(4*p)
            result.update(info, lower_bound=str(lower), upper_bound=str(upper))

            phase = "find_multiple"
            t0 = monotonic()
            offset, babies, giants = search_fn(base, scale(base, -lower), identity, combine,
                                             scale, key, upper-lower+1, memory_limit)
            multiple = lower + offset
            if scale(base, multiple) != identity:
                raise ValueError("Candidate multiple failed the scalar check")
            result.update(multiple=str(multiple), babies=babies, giants=giants,
                          multiple_seconds=round(monotonic()-t0, 5))

            phase = "determine_point_order"
            t0 = monotonic()
            order = multiple
            for prime in factorize(multiple):
                while order % prime == 0 and scale(base, order//prime) == identity:
                    order //= prime
            low_multiple = (lower + order - 1)//order
            high_multiple = upper//order
            candidates = high_multiple - low_multiple + 1
            result.update(point_order=str(order), group_order_candidates=candidates,
                          group_order=str(low_multiple * order) if candidates == 1 else None,
                          order_seconds=round(monotonic()-t0, 5), status="verified")
    except TimeLimit:
        result.update(status="timeout", phase=phase)
    result["seconds"] = round(monotonic()-started, 5)
    return result


def verified_parameters(paths):
    completed = set()
    for path in paths:
        with path.open() as log:
            for line in log:
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    if line.endswith("\n"):
                        raise
                    break
                if record["status"] == "verified":
                    completed.add(record["parameter"])
    return completed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("stop_at", type=datetime.fromisoformat)
    parser.add_argument("--parameters", type=int, nargs="+")
    parser.add_argument("--seconds-per-case", type=float, default=120)
    parser.add_argument("--memory-limit", type=int, default=131_072)
    parser.add_argument("--grind", action="store_true")
    parser.add_argument("--resume-from", type=Path, action="append", default=[])
    parser.add_argument("--batch", action="store_true", help="batch curve additions and use signed baby steps")
    args = parser.parse_args()
    parameters = args.parameters or list(range(3, 31 if args.grind else 23))
    if min(parameters) < 1 or min(args.seconds_per_case, args.memory_limit) <= 0:
        parser.error("all parameters and limits must be positive")
    signal.signal(signal.SIGALRM, alarm_handler)
    sys.path.insert(0, str(args.source.resolve()))
    with args.output.open("x", buffering=1) as log:
        completed = verified_parameters(args.resume_from)
        pending = [exponent for exponent in parameters if exponent not in completed]
        for grind in (False, True) if args.grind else (False,):
            retry = []
            for exponent in sorted(pending, reverse=True) if grind else pending:
                remaining = (args.stop_at - datetime.now()).total_seconds()
                if remaining <= 0:
                    return
                budget = remaining if grind else min(remaining, args.seconds_per_case)
                if grind:
                    log.write(json.dumps({"parameter": exponent, "status": "running", "grind": True,
                                          "budget_seconds": budget}) + "\n")
                result = measure(exponent, budget, args.memory_limit, args.batch)
                result["grind"] = grind
                log.write(json.dumps(result) + "\n")
                print(json.dumps(result), flush=True)
                if result["status"] == "timeout":
                    retry.append(exponent)
            pending = retry


if __name__ == "__main__":
    main()
