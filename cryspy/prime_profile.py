"""Primality profiler (prototype, same shape as dlog_profile.py).

    is_prime(n) -> True or False

Every function runs on every case (no early stop). Row 0 is every n from
0 to 199 at once.

In Colab (after the usual cryspy setup cell):
    !pip install -q line_profiler
    from cryspy.prime_profile import test_primes, line_profile
    test_primes(is_prime, cp.is_prime)                  # built-in list of n
    test_primes(is_prime, cp.is_prime, numbers=[91, 561, 2**61 - 1])
    line_profile(is_prime, 2**61 - 1)

From the command line:
    python -m cryspy.prime_profile group1.py --markdown
which tests every function in that file whose name starts with "is_prime".
"""

import argparse
import importlib.util
import inspect
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))

from cryspy.profiling import run, short, _named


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

with open(os.path.join(HERE, "prime_cases.json")) as f:
    CASES = [(int(c["n"]), c["prime"]) for c in json.load(f)]
PRIMES_BELOW_200 = {n for n in range(2, 200)
                    if all(n % d for d in range(2, n))}


def _small(f, time_limit):
    """Row 0: every n from 0 to 199, one time limit for the whole row."""
    def all_small():
        """Every n below 200 where f gives the wrong answer."""
        return [n for n in range(200) if f(n) != (n in PRIMES_BELOW_200)]
    status, bad, seconds = run(all_small, (), time_limit)
    if status != "ok":
        return status, (bad if status == "error" else f"over {time_limit:g} s")
    if bad:
        return "wrong", f"wrong at n = {', '.join(map(str, bad[:4]))}" + (
            "..." if len(bad) > 4 else "")
    return "ok", fmt_time(seconds)


def check_cell(f, n, answer, time_limit):
    """Runs f(n) once: returns (status, text for the table, seconds)."""
    status, x, seconds = run(f, (n,), time_limit)
    if status == "slow":
        return "slow", f"over {time_limit:g} s", seconds
    if status == "error":
        return "error", x, seconds
    if x is answer or (type(x) is bool and x == answer):
        return "ok", fmt_time(seconds), seconds
    return "wrong", f"said {short(x)}", seconds


DESCRIBE_HEAD = ["bits", "n", "prime?"]
SUMMARY_BIGGEST = "biggest prime it got right"


def _describe(i):
    """The bits, n and prime? cells for case i (case 0 is every n below 200)."""
    if i == 0:
        return ["", "every n from 0 to 199", ""]
    n, answer = CASES[i - 1]
    return [str(n.bit_length()), short(n), "yes" if answer else "no"]


def _biggest(res):
    """The size of the biggest prime a function got right, as text."""
    bits = [CASES[i - 1][0].bit_length() for i, _, s in res
            if s == "ok" and i and CASES[i - 1][1]]
    return f"{max(bits)} bits" if bits else "none"


_FS = []


def _column(j, which, time_limit):
    """Runs function number j on the chosen cases: one table column."""
    f = _FS[j]
    col = []
    for i in which:
        if i == 0:
            col.append((0, 8, *_small(f, time_limit), 0.0))
            continue
        n, answer = CASES[i - 1]
        status, text, sec = check_cell(f, n, answer, time_limit)
        col.append((i, n.bit_length(), status, text, sec))
    return col


def _stream(fs, rows, time_limit, out, give_up):
    """rows: (i, n, answer); i = 0 is every n below 200, answer None = unknown.
    One row per case, printed as soon as every function has run on it.
    A function that runs out of time give_up times in a row skips the rest.
    With no known answer, a cell shows what the function said, and the row
    is flagged when the functions disagree."""
    names = [f.__name__ for f in fs]
    w = [3, 5, 34, 6] + [max(len(n), 18) for n in names]
    head = ["#", *DESCRIBE_HEAD] + names

    def show(cells, flag=""):
        """Prints one row of the live table."""
        print("  " + "  ".join(x.rjust(k) for x, k in zip(cells, w)) + flag,
              file=out, flush=True)

    show(head)
    mark = {"ok": "✓", "slow": "·", "skip": "·", "wrong": "✗", "error": "✗",
            "said": ""}
    cols = [[] for _ in fs]
    table = []
    streak = [0] * len(fs)
    for i, n, answer in rows:
        cells, said = [], set()
        for j, f in enumerate(fs):
            if streak[j] >= give_up:
                status, text, sec = "skip", "skipped", 0.0
            elif n is None:
                status, text = _small(f, time_limit)
                sec = 0.0
            elif answer is None:
                status, x, sec = run(f, (n,), time_limit)
                if status == "ok":
                    said.add(x)
                    status, text = "said", f"{short(x)} {fmt_time(sec)}"
                else:
                    text = f"over {time_limit:g} s" if status == "slow" else x
            else:
                status, text, sec = check_cell(f, n, answer, time_limit)
            streak[j] = streak[j] + 1 if status in ("slow", "skip") else 0
            bits = 8 if n is None else n.bit_length()
            cols[j].append((i, bits, status, text, sec))
            cells.append(f"{mark[status]} {text}".strip())
        desc = (_describe(0) if n is None else
                [str(n.bit_length()), short(n),
                 "?" if answer is None else "yes" if answer else "no"])
        show([str(i), *desc] + cells,
             "   <- they disagree" if len(said) > 1 else "")
        table.append((i, n, desc, [c[-1][2] for c in cols], cells, len(said) > 1))
    results = {n: [(i, b, s) for i, b, s, *_ in c] for n, c in zip(names, cols)}
    summary = []
    for nm in names:
        st = [s for _, _, s in results[nm]]
        summary.append([nm, st.count("ok"), st.count("wrong"), st.count("said"),
                        st.count("error"), st.count("slow") + st.count("skip"),
                        _biggest_known(results[nm], rows)])
    sh = ["function", "right", "wrong", "answered", "errors", "too slow",
          SUMMARY_BIGGEST]
    keep = [k for k in range(len(sh)) if k in (0, 1, 2, 5, 6)
            or any(r[k] for r in summary)]
    print("\n" + "  ".join(f"{sh[k]:>{18 if k == 0 else len(sh[k])}}"
                           for k in keep), file=out)
    for r in summary:
        print("  ".join(f"{str(r[k]):>{18 if k == 0 else len(sh[k])}}"
                        for k in keep), file=out, flush=True)
    if out is sys.stdout:
        _show_html(names, [sh[k] for k in keep],
                   [[r[k] for k in keep] for r in summary], table, time_limit)


def _biggest_known(res, rows):
    """Like _biggest, for rows whose answers are known."""
    known = {i: (n, a) for i, n, a in rows if n is not None}
    bits = [known[i][0].bit_length() for i, _, s in res
            if s == "ok" and known.get(i, (0, False))[1]]
    return f"{max(bits)} bits" if bits else "none"


_CSS = """<style>
.pp{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:13px;margin:10px 0}
.pp table{border-collapse:collapse;margin:6px 0 14px}
.pp th,.pp td{padding:3px 10px;text-align:right;white-space:nowrap}
.pp th{border-bottom:2px solid rgba(128,128,128,.5);position:sticky;top:0;
  background:var(--colab-primary-surface-color,#fff)}
.pp tr:nth-child(even) td{background:rgba(128,128,128,.06)}
.pp td.ok{color:#1a7f37}.pp td.wrong,.pp td.error{background:rgba(220,40,40,.16)!important;
  color:#c62828;font-weight:600}
.pp td.slow,.pp td.skip{color:rgba(128,128,128,.85)}
.pp tr.dis td{background:rgba(240,170,0,.18)!important}
.pp .cap{font-weight:600;margin-top:8px}
.pp .scroll{max-height:520px;overflow:auto;display:inline-block}
</style>"""


def _show_html(names, shead, srows, table, time_limit):
    """The same results as one colored table, under the printed lines."""
    try:
        from IPython import get_ipython
        from IPython.display import HTML, display
        if get_ipython() is None:
            return
    except ImportError:
        return
    import html
    e = lambda x: html.escape(str(x))
    h = [_CSS, '<div class="pp"><div class="cap">Summary</div><table><tr>']
    h += [f"<th>{e(x)}</th>" for x in shead] + ["</tr>"]
    for r in srows:
        h.append("<tr>" + "".join(f"<td>{e(x)}</td>" for x in r) + "</tr>")
    h.append(f'</table><div class="cap">Every case (✓ right, ✗ wrong, '
             f'· over {time_limit:g} s or skipped; hover a number to see all '
             f'of it)</div><div class="scroll"><table><tr>')
    h += [f"<th>{e(x)}</th>" for x in ["#", *DESCRIBE_HEAD, *names]] + ["</tr>"]
    for i, n, desc, sts, cells, dis in table:
        tip = f' title="{n}"' if n is not None else ""
        row = [f"<td>{i}</td>", f"<td>{e(desc[0])}</td>",
               f"<td{tip}>{e(desc[1])}</td>", f"<td>{e(desc[2])}</td>"]
        row += [f'<td class="{st}">{e(c)}</td>' for st, c in zip(sts, cells)]
        h.append(f'<tr{" class=dis" if dis else ""}>' + "".join(row) + "</tr>")
    h.append("</table></div></div>")
    display(HTML("".join(h)))


def test_primes(*fs, numbers=None, time_limit=1.0, cases=None,
                markdown=False, out=None, parallel=False, give_up=3):
    """Run every function on every case. Returns {name: [(i, bits,
    status), ...]}. parallel=True gives each function its own process.
    In a notebook (no markdown, no parallel) rows print as they finish, and
    a function that runs out of time give_up times in a row skips the rest.

    Your own numbers instead of the built-in list:
        test_primes(f, g, numbers=[91, 703, 1891])          # compare answers
        test_primes(f, g, numbers=[(561, False), (2**127 - 1, True)])
        test_primes(f, g, numbers=range(10**12, 10**12 + 50))"""
    out = out or sys.stdout
    fs = _named(fs)
    names = [f.__name__ for f in fs]
    which = list(cases or range(0, len(CASES) + 1))
    if numbers is not None:
        rows = [(k + 1, *(x if isinstance(x, tuple) else (x, None)))
                for k, x in enumerate(numbers)]
        _stream(fs, rows, time_limit, out, give_up)
        return
    if not markdown and not parallel:
        rows = [(i, None, None) if i == 0 else (i, *CASES[i - 1]) for i in which]
        _stream(fs, rows, time_limit, out, give_up)
        return
    _FS[:] = fs
    if parallel and len(fs) > 1:
        import multiprocessing as mp
        with mp.get_context("fork").Pool(len(fs)) as pool:
            cols = pool.starmap(_column, [(j, which, time_limit)
                                          for j in range(len(fs))])
    else:
        cols = [_column(j, which, time_limit) for j in range(len(fs))]
    mark = {"ok": "✓", "slow": "·", "wrong": "✗", "error": "✗"}
    results = {n: [(i, b, s) for i, b, s, *_ in c] for n, c in zip(names, cols)}

    def row(r):
        """The cells of row r: case number, description, one cell per function."""
        i = which[r]
        cells = [f"{mark[c[r][2]]} {c[r][3]}" for c in cols]
        return [str(i), *_describe(i)] + cells

    head = ["#", *DESCRIBE_HEAD] + [f"`{n}`" if markdown else n for n in names]
    rows = [row(r) for r in range(len(which))]
    trouble = [rw for r, rw in enumerate(rows)
               if any(c[r][2] != "ok" for c in cols)]

    def table(rs):
        """Prints rows rs as a markdown or plain text table."""
        if markdown:
            print("| " + " | ".join(head) + " |", file=out)
            print("|" + "---:|" * len(DESCRIBE_HEAD) + "---:|"
                  + "---|" * len(names), file=out)
            for rw in rs:
                print("| " + " | ".join(rw) + " |", file=out)
        else:
            w = [max(len(x[k]) for x in [head] + rs) for k in range(len(head))]
            for rw in [head] + rs:
                print("  " + "  ".join(x.rjust(wk) for x, wk in zip(rw, w)),
                      file=out)

    # summary first
    sh = ["function", "right", "wrong", "errors", f"over {time_limit:g} s",
          SUMMARY_BIGGEST]
    srows = []
    for n in names:
        st = [s for _, _, s in results[n]]
        srows.append([f"`{n}`" if markdown else n,
                      f"{st.count('ok')} of {len(st)}", str(st.count("wrong")),
                      str(st.count("error")), str(st.count("slow")),
                      _biggest(results[n])])
    if markdown:
        print("| " + " | ".join(sh) + " |\n|---|" + "---:|" * (len(sh) - 1),
              file=out)
        for rw in srows:
            print("| " + " | ".join(rw) + " |", file=out)
        print(f"\n### Where something went wrong ({len(trouble)} of "
              f"{len(rows)} cases)\n", file=out)
        print("✓ right, with its time · stopped at the time limit "
              "✗ wrong answer or error\n", file=out)
        table(trouble) if trouble else print("Nothing: every function "
                                             "was right every time.", file=out)
        print(f"\n<details><summary><b>All {len(rows)} cases</b></summary>\n",
              file=out)
        table(rows)
        print("\n</details>", file=out)
    else:
        for rw in srows:
            print("  " + "  ".join(rw), file=out)
        print(f"\nWhere something went wrong ({len(trouble)} of {len(rows)}):",
              file=out)
        table(trouble)
    return results, cols


def line_profile(f, n, extra=(), markdown=False, out=None,
                 time_limit=30.0):
    """Hit counts, line by line, for one call f(n), any n you like:
        line_profile(is_prime, 2**61 - 1)
    Also profiles every function defined next to f (helpers like modexp)
    and the cryspy number theory functions; shows only lines that ran."""
    from line_profiler import LineProfiler
    import cryspy.number_theory as nt
    out = out or sys.stdout
    mod = sys.modules.get(f.__module__)
    funcs = [f] + [m for _, m in inspect.getmembers(mod, inspect.isfunction)
                   if m.__module__ == f.__module__ and m is not f]
    funcs += [m for _, m in inspect.getmembers(nt, inspect.isfunction)
              if m.__module__ == nt.__name__] + list(extra)
    funcs = list(dict.fromkeys(funcs))       # each function once
    lp = LineProfiler()
    for m in funcs:
        lp.add_function(m)
    status, x, seconds = run(lp(f), (n,), time_limit)
    said = f" = {x}" if status == "ok" else f": {status}"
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
        if not lines:
            continue
        ftime = sum(t for _, t in lines.values()) or 1
        blocks.append((m, lines, ftime))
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


def load_group(path):
    """Imports the file at path; returns it and its functions whose names start with is_prime."""
    spec = importlib.util.spec_from_file_location(
        os.path.splitext(os.path.basename(path))[0], path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    import contextlib
    with contextlib.redirect_stdout(sys.stderr):   # prints in the group file
        spec.loader.exec_module(mod)               # stay out of the report
    return mod, [m for n, m in inspect.getmembers(mod, inspect.isfunction)
                 if n.startswith("is_prime") and m.__module__ == mod.__name__]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("group_file")
    ap.add_argument("--time-limit", type=float, default=1.0)
    ap.add_argument("--markdown", action="store_true")
    ap.add_argument("--no-lines", action="store_true")
    a = ap.parse_args()
    mod, fs = load_group(a.group_file)
    fs.sort(key=lambda m: m.__code__.co_firstlineno)   # file order
    md = a.markdown
    if not fs:
        print(f"No functions yet: this tests every function in "
              f"`{a.group_file}` whose name starts with `is_prime`.")
        sys.exit(0)
    if md:
        print(f"## Primality profile: `{os.path.basename(a.group_file)}`\n")
        print(f"Functions found: {', '.join(f'`{f.__name__}`' for f in fs)}. "
              f"Each call is stopped after {a.time_limit:g} s.\n")
    t0 = time.time()
    res, cols = test_primes(*fs, time_limit=a.time_limit, markdown=md,
                          parallel=True)
    if not a.no_lines:
        print("\n### Line by line (click to open)\n" if md else "\nLine by line")
        print("Each function once, on the biggest prime it got right in under "
              f"{a.time_limit / 10:g} s. Hits are exact and the same on every "
              "computer; % is the share of that function's own time.\n"
              if md else "")
        for f, col in zip(fs, cols):
            quick = [(b, i) for i, b, s, t, sec in col
                     if i and CASES[i - 1][1] and s == "ok"
                     and sec < a.time_limit / 10]
            if quick:
                line_profile(f, CASES[max(quick)[1] - 1][0], markdown=md)
    print(f"\n_Total {time.time() - t0:.0f} s._" if md
          else f"\nTotal {time.time() - t0:.0f} s")
