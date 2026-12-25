"""Benchmark recovery of noisy points on Elizabeth's teaching lattices."""

import argparse
from contextlib import contextmanager
from datetime import datetime
from fractions import Fraction
import json
from pathlib import Path
from random import Random
import signal
from time import monotonic


class TimeLimit(Exception):
    pass


def timed_out(_signal, _frame):
    raise TimeLimit


@contextmanager
def time_limit(seconds):
    signal.setitimer(signal.ITIMER_REAL, max(seconds, 0.001))
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def dot(left, right):
    return sum(a*b for a, b in zip(left, right, strict=True))


def subtract_multiple(a, b, multiplier):
    return [x-multiplier*y for x, y in zip(a, b, strict=True)]


class GramSchmidt:
    """Exact orthogonal columns and projection coefficients of a basis prefix."""

    def __init__(self):
        self.vectors = []
        self.norms = []
        self.coefficients = []

    def extend(self, column):
        projection = list(column)
        coefficients = []
        for orthogonal, norm in zip(self.vectors, self.norms, strict=True):
            coefficient = Fraction(dot(column, orthogonal), norm)
            coefficients.append(coefficient)
            projection = subtract_multiple(projection, orthogonal, coefficient)
        norm = dot(projection, projection)
        if norm == 0:
            raise ValueError("Linearly dependent columns")
        self.vectors.append(projection)
        self.norms.append(norm)
        self.coefficients.append(coefficients)

    def truncate(self, length):
        del self.vectors[length:]
        del self.norms[length:]
        del self.coefficients[length:]


def orthogonalize(basis):
    gs = GramSchmidt()
    for vector in basis:
        gs.extend(vector)
    return gs


def lll(public_basis):
    """Size-reduce, then swap adjacent columns that fail the Lovász test."""
    basis = [vector.copy() for vector in public_basis]
    gs = GramSchmidt()
    gs.extend(basis[0])
    delta = Fraction(99, 100)
    k = 1
    swaps = 0
    while k < len(basis):
        gs.extend(basis[k])
        mu = gs.coefficients[k]
        for j in range(k - 1, -1, -1):
            multiple = round(mu[j])
            if multiple:
                basis[k] = subtract_multiple(basis[k], basis[j], multiple)
                mu[j] -= multiple
                for i in range(j):
                    mu[i] -= multiple * gs.coefficients[j][i]
        if gs.norms[k] >= (delta - mu[k-1]**2) * gs.norms[k-1]:
            k += 1
        else:
            basis[k-1], basis[k] = basis[k], basis[k-1]
            gs.truncate(k-1)
            if k == 1:
                gs.extend(basis[0])
            k = max(1, k-1)
            swaps += 1
    return basis, gs, swaps


def nearest_plane(target, basis, gs):
    remaining = list(target)
    for vector, orthogonal, norm in reversed(list(zip(basis, gs.vectors, gs.norms, strict=True))):
        multiple = round(Fraction(dot(remaining, orthogonal), norm))
        remaining = subtract_multiple(remaining, vector, multiple)
    return subtract_multiple(target, remaining, 1)


def private_rounding(target, basis, gs):
    """Elizabeth's independent coordinate rounding, using exact arithmetic."""
    coordinates = [Fraction(dot(target, vector), norm)
                   for vector, norm in zip(gs.vectors, gs.norms, strict=True)]
    for j in range(len(basis)-1, -1, -1):
        coordinates[j] -= sum(gs.coefficients[i][j] * coordinates[i]
                              for i in range(j+1, len(basis)))
    rounded = list(map(round, coordinates))
    return [dot(row, rounded) for row in zip(*basis, strict=True)]


def notebook_case():
    public = [[2, 2], [20, 22]]
    goal = [42, 46]
    target = [Fraction("42.2"), Fraction("45.7")]
    reduced, gs, _ = lll(public)
    recovered = nearest_plane(target, reduced, gs)
    if recovered != goal:
        raise RuntimeError(f"Notebook check failed: {recovered}")
    print(f"Notebook check: recovered {recovered} from the public basis", flush=True)


def make_case(dimension, seed, samples):
    rng = Random(f"Elizabeth GGH {dimension} {seed}")
    # Columns, with Elizabeth's diagonal scale, perturbations and scramble.
    good = [[10*dimension*(i == j) + rng.randint(-2, 2) for i in range(dimension)]
            for j in range(dimension)]
    public = [vector.copy() for vector in good]
    for _ in range(10*dimension):
        i, j = rng.sample(range(dimension), 2)
        public[i] = subtract_multiple(public[i], public[j], rng.choice((-2, -1, 1, 2)))

    noise_bound = max(1, dimension//2)
    gs = orthogonalize(good)
    cases = []
    for _ in range(samples):
        coordinates = [rng.randint(-8, 8) for _ in range(dimension)]
        point = [dot(row, coordinates) for row in zip(*public, strict=True)]
        target = [value + rng.randint(-noise_bound, noise_bound) for value in point]
        cases.append((target, point, private_rounding(target, good, gs) == point))
    return public, cases, noise_bound


def run_key(dimension, seed, samples, limit, integer_lll=False):
    result = {"dimension": dimension, "seed": seed, "samples": samples,
              "seconds_limit": limit}
    started = monotonic()
    phase = "setup"
    try:
        with time_limit(limit):
            public, cases, noise_bound = make_case(dimension, seed, samples)
            eligible = [(target, planted) for target, planted, works in cases if works]
            result.update(noise_bound=noise_bound, private_recovered=len(eligible),
                          max_public_entry_bits=max(abs(x).bit_length() for vector in public for x in vector))
            t0 = monotonic()
            phase = "reduction"
            if integer_lll:
                from integer_lll import reduce_basis
                reduced, swaps = reduce_basis(public)
                gs = orthogonalize(reduced)
            else:
                reduced, gs, swaps = lll(public)
            t1 = monotonic()
            result.update(reduction_seconds=round(t1-t0, 6), swaps=swaps)
            phase = "decoding"
            recovered = sum(nearest_plane(target, reduced, gs) == planted
                            for target, planted in eligible)
            result.update(status="finished", recovered=recovered,
                          decoding_seconds=round(monotonic()-t1, 6))
    except TimeLimit:
        result.update(status="timeout", phase=phase)
    result["elapsed_seconds"] = round(monotonic()-started, 6)
    return result


def prior_keys(path, samples, limit):
    """Read completed outcomes, tolerating a partial final write after a stop."""
    if not path.exists():
        return set()
    result = set()
    with path.open() as log:
        for line in log:
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                if line.endswith("\n"):
                    raise
                break
            if row.get("status") == "running":
                continue
            if row["samples"] == samples and (row["status"] == "finished" or
                                                row["seconds_limit"] >= limit):
                result.add((row["dimension"], row["seed"]))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("stop_at", type=datetime.fromisoformat)
    parser.add_argument("--dimensions", nargs="+", type=int)
    parser.add_argument("--seed-start", type=int, default=0)
    parser.add_argument("--keys", type=int, default=4)
    parser.add_argument("--samples", type=int, default=12)
    parser.add_argument("--seconds-per-key", type=float, default=180)
    parser.add_argument("--grind", action="store_true")
    parser.add_argument("--integer-lll", action="store_true",
                        help="use incremental exact integer LLL, with a separate output file")
    args = parser.parse_args()
    dimensions = args.dimensions or ([2, 4, 8, 16, 32, 64, 96, 128] if args.grind else [2, 4, 8, 16, 32, 64])
    if min(dimensions) < 2 or min(args.keys, args.samples, args.seconds_per_key) <= 0:
        parser.error("dimensions must be at least two and key, sample and time limits must be positive")
    signal.signal(signal.SIGALRM, timed_out)
    notebook_case()
    existing = prior_keys(args.output, args.samples, args.seconds_per_key)
    with args.output.open("a", buffering=1) as log:
        # Discard only an interrupted final record before appending new rows.
        with args.output.open("rb+") as repair:
            if repair.seek(0, 2):
                repair.seek(-1, 2)
                if repair.read() != b"\n":
                    repair.seek(0)
                    data = repair.read()
                    repair.truncate(data.rfind(b"\n") + 1)
        pending = [(dimension, seed) for dimension in dimensions
                   for seed in range(args.seed_start, args.seed_start + args.keys)
                   if (dimension, seed) not in existing]
        if args.grind:
            # A prior timeout can go straight to the final round.
            completed = prior_keys(args.output, args.samples, float("inf"))
            retry = [key for key in existing if key not in completed
                     and key[0] in dimensions and args.seed_start <= key[1] < args.seed_start + args.keys]
        else:
            retry = []
        for grind in (False, True) if args.grind else (False,):
            cases = sorted(retry, key=lambda key: (-key[0], key[1])) if grind else pending
            for dimension, seed in cases:
                remaining = (args.stop_at - datetime.now()).total_seconds()
                if remaining <= 0:
                    return
                budget = remaining if grind else min(args.seconds_per_key, remaining)
                if grind:
                    log.write(json.dumps({"dimension": dimension, "seed": seed, "samples": args.samples,
                                          "seconds_limit": budget, "status": "running", "grind": True}) + "\n")
                result = run_key(dimension, seed, args.samples, budget, args.integer_lll)
                result["reducer"] = "integer" if args.integer_lll else "fraction"
                result["grind"] = grind
                log.write(json.dumps(result) + "\n")
                print(json.dumps(result), flush=True)
                if not grind and result["status"] == "timeout":
                    retry.append((dimension, seed))


if __name__ == "__main__":
    main()
