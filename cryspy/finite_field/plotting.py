"""Plot trial division against Rabin's test for irreducibility (issue #70).

Run from the top of the repo:

    python -m cryspy.finite_field.plotting
    python -m cryspy.finite_field.plotting --max-size 256 --p 2 3 5 --limit 2 --out irreducibility.png

For every field size q = p^n <= max size with n >= 2, both methods get the
same two degree-n polynomials over F_p: a known irreducible one and the
reducible x^n. Each point is the median of 3 runs; answers are checked.
The timing table is printed too, so each point can be looked up.

Two panels, irreducible inputs and reducible inputs: field size q on the
x-axis, median runtime on a log y-axis, one color per method, each point
labeled p^n. A run past --limit is drawn as a hollow triangle at the limit.

Needs matplotlib (already on Colab; otherwise pip install matplotlib).
"""

import argparse

from .scaling import field_cases, print_irreducibility_table, time_irreducibility

METHODS = ["is_irreducible_slow", "is_irreducible"]
LABELS = {"is_irreducible_slow": "trial division", "is_irreducible": "Rabin"}
COLORS = {"is_irreducible_slow": "#d95f02", "is_irreducible": "#1b9e77"}
INPUTS = ["irreducible", "reducible"]


def plot(records, limit, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5), sharey=True)
    for ax, label in zip(axes, INPUTS):
        rows = [r for r in records if r["input"] == label]
        for method in METHODS:
            done = [r for r in rows if r["method"] == method and r["seconds"] is not None]
            late = [r for r in rows if r["method"] == method and r["seconds"] is None]
            ax.plot([r["q"] for r in done], [r["seconds"] for r in done], "o-",
                    color=COLORS[method], label=LABELS[method], markersize=6, linewidth=1)
            if late:
                ax.plot([r["q"] for r in late], [limit] * len(late), "^", color=COLORS[method],
                        markerfacecolor="none", markersize=9, linestyle="none",
                        label=f"{LABELS[method]}: past {limit:g} s limit")
        # label each field once, above its highest point
        for q in sorted({r["q"] for r in rows}):
            here = [r for r in rows if r["q"] == q]
            top = max(r["seconds"] if r["seconds"] is not None else limit for r in here)
            ax.annotate(f"{here[0]['p']}^{here[0]['n']}", (q, top), textcoords="offset points",
                        xytext=(0, 6), ha="center", fontsize=8, color="#444444")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(f"{label} input" + (" (a known irreducible f)" if label == "irreducible" else " (x^n)"))
        ax.set_xlabel("field size q = p^n")
        ax.grid(True, which="both", alpha=0.25)
        ax.legend(fontsize=9)
    axes[0].set_ylabel("median runtime (seconds)")
    fig.suptitle("Irreducibility of a degree-n polynomial over F_p: trial division vs. Rabin")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    print(f"saved {out}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-size", type=int, default=256,
                        help="largest field size q = p^n to test (default 256)")
    parser.add_argument("--p", type=int, nargs="+", metavar="P",
                        help="only these base primes (default: all)")
    parser.add_argument("--limit", type=float, default=2.0,
                        help="seconds allowed for each run (default 2)")
    parser.add_argument("--out", default="irreducibility.png",
                        help="PNG file to save (default irreducibility.png)")
    args = parser.parse_args()
    if args.limit <= 0:
        parser.error("--limit must be positive")

    cases = field_cases(args.max_size, set(args.p) if args.p else None)
    if not cases:
        parser.error("no fields p^n <= max size with n >= 2 for those primes")
    records = time_irreducibility(METHODS, cases, args.limit)
    print_irreducibility_table(records, args.limit)
    plot(records, args.limit, args.out)


if __name__ == "__main__":
    main()
