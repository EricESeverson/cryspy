"""One stubborn factorization, no time limit: an open composite from the bounty board.

Claude Opus 5.5, Dec 10 2026, at Eric's direction. One process per method, in parallel:

    PYTHONPATH=<cryspy checkout> python3 stubborn_factor.py D K C METHOD
    METHOD: quadratic_sieve | p_minus_1 | rho

C is the open composite (a factor of 10^D + K). Writes
Visualizations/powers-of-ten-walk-patch-factor-<METHOD>.js (status while running,
then the split and the time), which the page lays over the newest data set.
"""
import json, pathlib, sys, time

import cryspy as cp
from cryspy.factoring import factor_p_minus_1, factor_quadratic_sieve

D, K, C, METHOD = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
VIS = pathlib.Path(__file__).resolve().parents[2] / "Visualizations"
OUT = VIS / (f"powers-of-ten-walk-patch-factor-{METHOD}.js" if (D, K) == (38, 28) else f"powers-of-ten-walk-patch-factor-d{D}-k{K}-{METHOD}.js")
START = time.strftime("%H:%M")


def write(status, primes=None, seconds=None):
    OUT.write_text("window.WALK_PATCHES = window.WALK_PATCHES || [];\nwindow.WALK_PATCHES.push(" + json.dumps(
        {"kind": "factor", "d": D, "k": K, "c": str(C), "method": METHOD.replace("_", " "), "status": status,
         "primes": primes, "seconds": seconds, "started": START}) + ");\n")


t0 = time.time()
write("running")
print(f"10^{D}+{K}: c = {C} ({len(str(C))} digits), {METHOD}, started {START}", flush=True)
fn = {"quadratic_sieve": lambda m: factor_quadratic_sieve(m),
      "p_minus_1": lambda m: factor_p_minus_1(m, 10**7),
      "rho": lambda m: cp.factor_rho(m)}[METHOD]
f = fn(C)
if not f or not 1 < f < C:
    write("failed", None, round(time.time() - t0, 1))
    print("no factor found", flush=True)
    sys.exit()
primes, pieces = {}, [f, C // f]
while pieces:   # finish any composite piece with the same method
    m = pieces.pop()
    if cp.is_prime(m):
        primes[str(m)] = primes.get(str(m), 0) + 1
    else:
        g = fn(m); pieces += [g, m // g]
secs = round(time.time() - t0, 1)
write("solved", primes, secs)
print(f"{METHOD}: {primes} in {secs} s", flush=True)
