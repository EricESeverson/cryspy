"""Build results.html from overnight/*.jsonl and overnight/C_line_profiles.txt."""
import html
import json
import math
import os
import statistics as st
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "overnight")
esc = html.escape

OLD = {"number_theory.factor", "number_theory.factor_rho",
       "number_theory.factor_diff_squares", "number_theory.factorize",
       "dlog.dlog_slow", "dlog.dlog_window", "dlog.dlog_split"}
FACTOR_FNS = ["number_theory.factor", "number_theory.factor_rho",
              "number_theory.factor_diff_squares", "number_theory.factorize",
              "factoring.factor_p_minus_1", "factoring.factor_lehmer_sieve",
              "factoring.factor_dixon", "factoring.factor_dixon_near_sqrt",
              "factoring.factor_quadratic_sieve"]
DLOG_FNS = ["dlog.dlog_slow", "dlog.dlog_window", "dlog.dlog_split",
            "dlog.dlog_pohlig_hellman_recursive",
            "dlog.dlog_pohlig_hellman_iterative", "dlog.dlog_rho",
            "dlog.dlog_index_calculus"]
SHORT = {"dlog_pohlig_hellman_recursive": "PH recursive",
         "dlog_pohlig_hellman_iterative": "PH iterative",
         "factor_diff_squares": "diff squares",
         "factor_lehmer_sieve": "Lehmer sieve",
         "factor_dixon_near_sqrt": "Dixon near sqrt",
         "factor_quadratic_sieve": "quadratic sieve",
         "factor_p_minus_1": "p - 1", "factor_rho": "rho", "factor": "trial div",
         "factorize": "factorize", "factor_dixon": "Dixon random x",
         "dlog_slow": "slow", "dlog_window": "window", "dlog_split": "split",
         "dlog_rho": "rho", "dlog_index_calculus": "index calculus"}
RAMP = ["#86b6ef", "#3987e5", "#256abf", "#184f95", "#0d366b"]


def load(name):
    p = os.path.join(OUT, name)
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []


def short(fn):
    return SHORT.get(fn.split(".")[-1], fn.split(".")[-1])


def fmt(s):
    if s is None:
        return ""
    if s < 0.001:
        return "&lt; 1 ms"
    if s < 1:
        return f"{s * 1000:.0f} ms"
    if s < 100:
        return f"{s:.1f} s"
    return f"{s / 60:.1f} min"


def cell(c):
    s = c["status"]
    if s == "ok":
        return f'<td class="ok">{fmt(c["seconds"])}</td>'
    if s == "none":
        return '<td class="ok" title="returned None">None</td>'
    if s == "slow":
        return f'<td class="slow">&gt; {c.get("cap", "")} s</td>'
    if s == "skip":
        return '<td class="skip" title="5 s try after two caps in a row; also over">skipped</td>'
    if s == "hung":
        return '<td class="skip" title="family killed by the hard limit">killed</td>'
    err = (c.get("error") or s).replace("raised ", "")
    return f'<td class="err" title="{esc(err)}">{esc(err.split(":")[0])}</td>'


# ------------------------------------------------------------------ A

def section_A():
    rows = load("A.jsonl")
    by = {(r["kind"], r["family"], r["fn"]): r["cells"] for r in rows}
    parts = []
    for kind, fns, title in (("dlog", DLOG_FNS, "Discrete log"),
                             ("factor", FACTOR_FNS, "Factoring")):
        fams = list(dict.fromkeys(r["family"] for r in rows if r["kind"] == kind))
        parts.append(f"<h3>{title}: every profiler case, every function</h3>")
        for fam in fams:
            cases = by.get((kind, fam, fns[0]), [])
            head = "".join(f'<th class="{"old" if f in OLD else "new"}">{esc(short(f))}</th>'
                           for f in fns)
            body = []
            for i, c in enumerate(cases):
                tds = []
                for f in fns:
                    cs = by.get((kind, fam, f))
                    tds.append(cell(cs[i]) if cs and i < len(cs) else "<td></td>")
                body.append(f'<tr><th class="case">{esc(c["label"])}</th>{"".join(tds)}</tr>')
            parts.append(f'<details><summary>{esc(fam)} ({len(cases)} cases)</summary>'
                         f'<table class="grid"><tr><th></th>{head}</tr>{"".join(body)}</table></details>')
    return "\n".join(parts)


def solved_counts():
    rows = load("A.jsonl")
    out = []
    for kind, fns in (("dlog", DLOG_FNS), ("factor", FACTOR_FNS)):
        cnt = defaultdict(int)
        tot = defaultdict(int)
        for r in rows:
            if r["kind"] == kind:
                for c in r["cells"]:
                    tot[r["fn"]] += 1
                    cnt[r["fn"]] += c["status"] in ("ok", "none")
        out.append((kind, [(f, cnt[f], tot[f]) for f in fns]))
    return out


def section_counts():
    parts = []
    for kind, rows in solved_counts():
        mx = max(t for _, _, t in rows) or 1
        bars = []
        for f, k, t in rows:
            w = 100 * k / mx
            tag = "on main" if f in OLD else "new in PR"
            bars.append(f'<div class="bar"><span class="lab">{esc(short(f))} '
                        f'<small>{tag}</small></span><span class="track">'
                        f'<span class="fill {"o" if f in OLD else "n"}" style="width:{w:.1f}%"></span>'
                        f'</span><span class="num">{k} / {t}</span></div>')
        title = "Discrete log" if kind == "dlog" else "Factoring"
        parts.append(f"<div><h4>{title}: profiler cases solved inside the cap</h4>{''.join(bars)}</div>")
    return '<div class="two">' + "".join(parts) + "</div>"


# ------------------------------------------------------------------ B

def sweep_chart(title, series, cap, note=""):
    """series: list of (label, [(c, seconds or None)]). Log y."""
    W, H, L, R, T, Bm = 360, 230, 46, 14, 10, 34
    ylo, yhi = -2, math.log10(cap)
    xs = lambda c: L + (c - 0.3) / 0.7 * (W - L - R)
    ys = lambda s: T + (yhi - math.log10(max(s, 0.01))) / (yhi - ylo) * (H - T - Bm)
    g = []
    for e in range(-2, int(yhi) + 1):
        y = ys(10 ** e)
        lab = {-2: "10 ms", -1: "0.1 s", 0: "1 s", 1: "10 s", 2: "100 s", 3: "1000 s"}[e]
        g.append(f'<line x1="{L}" x2="{W - R}" y1="{y:.1f}" y2="{y:.1f}" class="gl"/>'
                 f'<text x="{L - 6}" y="{y + 4:.1f}" class="ax" text-anchor="end">{lab}</text>')
    y = ys(cap)
    g.append(f'<line x1="{L}" x2="{W - R}" y1="{y:.1f}" y2="{y:.1f}" class="cap"/>'
             f'<text x="{W - R}" y="{y + 24:.1f}" class="ax" text-anchor="end">cap {cap:.0f} s</text>')
    for c in (0.3, 0.4, 0.5, 0.6, 0.7, 0.85, 1.0):
        x = xs(c)
        g.append(f'<text x="{x:.1f}" y="{H - Bm + 16}" class="ax" text-anchor="middle">{c:g}</text>')
    x5 = xs(0.5)
    g.append(f'<line x1="{x5:.1f}" x2="{x5:.1f}" y1="{T}" y2="{H - Bm}" class="half"/>')
    g.append(f'<text x="{(L + W - R) / 2}" y="{H - 4}" class="ax" text-anchor="middle">c, with B = L(n)^c</text>')
    legend = []
    for k, (lab, pts) in enumerate(series):
        col = RAMP[k + (len(RAMP) - len(series))]
        ok = [(c, s) for c, s in pts if s is not None]
        if len(ok) > 1:
            d = " ".join(f"{'M' if i == 0 else 'L'}{xs(c):.1f},{ys(s):.1f}" for i, (c, s) in enumerate(ok))
            g.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="2"/>')
        for c, s in pts:
            if s is None:
                g.append(f'<g><title>{esc(lab)}, c = {c:g}: over the cap</title>'
                         f'<text x="{xs(c):.1f}" y="{ys(cap) + 12:.1f}" text-anchor="middle" '
                         f'fill="{col}" class="x">&#215;</text></g>')
            else:
                g.append(f'<circle cx="{xs(c):.1f}" cy="{ys(s):.1f}" r="4" fill="{col}" class="pt">'
                         f'<title>{esc(lab)}, c = {c:g}: {s:.2f} s</title></circle>')
        legend.append(f'<span class="lg"><i style="background:{col}"></i>{esc(lab)}</span>')
    return (f'<figure><figcaption>{esc(title)}</figcaption><div class="legend">{"".join(legend)}</div>'
            f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}">{"".join(g)}</svg>'
            f'{f"<p class=note>{note}</p>" if note else ""}</figure>')


def section_B():
    rows = load("B.jsonl")
    g = defaultdict(lambda: defaultdict(list))
    Bval = {}
    for r in rows:
        g[r["fn"]][r["size"]].append((r["c"], r["seconds"] if r["status"] == "ok" else None))
        Bval[(r["fn"], r["size"], r["c"])] = r["B"]
    figs, tables = [], []
    order = ["factoring.factor_dixon", "factoring.factor_dixon_near_sqrt",
             "factoring.factor_quadratic_sieve", "dlog.dlog_index_calculus"]
    for fn in order:
        unit = "bits" if fn.startswith("dlog") else "digits"
        series = []
        for size in sorted(g[fn]):
            byc = defaultdict(list)
            for c, s in g[fn][size]:
                byc[c].append(s)
            pts = []
            for c in sorted(byc):
                okv = [s for s in byc[c] if s is not None]
                pts.append((c, st.mean(okv) if len(okv) == len(byc[c]) else None))
            series.append((f"{size} {unit}", pts))
        note = ("Two trials per point (mean shown); &#215; = a trial hit the cap."
                if fn.startswith("dlog") else
                "Factor base is primes up to max(B, 500), so small-n points left of c = 0.5 mostly share B = 500.")
        figs.append(sweep_chart(short(fn), series, 600, note))
        cs = sorted({c for _, pts in series for c, _ in pts})
        head = "".join(f"<th>{c:g}</th>" for c in cs)
        body = []
        for (lab, pts), size in zip(series, sorted(g[fn])):
            d = dict(pts)
            tds = "".join(
                f'<td class="{"ok" if d.get(c) is not None else "slow"}">'
                f'{fmt(d[c]) if d.get(c) is not None else "over cap"}'
                f'<br><small>B = {Bval.get((fn, size, c), "")}</small></td>' for c in cs)
            body.append(f'<tr><th class="case">{esc(lab)}</th>{tds}</tr>')
        tables.append(f'<details><summary>{esc(short(fn))}: table</summary>'
                      f'<table class="grid"><tr><th>c</th>{head}</tr>{"".join(body)}</table></details>')
    return '<div class="figs">' + "".join(figs) + "</div>" + "".join(tables)


# ------------------------------------------------------------------ D, E

def section_DE():
    D = load("D.jsonl")
    g = defaultdict(list)
    for r in D:
        if r["status"] == "ok":
            g[(r["fn"], r["size"])].append(r["seconds"])
    rows = []
    for (fn, size), v in sorted(g.items()):
        unit = "bits" if fn.startswith("dlog") else "digits"
        rows.append(f'<tr><th class="case">{esc(short(fn))} ({"dlog" if fn.startswith("dlog") else "factor"})</th>'
                    f'<td>{size} {unit}</td><td>{len(v)}</td><td>{fmt(min(v))}</td>'
                    f'<td>{fmt(st.median(v))}</td><td>{fmt(max(v))}</td>'
                    f'<td>{max(v) / min(v):.1f}x</td></tr>')
    d_html = ('<table class="grid"><tr><th>function</th><th>size</th><th>runs</th><th>fastest</th>'
              '<th>median</th><th>slowest</th><th>spread</th></tr>' + "".join(rows) + "</table>")
    E = load("E.jsonl")
    g = defaultdict(list)
    for r in E:
        g[r["fn"]].append(r)
    rows = []
    for fn, rs in g.items():
        unit = "bits" if fn.startswith("dlog") else "digits"
        tds = "".join(f'<td class="{"ok" if r["status"] == "ok" else "slow"}">{r["size"]} {unit}<br>'
                      f'{fmt(r["seconds"]) if r["status"] == "ok" else "over 20 min"}</td>'
                      for r in sorted(rs, key=lambda r: r["size"]))
        rows.append(f'<tr><th class="case">{esc(short(fn))} ({"dlog" if fn.startswith("dlog") else "factor"})</th>{tds}</tr>')
    e_html = '<table class="grid">' + "".join(rows) + "</table>"
    return d_html, e_html


def section_C():
    p = os.path.join(OUT, "C_line_profiles.txt")
    if not os.path.exists(p):
        return ""
    text = open(p).read()
    blocks = [b.strip("\n") for b in text.split("=" * 78) if b.strip()]
    out = []
    for b in blocks:
        first = b.splitlines()[0]
        fn = first.split("(")[0]
        out.append(f'<details><summary>{esc(short(fn))} <small>{esc(fn)}</small></summary>'
                   f'<pre>{esc(b)}</pre></details>')
    return "".join(out)


CSS = """
:root{--bg:#fcfcfb;--ink:#0b0b0b;--ink2:#52514e;--mut:#8a8984;--gl:#e1e0d9;--ax:#c3c2b7;
--card:#f4f3ef;--err:#b42318;--o:#8a8984;--n:#2a78d6}
@media (prefers-color-scheme:dark){:root{--bg:#1a1a19;--ink:#f0efec;--ink2:#c3c2b7;--mut:#8f8e87;
--gl:#2c2c2a;--ax:#383835;--card:#232322;--err:#e66767;--o:#8f8e87;--n:#3987e5}}
body{background:var(--bg);color:var(--ink);font:16px/1.5 -apple-system,system-ui,sans-serif;
max-width:1180px;margin:0 auto;padding:28px 24px 80px}
h1{font-size:26px;margin:0 0 4px}h2{font-size:21px;margin:40px 0 8px;border-top:1px solid var(--gl);padding-top:22px}
h3{font-size:17px;margin:22px 0 6px}h4{font-size:15px;margin:10px 0 8px;color:var(--ink2)}
.sub{color:var(--ink2);margin:0 0 18px}.note{color:var(--ink2);font-size:13px;margin:4px 0}
small{color:var(--mut)}
table.grid{border-collapse:collapse;font-size:13px;margin:8px 0 14px;font-variant-numeric:tabular-nums}
.grid th,.grid td{border-bottom:1px solid var(--gl);padding:4px 8px;text-align:right;vertical-align:top}
.grid th{font-weight:600;color:var(--ink2)}.grid th.case{text-align:left;font-weight:400;color:var(--ink);max-width:330px}
.grid th.new{color:var(--n)}td.slow,td.skip{color:var(--mut)}td.err{color:var(--err)}
details{margin:6px 0}summary{cursor:pointer;color:var(--ink2)}
pre{background:var(--card);padding:12px;border-radius:8px;overflow-x:auto;font-size:12px;line-height:1.35}
.two{display:grid;grid-template-columns:1fr 1fr;gap:28px}
.bar{display:grid;grid-template-columns:190px 1fr 64px;align-items:center;gap:8px;margin:5px 0;font-size:14px}
.bar small{display:block;font-size:11px;line-height:1}.track{height:10px;background:var(--gl);border-radius:5px;overflow:hidden}
.fill{display:block;height:100%;border-radius:5px}.fill.o{background:var(--o)}.fill.n{background:var(--n)}
.num{text-align:right;font-variant-numeric:tabular-nums;color:var(--ink2)}
.figs{display:grid;grid-template-columns:repeat(auto-fill,minmax(370px,1fr));gap:18px}
figure{margin:0;background:var(--card);border-radius:10px;padding:12px}figcaption{font-weight:600;margin-bottom:4px}
.legend{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:12px;color:var(--ink2);margin-bottom:4px}
.lg i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:4px;vertical-align:-1px}
svg .gl{stroke:var(--gl);stroke-width:1}svg .cap{stroke:var(--ax);stroke-dasharray:4 3}
svg .half{stroke:var(--ax);stroke-width:1}svg .ax{fill:var(--mut);font-size:11px}
svg .pt{stroke:var(--card);stroke-width:2}svg .pt:hover{r:6}svg .x{font-size:15px;font-weight:700}
ul.find li{margin:4px 0}.card{background:var(--card);border-radius:10px;padding:12px 18px}
"""


def main():
    d_html, e_html = section_DE()
    body = f"""
<h1>Dlog and factoring: overnight results</h1>
<p class="sub">One run of the class versions of every dlog and factoring algorithm,
Dec 9 to 10 2026, on one laptop. Built by <code>build_results.py</code> from the files in
<code>overnight/</code>. Every number is one run unless it says otherwise. Hover a chart
point for its value.</p>

<h2>Profiler cases solved</h2>
<p class="note">Grey: functions already on main. Blue: new in this PR. "Solved" means a right answer inside the 60 s cap (10 min for the 2.2.A puzzles).</p>
{section_counts()}

<h2>B sweeps: time against c, with B = L(n)^c</h2>
<p class="note">Same n (or p) for every c, so each line is one number. The vertical line is c = 1/2, the board's choice.</p>
{section_B()}

<h2>Walls: biggest sizes, 20 min cap</h2>
{e_html}

<h2>Spread: 10 runs each of the random algorithms</h2>
<p class="note">Same input, different random seeds.</p>
{d_html}

<h2>Every profiler case</h2>
<p class="note">Click a family to open it. Blue headers are new in this PR. "skipped" = after two caps in a row a function gets only a 5 s try.</p>
{section_A()}

<h2>Line profiles</h2>
<p class="note">Made with the profilers' own line_profile helper: hits and share of time per line.</p>
{section_C()}
"""
    page = (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Dlog and factoring: overnight results</title><style>{CSS}</style></head>'
            f'<body>{body}</body></html>')
    with open(os.path.join(HERE, "results.html"), "w") as f:
        f.write(page)
    print("wrote results.html")


if __name__ == "__main__":
    main()
