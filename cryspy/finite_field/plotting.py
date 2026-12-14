"""Plot trial division against Rabin's test for irreducibility (issue #70).

Run from the top of the repo:

    python -m cryspy.finite_field.plotting --mode degree     # p = 2, degrees 2 to 32
    python -m cryspy.finite_field.plotting                   # field sizes up to 256
    python -m cryspy.finite_field.plotting --mode degree --p 3 --max-degree 20 --limit 5

Two modes:

    size    every field size q = p^n <= --max-size with n >= 2 (default 256);
            x-axis: field size q, labeled p^n.
    degree  one fixed base prime (default p = 2) and degrees n from
            --min-degree to --max-degree (default 2 to 32); x-axis: degree n.

In both modes each method gets the same three degree-n inputs over F_p,
built before any timing, and drawn in separate panels:

    irreducible  a known irreducible polynomial;
    x^n          reducible; trial division finds the factor x at once;
    product      reducible; a product of known irreducibles of degrees
                 floor(n/2) and ceil(n/2), so trial division searches up to
                 degree floor(n/2).

Each point is the median of 5 timed samples, per call. Fast calls are timed
in batches (a sample is many calls in a row, divided by the number of calls).
Answers are checked. A run past --limit is a hollow triangle at the limit;
in degree mode that method is then skipped for that input at higher degrees,
and skipped cases are left blank. A progress line is printed after each
degree (or field), with any timeouts. The timing table is printed at the end, with the
ratio trial division / Rabin (above 1 means Rabin is faster).

Needs matplotlib (already on Colab; otherwise pip install matplotlib).
"""

import argparse

from .scaling import (INPUTS, degree_cases, field_cases, print_irreducibility_table,
                      time_irreducibility)

METHODS = ["is_irreducible_slow", "is_irreducible"]
LABELS = {"is_irreducible_slow": "trial division", "is_irreducible": "Rabin"}
COLORS = {"is_irreducible_slow": "#d95f02", "is_irreducible": "#1b9e77"}
TITLES = {
    "irreducible": "irreducible input",
    "x^n": "reducible input x^n",
    "product": "reducible input: product of degrees\nfloor(n/2) and ceil(n/2)",
}


def plot(records, limit, out, mode):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    x_key = "n" if mode == "degree" else "q"
    fig, axes = plt.subplots(1, 3, figsize=(17, 5.5), sharey=True)
    for ax, label in zip(axes, INPUTS):
        rows = [r for r in records if r["input"] == label]
        for method in METHODS:
            mine = [r for r in rows if r["method"] == method]
            done = [r for r in mine if isinstance(r["seconds"], float)]
            late = [r for r in mine if r["seconds"] is None]
            ax.plot([r[x_key] for r in done], [r["seconds"] for r in done], "o-",
                    color=COLORS[method], label=LABELS[method], markersize=5, linewidth=1)
            if late:
                ax.plot([r[x_key] for r in late], [limit] * len(late), "^", color=COLORS[method],
                        markerfacecolor="none", markersize=10, markeredgewidth=1.5,
                        linestyle="none", label=f"{LABELS[method]}: past {limit:g} s limit")
        if mode == "size":
            # label each field once, above its highest point
            for q in sorted({r["q"] for r in rows}):
                here = [r for r in rows if r["q"] == q]
                top = max(r["seconds"] if isinstance(r["seconds"], float) else limit for r in here)
                ax.annotate(f"{here[0]['p']}^{here[0]['n']}", (q, top), textcoords="offset points",
                            xytext=(0, 6), ha="center", fontsize=8, color="#444444")
            ax.set_xscale("log")
            ax.set_xlabel("field size q = p^n")
        else:
            degrees = sorted({r["n"] for r in rows})
            step = 1 if len(degrees) <= 16 else 2
            ax.set_xticks(degrees[::step])
            ax.set_xlabel(f"degree n (over F_{rows[0]['p']})")
        ax.set_yscale("log")
        ax.set_title(TITLES[label])
        ax.grid(True, which="both", alpha=0.25)
        ax.legend(fontsize=9)
    axes[0].set_ylabel("median runtime per call (seconds)")
    if mode == "degree":
        title = f"Irreducibility of a degree-n polynomial over F_{records[0]['p']}: trial division vs. Rabin"
    else:
        title = "Irreducibility of a degree-n polynomial over F_p: trial division vs. Rabin"
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    print(f"saved {out}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["size", "degree"], default="size",
                        help="size: all fields p^n <= --max-size; degree: fixed p, "
                             "degrees --min-degree to --max-degree (default size)")
    parser.add_argument("--max-size", type=int, default=256,
                        help="size mode: largest field size q = p^n to test (default 256)")
    parser.add_argument("--p", type=int, nargs="+", metavar="P",
                        help="size mode: only these base primes (default: all); "
                             "degree mode: the one base prime (default 2)")
    parser.add_argument("--min-degree", type=int, default=2,
                        help="degree mode: smallest degree (default 2)")
    parser.add_argument("--max-degree", type=int, default=32,
                        help="degree mode: largest degree (default 32)")
    parser.add_argument("--limit", type=float, default=2.0,
                        help="seconds allowed for each timed sample (default 2)")
    parser.add_argument("--out",
                        help="PNG file to save (default irreducibility.png, "
                             "or irreducibility_degree.png in degree mode)")
    args = parser.parse_args()
    if args.limit <= 0:
        parser.error("--limit must be positive")

    if args.mode == "degree":
        if args.p and len(args.p) != 1:
            parser.error("degree mode takes one base prime")
        p = args.p[0] if args.p else 2
        if args.min_degree < 2 or args.max_degree < args.min_degree:
            parser.error("need 2 <= --min-degree <= --max-degree")
        cases = degree_cases(p, args.min_degree, args.max_degree)
        out = args.out or "irreducibility_degree.png"
    else:
        cases = field_cases(args.max_size, set(args.p) if args.p else None)
        if not cases:
            parser.error("no fields p^n <= max size with n >= 2 for those primes")
        out = args.out or "irreducibility.png"

    records = time_irreducibility(METHODS, cases, args.limit,
                                  skip_after_timeout=(args.mode == "degree"), progress=True)
    print()
    print_irreducibility_table(records, args.limit)
    plot(records, args.limit, out, args.mode)


if __name__ == "__main__":
    main()
