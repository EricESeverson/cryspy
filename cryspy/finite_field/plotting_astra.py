"""A paired timing plot for extension fields. Requires matplotlib and POSIX alarms.

python -m cryspy.finite_field.plotting_astra --max-size 256 --limit 2 --out fields.png
Add --p 2 3 5 to restrict the characteristics.
"""
import argparse
import csv
import math
from pathlib import Path
from statistics import median

from .core import Polynomial
from .scaling import timed, TooSlow, IRREDUCIBLE_OVER_F2, polynomial_from_exponents

METHODS = ("is_irreducible_slow", "is_irreducible")
COLORS = ("#ac4824", "#007775")


def fields(bound, primes):
    for p in range(2, math.isqrt(bound) + 1):
        if primes and p not in primes:
            continue
        if any(p % i == 0 for i in range(2, math.isqrt(p) + 1)):
            continue
        n = 2
        while p**n <= bound:
            yield p**n, p, n
            n += 1


def specimen(p, n, limit):
    if p == 2 and n in IRREDUCIBLE_OVER_F2:
        return polynomial_from_exponents(IRREDUCIBLE_OVER_F2[n])
    # Generate outside the measurement. Both methods check the chosen input.
    for k in range(1, p**n):
        if k % p == 0:
            continue
        f = Polynomial([(k // p**i) % p for i in range(n)] + [1])
        result = []
        if timed(lambda: result.append(f.is_irreducible(p)), limit) is None:
            return None
        if result[0]:
            return f
    raise ValueError((p, n))


def benchmark(cases, limit):
    rows = []
    for q, p, n in cases:
        for expected, f in [(True, specimen(p, n, max(1, limit))),
                            (False, Polynomial([0]*n + [1]))]:
            times = [[], []]
            for repeat in range(3):
                for j in (repeat % 2, 1 - repeat % 2):
                    if f is None or times[j] is None:
                        continue
                    method = getattr(f, METHODS[j])
                    answer = []
                    try:
                        t = timed(lambda: answer.append(method(p)), limit)
                    except TooSlow:
                        t = None
                    if t is None:
                        times[j] = None
                    elif answer != [expected]:
                        raise ValueError(f"Wrong answer for {f} mod {p} by {METHODS[j]}")
                    else:
                        times[j].append(t * 1e6)
            label = "irreducible" if expected else "x^n"
            pair = [median(ts) if ts else ("setup limit" if f is None else "timeout")
                    for ts in times]
            rows.append([q, p, n, label, str(f), *pair])
            print(f"{q:6}  {p}^{n}  {label:12}", *[
                f"{t:9.2f} µs" if isinstance(t, float) else t for t in pair])
    return rows


def render(rows, out, limit):
    from matplotlib.figure import Figure
    import matplotlib.ticker as mt
    fig = Figure(figsize=(max(13, len(rows)*0.43), 6), layout="constrained")
    axes = fig.subplots(1, 2, sharey=True)
    fig.suptitle("Irreducibility  /  How much does the input matter?",
                 fontsize=19, fontweight="bold")
    for i, ax in enumerate(axes):
        panel = rows[i::2]
        ax.set_title(["Known irreducible", "Easy factor  ·  xⁿ"][i], loc="left", pad=16)
        ax.set_yscale("log")
        ax.yaxis.set_major_formatter(mt.FuncFormatter(lambda y, _: f"{y:g}"))
        ax.grid(axis="y", alpha=.22)
        ax.spines[["right", "top"]].set_visible(False)
        for x, row in enumerate(panel):
            a, b = row[-2:]
            if x % 2 == 0:
                ax.axvspan(x-.5, x+.5, color="#f2f5f4", zorder=-2)
            if isinstance(a, float) and isinstance(b, float):
                ax.plot([x-.11, x+.11], [a,b], color="#98a8ac", zorder=1)
            for j, t in enumerate([a,b]):
                late = isinstance(t, str)
                ax.scatter(x + .22*j-.11, limit*1e6 if late else t,
                           marker=("x" if t == "setup limit" else "^") if late else "os"[j],
                           color=COLORS[j], s=45, zorder=2)
        ax.set_xticks(range(len(panel)), [f"{q}\n${p}^{{{n}}}$" for q,p,n,*_ in panel],
                      fontsize=9)
        ax.set_xlabel("Field size q   /   pⁿ     (equally spaced cases)", labelpad=10)
        ax.margins(y=.18)
        for j, label in enumerate(["Trial division", "Rabin"]):
            ax.scatter([], [], marker="os"[j], color=COLORS[j], label=label)
        ax.legend(frameon=False, loc="best")
    axes[0].set_ylabel("Median of three runs  ·  µs  (log scale)")
    fig.supxlabel(f"▲  per-run limit {limit:g} s      ×  specimen unavailable      |      Same polynomial within each pair", fontsize=10)
    fig.savefig(out, dpi=155)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--p", nargs="+", type=int)
    parser.add_argument("--max-size", type=int, default=256)
    parser.add_argument("--limit", type=float, default=2)
    parser.add_argument("--out", type=Path, default=Path("fields.png"))
    args = parser.parse_args()
    if not math.isfinite(args.limit) or args.limit <= 0 or args.out.suffix.lower() != ".png":
        parser.error("Use a positive finite limit and a PNG path")
    cases = sorted(fields(args.max_size, args.p))
    if not cases:
        parser.error("No extension fields in this selection")
    print("     q  p^n  input          trial        Rabin")
    data = benchmark(cases, args.limit)
    with args.out.with_suffix(".csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["q","p","n","input","f","trial_us","rabin_us"])
        writer.writerows(data)
    render(data, args.out, args.limit)
