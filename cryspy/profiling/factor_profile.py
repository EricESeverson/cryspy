"""Factoring profiler: checks and times factoring functions side by side.

    factor(n) -> a factor d of n with 1 < d < n

Also accepted: a list or tuple of factors whose product is n, like [p, q],
or a dict {prime: exponent} like cp.factorize gives. None means "I found no
factor" and shows as "no factor", which is not the same as a wrong answer.
Answers are checked by multiplying and dividing, so there is no answer key.

The cases come in families, each a ladder from easy to hard:
    small and odd shapes   tiny n, even n, prime powers, three primes
    one small factor       a small p times a 200-bit q
    balanced               two random primes of the same size
    close primes           p and q close together
    smooth p - 1           every prime in p - 1 is small
    puzzles                the six 2.2.A puzzle n
Inside a family, a function that runs out of time give_up times in a row
skips the rest of that family, then starts fresh on the next family. The
puzzles are never skipped and get a longer time limit (puzzle_time, 10 s).

In Colab (after the usual setup cell):
    !pip install -q line_profiler
    from cryspy.profiling.factor_profile import test_factor, line_profile
    test_factor(team.factor_rho, team.factor_fermat)    # every family
    test_factor(team.factor_rho, families=["balanced"])
    test_factor(team.factor_rho, numbers=[8051, n6])     # your own n
    test_factor(team.factor_rho, time_limit=5, give_up=None)   # everything
    line_profile(team.factor_rho, 8051)

From the command line (this is what the GitHub Action runs):
    python -m cryspy.profiling.factor_profile 2.2.A/alice.py --markdown
which tests every function in that file whose name starts with "factor".
"""

import argparse
import importlib.util
import inspect
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))

from cryspy.profiling import run, short, _named

QUICK_TRY = 0.1     # seconds, for a case after a function has given up


def fmt_time(s):
    """Three significant figures: 420 ns, 3.17 µs, 41.2 ms, 1.22 s."""
    for scale, unit in ((1e-6, "ns"), (1e-3, "µs"), (1, "ms")):
        if s < scale:
            v = s / scale * 1000
            break
    else:
        v, unit = s, "s"
    d = 2 if v < 10 else 1 if v < 100 else 0
    return f"{v:.{d}f} {unit}"


with open(os.path.join(HERE, "factor_cases.json")) as f:
    CASES = [dict(c, n=int(c["n"])) for c in json.load(f)]
FAMILIES = list(dict.fromkeys(c["family"] for c in CASES))


def judge(x, n):
    """Is x a correct answer for n? Returns (status, text)."""
    if x is None:
        return "none", "no factor"
    if isinstance(x, bool):
        return "wrong", f"gave {x}"
    if isinstance(x, int):
        if 1 < x < n and n % x == 0:
            return "ok", ""
        if x in (1, n, -1, -n):
            return "wrong", f"gave {'1' if abs(x) == 1 else 'n'}"
        return "wrong", f"gave {short(x)}"
    if isinstance(x, dict):
        parts = [p ** e for p, e in x.items()] if all(
            isinstance(p, int) and isinstance(e, int) and e > 0
            for p, e in x.items()) else None
        trivial = len(x) == 1 and next(iter(x.values())) == 1
    elif isinstance(x, (list, tuple, set)):
        parts = list(x) if all(isinstance(p, int) for p in x) else None
        trivial = len(parts or []) < 2
    else:
        return "wrong", f"gave a {type(x).__name__}"
    if parts is None or any(p < 2 for p in parts):
        return "wrong", f"gave {short(x)}"
    if math.prod(parts) != n:
        return "wrong", "product is not n"
    if trivial:
        return "wrong", "gave n"
    return "ok", ""


def check_cell(f, n, time_limit):
    """Runs f(n) once: returns (status, text, seconds, error or None, answer)."""
    status, x, seconds = run(f, (n,), time_limit)
    if status == "slow":
        return "slow", f"over {time_limit:g} s", seconds, None, None
    if status == "error":
        return "error", x, seconds, None, None
    status, text = judge(x, n)
    if status == "ok":
        return "ok", fmt_time(seconds), seconds, None, x
    if status == "none":
        return "none", f"no factor {fmt_time(seconds)}", seconds, None, None
    return "wrong", text, seconds, None, None


class _Catch:
    """Wraps f so the profiler keeps the exception message."""

    def __init__(self, f):
        self.f, self.__name__ = f, f.__name__
        self.__wrapped__ = f
        self.error = None

    def __call__(self, n):
        from cryspy.profiling import TooSlow
        try:
            return self.f(n)
        except TooSlow:
            raise
        except Exception as e:
            self.error = f"{type(e).__name__}: {e}"[:200]
            raise


def _rows(families=None, cases=None, numbers=None):
    """The cases to run, as dicts with id, family, label, n."""
    if numbers is not None:
        return [dict(id=k, family="your numbers", label="", n=int(x))
                for k, x in enumerate(numbers, 1)]
    rows = CASES
    if families is not None:
        if isinstance(families, str):
            families = [families]
        want = [w.lower() for w in families]
        bad = [w for w in want if not any(fam.startswith(w) for fam in FAMILIES)]
        if bad:
            raise ValueError(f"no family {bad[0]!r}; the families are "
                             + ", ".join(repr(fam) for fam in FAMILIES))
        rows = [c for c in rows if any(c["family"].startswith(w) for w in want)]
    if cases is not None:
        rows = [c for c in rows if c["id"] in set(cases)]
    return rows


_FS = []


def _limits(c, time_limit, puzzle_time, give_up):
    """Puzzles are never skipped and may get their own time limit."""
    if c["family"] == "puzzles":
        return puzzle_time or time_limit, None
    return time_limit, give_up


def _column(j, rows, time_limit, give_up, puzzle_time=None):
    """Function number j on every row: one column of the table."""
    f = _Catch(_FS[j])
    col, streak, family = [], 0, None
    for c in rows:
        if c["family"] != family:
            family, streak = c["family"], 0
        lim, gu = _limits(c, time_limit, puzzle_time, give_up)
        if gu and streak >= gu:
            cell = check_cell(f, c["n"], QUICK_TRY)
            if cell[0] == "slow":
                cell = ("skip", "skipped", cell[2], None, None)
            else:
                streak = 0          # a quick success earns full time again
        else:
            cell = check_cell(f, c["n"], lim)
            streak = streak + 1 if cell[0] == "slow" else 0
        status, text, sec, _, x = cell
        err = f.error if status == "error" else None
        col.append((c["id"], status, text, sec, err))
    return col


MARK = {"ok": "✓", "slow": "·", "skip": "·", "none": "–", "wrong": "✗",
        "error": "✗"}


def _family_summary(names, rows, cols):
    """For each function and family: 'k of m' right, plus the biggest n it
    factored. Returns (header, rows of cells)."""
    fams = list(dict.fromkeys(c["family"] for c in rows))
    head = ["function", "right"] + fams
    out = []
    for nm, col in zip(names, cols):
        cells = [nm, f"{sum(s == 'ok' for _, s, *_ in col)} of {len(col)}"]
        for fam in fams:
            idx = [k for k, c in enumerate(rows) if c["family"] == fam]
            ok = [k for k in idx if col[k][1] == "ok"]
            big = max((rows[k]["n"].bit_length() for k in ok), default=None)
            cells.append(f"{len(ok)} of {len(idx)}"
                         + (f", to {big} bits" if big else ""))
        out.append(cells)
    return head, out


def _errors(names, cols):
    """The first error message from each function that raised one."""
    out = []
    for nm, col in zip(names, cols):
        e = next((c[4] for c in col if c[1] == "error" and c[4]), None)
        if e:
            out.append((nm, e))
    return out


def _describe(c):
    return [str(c["id"]), c["family"], c["label"],
            str(c["n"].bit_length()), short(c["n"])]


DESCRIBE_HEAD = ["#", "family", "case", "bits", "n"]


def test_factor(*fs, families=None, cases=None, numbers=None, time_limit=1.0,
                give_up=3, puzzle_time=10.0, markdown=False, out=None,
                parallel=False):
    """Run every function on every case, family by family.

        test_factor(f, g)                          every family
        test_factor(f, families=["balanced", "close"])
        test_factor(f, numbers=[8051, 2**64 + 1])  your own n
        test_factor(f, time_limit=5, give_up=None) no skipping, 5 s each
        test_factor(f, families=["puzzles"], puzzle_time=30)

    The puzzles are never skipped and get puzzle_time seconds each.

    In a notebook, rows print as they finish, then a colored table."""
    out = out or sys.stdout
    fs = _named(fs)
    names = [f.__name__ for f in fs]
    rows = _rows(families, cases, numbers)
    if not markdown and not parallel:
        cols = _stream(fs, names, rows, time_limit, give_up, out, puzzle_time)
    else:
        _FS[:] = fs
        if parallel and len(fs) > 1:
            import multiprocessing as mp
            with mp.get_context("fork").Pool(len(fs)) as pool:
                cols = pool.starmap(_column, [(j, rows, time_limit, give_up,
                                               puzzle_time)
                                              for j in range(len(fs))])
        else:
            cols = [_column(j, rows, time_limit, give_up, puzzle_time)
                    for j in range(len(fs))]
        _report(names, rows, cols, time_limit, give_up, markdown, out)
    test_factor.last = dict(names=names, rows=rows, cols=cols)
    if out is sys.stdout and not markdown:
        _show_html(names, rows, cols, time_limit)
        return None
    return cols


def _stream(fs, names, rows, time_limit, give_up, out, puzzle_time=None):
    """Notebook mode: one printed row per case, as soon as it is done."""
    print("  ".join(["#".rjust(3), "case".ljust(34)]
                    + [n.rjust(max(len(n), 18)) for n in names]),
          file=out, flush=True)
    cols = [[] for _ in fs]
    catch = [_Catch(f) for f in fs]
    streak = [0] * len(fs)
    family = None
    for c in rows:
        if c["family"] != family:
            family, streak = c["family"], [0] * len(fs)
            print(f"\n  {family}", file=out, flush=True)
        cells = []
        lim, gu = _limits(c, time_limit, puzzle_time, give_up)
        for j, f in enumerate(catch):
            if gu and streak[j] >= gu:
                cell = check_cell(f, c["n"], QUICK_TRY)
                if cell[0] == "slow":
                    cell = ("skip", "skipped", cell[2], None, None)
                else:
                    streak[j] = 0
            else:
                cell = check_cell(f, c["n"], lim)
                streak[j] = streak[j] + 1 if cell[0] == "slow" else 0
            status, text, sec, _, x = cell
            err = f.error if status == "error" else None
            cols[j].append((c["id"], status, text, sec, err))
            cells.append(f"{MARK[status]} {text}")
        label = c["label"] or short(c["n"])
        print("  ".join([str(c["id"]).rjust(3), label[:34].ljust(34)]
                        + [x.rjust(max(len(n), 18))
                           for x, n in zip(cells, names)]),
              file=out, flush=True)
    print(file=out)
    for nm, e in _errors(names, cols):
        print(f"  first error from {nm}: {e}", file=out)
    return cols


def _report(names, rows, cols, time_limit, give_up, markdown, out):
    """Summary by family, then the cases where something went wrong, then
    every case. Markdown for the GitHub Action, plain text otherwise."""
    q = (lambda s: f"`{s}`") if markdown else (lambda s: s)
    head, srows = _family_summary(names, rows, cols)

    def table(h, rs, right=0):
        if markdown:
            print("| " + " | ".join(h) + " |", file=out)
            print("|" + "|".join("---:" if k < right else "---"
                                 for k in range(len(h))) + "|", file=out)
            for r in rs:
                print("| " + " | ".join(r) + " |", file=out)
        else:
            w = [max(len(x[k]) for x in [h] + rs) for k in range(len(h))]
            for r in [h] + rs:
                print("  " + "  ".join(x.ljust(wk) for x, wk in zip(r, w)),
                      file=out)

    print("### By family: how many it factored, and the biggest n\n"
          if markdown else "By family", file=out)
    table(head, [[q(r[0])] + r[1:] for r in srows])
    errs = _errors(names, cols)
    if errs:
        print("\n**First error from each function that raised one** (the "
              "profiler calls `f(n)` with one int):\n" if markdown else
              "\nFirst errors:", file=out)
        for nm, e in errs:
            print(f"- `{nm}`: `{e}`" if markdown else f"  {nm}: {e}", file=out)
    h = DESCRIBE_HEAD + [q(n) for n in names]
    allrows = [_describe(c) + [f"{MARK[col[k][1]]} {col[k][2]}" for col in cols]
               for k, c in enumerate(rows)]
    bad = [r for k, r in enumerate(allrows)
           if any(col[k][1] in ("wrong", "error") for col in cols)]
    if markdown:
        print("\n✓ factored, with its time · stopped at the time limit "
              "or skipped – returned None ✗ wrong answer or error\n",
              file=out)
        if any(col[k][1] == "skip" for col in cols for k in range(len(rows))):
            print(f"Inside a family, a function that ran out of time on "
                  f"{give_up} cases in a row gets only a {QUICK_TRY:g} s try "
                  "on the rest; \"skipped\" means that try ran out too. For "
                  "the full run: Actions tab, Factoring profile, Run "
                  "workflow, tick full.\n", file=out)
    if bad and len(bad) <= len(allrows) // 2:
        print(f"\n### Wrong answers and errors ({len(bad)} cases)\n"
              if markdown else f"\nWrong answers and errors ({len(bad)}):",
              file=out)
        table(h, bad, right=1)
    print("\n### Every case\n" if markdown else "\nEvery case", file=out)
    table(h, allrows, right=1)


_CSS = """<style>
.fp{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:13px;margin:10px 0}
.fp table{border-collapse:collapse;margin:6px 0 14px}
.fp th,.fp td{padding:3px 10px;text-align:right;white-space:nowrap}
.fp th{border-bottom:2px solid rgba(128,128,128,.5)}
.fp tr:nth-child(even) td{background:rgba(128,128,128,.06)}
.fp td.ok{color:#1a7f37}.fp td.wrong,.fp td.error{background:rgba(220,40,40,.16)!important;
  color:#c62828;font-weight:600}
.fp td.slow,.fp td.skip,.fp td.none{color:rgba(128,128,128,.85)}
.fp tr.fam td{font-weight:600;text-align:left;border-top:1px solid rgba(128,128,128,.4)}
.fp td.l{text-align:left}
.fp .cap{font-weight:600;margin-top:8px}
</style>"""


def _show_html(names, rows, cols, time_limit):
    """The results as colored tables, under the printed lines."""
    try:
        from IPython import get_ipython
        from IPython.display import HTML, display
        if get_ipython() is None:
            return
    except ImportError:
        return
    import html
    e = lambda x: html.escape(str(x))
    head, srows = _family_summary(names, rows, cols)
    h = [_CSS, '<div class="fp"><div class="cap">By family</div><table><tr>']
    h += [f"<th>{e(x)}</th>" for x in head] + ["</tr>"]
    for r in srows:
        h.append("<tr>" + "".join(f"<td>{e(x)}</td>" for x in r) + "</tr>")
    h.append(f'</table><div class="cap">Every case (✓ factored, ✗ wrong, '
             f'– no factor, · over {time_limit:g} s or skipped; hover n to '
             f'see all of it)</div><table><tr>')
    h += [f"<th>{e(x)}</th>" for x in ["#", "case", "bits", "n", *names]]
    h.append("</tr>")
    family = None
    for k, c in enumerate(rows):
        if c["family"] != family:
            family = c["family"]
            h.append(f'<tr class="fam"><td colspan="{4 + len(names)}">'
                     f'{e(family)}</td></tr>')
        cells = "".join(f'<td class="{col[k][1]}">{e(MARK[col[k][1]])} '
                        f'{e(col[k][2])}</td>' for col in cols)
        h.append(f'<tr><td>{c["id"]}</td><td class="l">{e(c["label"])}</td>'
                 f'<td>{c["n"].bit_length()}</td>'
                 f'<td title="{c["n"]}">{e(short(c["n"]))}</td>{cells}</tr>')
    h.append("</table></div>")
    display(HTML("".join(h)))


def line_profile(f, n, extra=(), markdown=False, out=None, time_limit=30.0):
    """Hit counts, line by line, for one call f(n), any n you like:
        line_profile(factor_rho, 8051)
    Also profiles every function defined next to f (helpers) and the cryspy
    number theory functions; shows only lines that ran."""
    out = out or sys.stdout
    try:
        from line_profiler import LineProfiler
    except ImportError:
        print("line_profile needs line_profiler: run !pip install -q "
              "line_profiler first.", file=out)
        return
    import cryspy.number_theory as nt
    f = getattr(f, "__wrapped__", f)
    mod = sys.modules.get(f.__module__)
    funcs = [f] + [m for _, m in inspect.getmembers(mod, inspect.isfunction)
                   if m.__module__ == f.__module__ and m is not f]
    funcs += [m for _, m in inspect.getmembers(nt, inspect.isfunction)
              if m.__module__ == nt.__name__] + list(extra)
    funcs = list(dict.fromkeys(funcs))
    lp = LineProfiler()
    for m in funcs:
        lp.add_function(m)
    status, x, seconds = run(lp(f), (n,), time_limit)
    said = f" = {short(x)}" if status == "ok" else f": {status}"
    title = (f"{f.__name__}({short(n)}){said}   [{n.bit_length()} bits, "
             f"{fmt_time(seconds)} with the profiler on]")
    print(f"\n<details><summary><b>{title}</b></summary>\n" if markdown
          else f"\n{title}", file=out)
    stats = lp.get_stats()
    blocks = []
    for m in funcs:
        code = m.__code__
        key = next((k for k in stats.timings
                    if k[1] == code.co_firstlineno and k[2] == code.co_name), None)
        lines = {ln: (hits, t) for ln, hits, t in stats.timings.get(key, [])}
        if lines:
            blocks.append((m, lines, sum(t for _, t in lines.values()) or 1))
    top = max((ft for m, _, ft in blocks if m is f), default=1)
    if markdown:
        print("```", file=out)
    for m, lines, ftime in blocks:
        if m.__module__ != f.__module__ and ftime < 0.05 * top:
            continue          # a cryspy helper that cost next to nothing
        src, start = inspect.getsourcelines(m)
        print(f"{'hits':>12} {'%':>4}  {m.__module__}.{m.__name__}", file=out)
        for k, s in enumerate(src):
            ln = start + k
            if ln in lines:
                hits, t = lines[ln]
                print(f"{hits:>12,} {100 * t / ftime:>4.0f}  {s.rstrip()}",
                      file=out)
            elif s.strip().startswith(("def ", "else")):
                print(f"{'':>12} {'':>4}  {s.rstrip()}", file=out)
        print(file=out)
    if markdown:
        print("```\n</details>", file=out)


def load_file(path):
    """Imports the file at path; returns it and its functions whose names
    start with factor, in file order."""
    spec = importlib.util.spec_from_file_location(
        os.path.splitext(os.path.basename(path))[0], path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    import contextlib
    with contextlib.redirect_stdout(sys.stderr):   # prints in the file
        spec.loader.exec_module(mod)               # stay out of the report
    fs = [m for n, m in inspect.getmembers(mod, inspect.isfunction)
          if n.startswith("factor") and m.__module__ == mod.__name__]
    return mod, sorted(fs, key=lambda m: m.__code__.co_firstlineno)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--time-limit", type=float, default=2.0)
    ap.add_argument("--give-up", type=int, default=3,
                    help="skip the rest of a family after this many "
                         "time-outs in a row; 0 runs everything")
    ap.add_argument("--puzzle-time", type=float, default=10.0,
                    help="time limit for each of the six puzzles")
    ap.add_argument("--markdown", action="store_true")
    ap.add_argument("--no-lines", action="store_true")
    a = ap.parse_args()
    if os.path.dirname(os.path.abspath(a.file)) not in sys.path:
        sys.path.insert(0, os.path.dirname(os.path.abspath(a.file)))
    mod, fs = load_file(a.file)
    md = a.markdown
    if not fs:
        print(f"No functions yet: this tests every function in "
              f"`{os.path.basename(a.file)}` whose name starts with `factor`.")
        sys.exit(0)
    if md:
        print(f"## Factoring profile: `{os.path.basename(a.file)}`\n")
        print(f"Functions found: {', '.join(f'`{f.__name__}`' for f in fs)}. "
              f"Each call is `f(n)` and is stopped after {a.time_limit:g} s"
              + (f" ({a.puzzle_time:g} s on the puzzles). " if a.puzzle_time
                 else ". ") +
              f"{len(CASES)} cases in {len(FAMILIES)} families.\n")
    t0 = time.time()
    cols = test_factor(*fs, time_limit=a.time_limit, markdown=md, out=sys.stdout,
                       parallel=True, give_up=a.give_up or None,
                       puzzle_time=a.puzzle_time)
    if not a.no_lines:
        print("\n### Line by line (click to open)\n" if md else "\nLine by line")
        print("Each function once, on the case it took longest to factor "
              "in under "
              f"{a.time_limit / 10:g} s. Hits are exact and the same on every "
              "computer; % is the share of that function's own time.\n"
              if md else "", file=sys.stdout)
        byid = {c["id"]: c for c in CASES}
        for f, col in zip(fs, cols):
            quick = [(sec, i) for i, s, t, sec, e in col
                     if s == "ok" and sec < a.time_limit / 10]
            if quick:
                line_profile(f, byid[max(quick)[1]]["n"], markdown=md)
    print(f"\n_Total {time.time() - t0:.0f} s._" if md
          else f"\nTotal {time.time() - t0:.0f} s")
