"""Write line_profiles.md and biggest.md (Markdown pages for GitHub) from overnight/.
The charts are drawn in results.ipynb."""
import json
import os
from collections import defaultdict

from sizes import bits

HERE = os.path.dirname(os.path.abspath(__file__))
def load(name):
    return [json.loads(l) for l in open(os.path.join(HERE, "overnight", name))]


def short(fn):
    return fn.split(".")[-1]


def fmt(s):
    if s < 1:
        return f"{s * 1000:.0f} ms" if s >= 0.001 else "under 1 ms"
    return f"{s:.1f} s" if s < 60 else f"{s / 60:.1f} min"


def _profile_section(title, call, rest):
    """One line profile as Markdown: a heading, the result line, the table."""
    import re
    rest = rest.strip("\n")
    first, body = rest.split("\n", 1)
    m = re.search(r"\[(?:p )?(\d+) bits, (.*?) with the profiler on\]", first)
    result = re.sub(r" \(\d+ digits\)", "", first.split("   [")[0])
    verdict = ("ran out of time" if result.endswith(": slow") else
               "raised an error" if ": error" in result else
               "gave up (returned None)" if result.endswith("= None") else "solved")
    return (f"### {title}: {m.group(1)}-bit input, {verdict}\n\nAfter {m.group(2)} "
            f"(with the profiler on).\n\n`{result}`\n\n```text\n{body}\n```\n")


def line_profiles():
    """Line profiles as a Markdown page GitHub can show."""
    parts = ["# Line profiles\n",
             "Each table is one call, with the function's code and, for every line, how many "
             "times it ran and its share of that function's time. Made with the profilers' own "
             "`line_profile` helper. A run that hits its time limit still shows where its time "
             "went.\n",
             "## Big inputs: where each algorithm works, and where it gives out\n"]
    big = os.path.join(HERE, "overnight", "big")
    try:
        from big_profiles import jobs
        names = [j[0] for j in jobs()]
    except Exception:
        names = sorted(f[:-4] for f in os.listdir(big))
    for name in names:
        path = os.path.join(big, name + ".txt")
        if os.path.exists(path):
            title, call, rest = open(path).read().split("\n", 2)
            parts.append(_profile_section(f"`{call.split('.')[-1]}`", call, rest))
    parts.append("## Mid-size inputs (overnight run)\n")
    text = open(os.path.join(HERE, "overnight", "C_line_profiles.txt")).read()
    for block in text.split("=" * 78):
        block = block.strip("\n")
        if block:
            call, rest = block.split("\n", 1)
            parts.append(_profile_section(f"`{call.split('(')[0].split('.')[-1]}`", call, rest))
    open(os.path.join(HERE, "line_profiles.md"), "w").write("\n".join(parts))


def biggest():
    """Markdown table: the biggest input each function solved, in bits."""
    best = defaultdict(dict)

    def upd(fn, cat, b, s, where):
        cur = best[fn].get(cat)
        if cur is None or b > cur[0] or (b == cur[0] and s < cur[1]):
            best[fn][cat] = (b, s, where)
    for r in load("A.jsonl"):
        fam_general = r["family"] in ("balanced", "safe primes")
        for c in r["cells"]:
            general = fam_general or c["label"].startswith("safe prime")
            if c["status"] == "ok":
                upd(r["fn"], "general" if general else "shaped", c["bits"], c["seconds"],
                    "" if general else f'{r["family"]}: {c["label"]}')
    for ph in "BDE":
        for r in load(ph + ".jsonl"):
            if r["status"] == "ok":
                upd(r["fn"], "general", bits(r["fn"], ph, r["size"]), r["seconds"], "")
    order = ["number_theory.factor", "number_theory.factor_diff_squares",
             "factoring.factor_lehmer_sieve", "number_theory.factor_rho",
             "factoring.factor_p_minus_1", "factoring.factor_dixon",
             "factoring.factor_dixon_near_sqrt", "factoring.factor_quadratic_sieve",
             "dlog.dlog_slow", "dlog.dlog_split", "dlog.dlog_window",
             "dlog.dlog_pohlig_hellman_recursive", "dlog.dlog_pohlig_hellman_iterative",
             "dlog.dlog_rho", "dlog.dlog_index_calculus"]
    rows = ["| function | biggest general input solved | biggest special-shape input solved |",
            "|---|---|---|"]
    for fn in order:
        g = best[fn].get("general")
        s = best[fn].get("shaped")
        gs = f"**{g[0]} bits** in {fmt(g[1])}" if g else ""
        ss = f"{s[0]} bits in {fmt(s[1])} ({s[2]})" if s and (not g or s[0] > g[0]) else "no bigger"
        rows.append(f"| `{short(fn)}` | {gs} | {ss} |")
    open(os.path.join(HERE, "biggest.md"), "w").write("\n".join(rows) + "\n")


if __name__ == "__main__":
    line_profiles()
    biggest()
    print("wrote line_profiles.md and biggest.md")
