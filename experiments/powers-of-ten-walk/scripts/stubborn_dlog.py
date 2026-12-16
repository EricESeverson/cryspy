"""One stubborn discrete log, no time limit: g^x = 67 mod p, p = next prime after 10^d.

Claude Opus 5.5, Dec 10 2026, at Eric's direction. One process per method, run in
parallel to see which falls first:

    PYTHONPATH=<cryspy checkout> python3 stubborn_dlog.py D METHOD
    METHOD: index_calculus | pohlig_hellman_iterative | rho

Writes Visualizations/powers-of-ten-walk-patch-<METHOD>.js (status while running,
then the answer and the time), which the page lays over the newest data set.
index_calculus also saves its whole table (the log of every prime in the factor
base) to stubborn/d<D> index calculus table.json, then reads log 67 off it.
"""
import json, pathlib, sys, time

import cryspy as cp
from cryspy import discrete_log as dlog

D, METHOD = int(sys.argv[1]), sys.argv[2]
H = 67
HERE = pathlib.Path(__file__).resolve().parent
VIS = HERE.parents[1] / "Visualizations"
OUT = VIS / f"powers-of-ten-walk-patch-{METHOD}.js"

p = cp.next_prime(10**D)
qs = list(cp.factorize(p - 1))
g = 2
while any(pow(g, (p - 1) // q, p) == 1 for q in qs):
    g += 1


def write(status, x=None, seconds=None, note=""):
    OUT.write_text("window.WALK_PATCHES = window.WALK_PATCHES || [];\nwindow.WALK_PATCHES.push(" + json.dumps(
        {"d": D, "fn": "dlog_" + METHOD, "status": status, "x": None if x is None else str(x),
         "seconds": seconds, "g": g, "started": START, "note": note}) + ");\n")


START = time.strftime("%H:%M")
t0 = time.time()
write("running")
print(f"d={D} p={p} g={g} method={METHOD} started {START}", flush=True)

if METHOD == "index_calculus":
    table = dlog.index_calculus_table(g, p)
    secs = time.time() - t0
    (HERE / "stubborn").mkdir(exist_ok=True)
    (HERE / "stubborn" / f"d{D} index calculus table.json").write_text(json.dumps(
        {"p": str(p), "g": g, "seconds": round(secs, 1), "logs": {str(q): str(v) for q, v in table.items()}}, indent=0))
    x = table[H] if H in table else dlog.index_calculus_descent(g, H, p, table)
    note = f"table of {len(table)} primes up to {max(table)} saved"
elif METHOD == "pohlig_hellman_iterative":
    x = dlog.dlog_pohlig_hellman_iterative(g, H, p); note = ""
elif METHOD == "rho":
    x = dlog.dlog_rho(g, H, p); note = ""
else:
    sys.exit("unknown method")

secs = round(time.time() - t0, 1)
ok = pow(g, x, p) == H % p
write("solved" if ok else "wrong", x, secs, note)
print(f"{METHOD}: x = {x}, check {ok}, {secs} s", flush=True)
