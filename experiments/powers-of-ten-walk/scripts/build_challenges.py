"""Rebuild cryspy's experiments/powers-of-ten-walk/challenges.json from every run so far.

Claude Opus 5.5, Dec 11 2026, at Eric's direction ("reflected in cryspy so we
know which are the current real open problems"). Reads the website's data files
in Visualizations/: the walk after PR #47 (data-after), the next-prime run to
10^100 (data-nextprime), and every stubborn-attack patch (patch-*.js), applied
the same way the page applies them. An entry is open only if cryspy really
tried it and failed:

- factor: a part still unsplit after the bounty pass, a stubborn attack, or
  phase 2 of the next-prime run (p - 1 of the next prime). Walk numbers past
  10^61 that only met trial division ("untried") are left out.
- discrete log: every solver gave up or was skipped, no stubborn solve.
- prove prime: the next prime after 10^d whose p - 1 is not fully factored.

    python3 build_challenges.py <cryspy checkout>
"""
import glob, json, pathlib, re, sys

VIS = pathlib.Path(__file__).resolve().parents[2] / "Visualizations"
OUT = pathlib.Path(sys.argv[1]) / "experiments" / "powers-of-ten-walk" / "challenges.json"


def load(name):
    s = (VIS / f"powers-of-ten-walk-data-{name}.js").read_text()
    return json.loads(s[s.index("push(") + 5:s.rindex(")")])


A, N = load("after"), load("nextprime")
patches = []
for f in sorted(glob.glob(str(VIS / "powers-of-ten-walk-patch-*.js"))):
    if f.endswith("patch-overnight.js"):   # build_web.py's merge of the per-number files
        continue
    patches += [json.loads(m) for m in re.findall(r"push\((.*)\);", pathlib.Path(f).read_text())]


def apply(S):
    for P in patches:
        w = S["walks"].get(str(P["d"]))
        if not w:
            continue
        if P.get("kind") == "factor":
            r = next((r for r in w["rows"] if r.get("k") == P["k"]), None)
            if r and P["status"] == "solved" and P["c"] in (r.get("unresolved") or []):
                fac = {q: e for q, e in r.get("factors") or []}
                for q, e in P["primes"].items():
                    fac[q] = fac.get(q, 0) + e
                r["factors"] = sorted(fac.items(), key=lambda t: int(t[0]))
                r["unresolved"] = [u for u in r["unresolved"] if u != P["c"]]
        elif P["status"] == "solved":
            w["x"] = P["x"]


apply(A)
apply(N)
H = A.get("h", 67)
ch = {}


def from_k(d, k):
    return f"10^{d}" if k == 0 else f"10^{d} + {k}"


def add_factor(n, d, k):
    ch.setdefault(("factor", n), {"kind": "factor", "n": n, "digits": len(n), "from": from_k(d, k),
                                  "check": "give a nontrivial factor of n"})


for d, w in A["walks"].items():
    for r in w["rows"]:
        for u in r.get("unresolved") or []:
            add_factor(u, int(d), r["k"])
    if w.get("x") is None and w.get("race"):
        p = 10 ** int(d) + next(r["k"] for r in w["rows"] if r.get("prime"))
        ch[("dlog", p)] = {"kind": "discrete log", "p": str(p), "g": w["g"], "h": H, "digits": len(str(p)),
                           "from": f"next prime after 10^{d}", "check": f"give x with pow(g, x, p) == {H}"}

for d, w in N["walks"].items():
    d, g = int(d), w["gap"]
    r = next(r for r in w["rows"] if r["k"] == g - 1)
    ra = next((r for r in A["walks"].get(str(d), {}).get("rows", []) if r["k"] == g - 1), None)
    if not r.get("unresolved") or (ra and not ra.get("unresolved")):   # solved in either run
        continue
    if not r.get("untried"):
        for u in r["unresolved"]:
            add_factor(u, d, g - 1)
    p = 10 ** d + g
    ch[("prove", p)] = {"kind": "prove prime", "p": str(p), "digits": len(str(p)), "from": f"next prime after 10^{d}",
                        "check": f"factor p - 1 = {from_k(d, g - 1)} (open above), then give a primality certificate"}

key = lambda c: int(c.get("n") or c["p"])
out = {"_about": "Open problems from the Powers of Ten Walk. For each d: the numbers from 10^d up to the next prime p, "
                 "factored with cryspy, and g^x = 67 mod p with g the smallest generator; also, for d up to 100, "
                 "p - 1 of the next prime. Only what cryspy tried and could not finish. Smallest first.",
       "site": "https://eric-severson.netlify.app/cryptography/powers-of-ten-walk/",
       "updated": "Dec 15 2026, after the overnight elliptic curve method run (runs 6-10 folded in)",
       "challenges": sorted(ch.values(), key=key)}
OUT.write_text(json.dumps(out, indent=1) + "\n")
from collections import Counter
print(OUT, len(out["challenges"]), dict(Counter(c["kind"] for c in out["challenges"])))
