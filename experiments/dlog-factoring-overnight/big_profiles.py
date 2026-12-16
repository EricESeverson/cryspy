"""Line profiles on big inputs: for each algorithm, one input it solves near
its limit and one where it runs out of time (Claude, Dec 10 2026).

    python3 big_profiles.py            # needs line_profiler; 4 at a time

Writes overnight/big/<name>.txt, one file per run, then big_profiles.txt.
"""
import io
import os
import random
import sys
from multiprocessing import get_context

from overnight import REPO, OUT, balanced, safe_prime

BIG = os.path.join(OUT, "big")


def jobs():
    from cryspy import dlog_profile, factor_profile
    F = {c["id"]: int(c["n"]) for c in factor_profile.CASES}
    D = {c["id"]: (int(c["g"]), int(c["h"]), int(c["p"])) for c in dlog_profile.CASES}
    J = [
        # (file name, function, args, time limit in seconds)
        ("p_minus_1 solves 1024-bit", "factoring.factor_p_minus_1", (F[61],), 300),
        ("p_minus_1 fails 128-bit balanced", "factoring.factor_p_minus_1", (F[39],), 300),
        ("rho solves 84-bit", "number_theory.factor_rho", (balanced(26, 426),), 300),
        ("rho fails 112-bit", "number_theory.factor_rho", (balanced(34, 434),), 300),
        ("lehmer_sieve solves 2048-bit close primes", "factoring.factor_lehmer_sieve", (F[52],), 300),
        ("lehmer_sieve fails 72-bit balanced", "factoring.factor_lehmer_sieve", (F[34],), 300),
        ("dixon solves 56-bit", "factoring.factor_dixon", (balanced(18, 18),), 300),
        ("dixon fails 69-bit", "factoring.factor_dixon", (balanced(21, 21),), 300),
        ("near_sqrt solves 92-bit", "factoring.factor_dixon_near_sqrt", (balanced(28, 28),), 600),
        ("near_sqrt fails 105-bit", "factoring.factor_dixon_near_sqrt", (balanced(32, 432),), 300),
        ("quadratic_sieve solves 130-bit", "factoring.factor_quadratic_sieve", (balanced(40, 440),), 900),
        ("quadratic_sieve fails 164-bit", "factoring.factor_quadratic_sieve", (balanced(50, 450),), 300),
        ("pohlig_hellman_recursive solves 1024-bit smooth p-1", "dlog.dlog_pohlig_hellman_recursive", D[26], 300),
        ("pohlig_hellman_iterative solves 1024-bit smooth p-1", "dlog.dlog_pohlig_hellman_iterative", D[26], 300),
        ("pohlig_hellman_iterative fails 56-bit", "dlog.dlog_pohlig_hellman_iterative", D[22], 300),
        ("window solves 44-bit safe prime", "dlog.dlog_window", D[19], 300),
        ("rho solves 48-bit safe prime", "dlog.dlog_rho", safe_prime(48, 548), 300),
        ("rho fails 56-bit", "dlog.dlog_rho", D[22], 300),
        ("index_calculus solves 56-bit safe prime", "dlog.dlog_index_calculus", safe_prime(56, 556), 900),
        ("index_calculus fails 72-bit safe prime", "dlog.dlog_index_calculus", safe_prime(72, 572), 300),
    ]
    return J


def one(job):
    name, fname, args, limit = job
    import importlib
    from cryspy import dlog_profile, factor_profile
    mod, attr = fname.rsplit(".", 1)
    if mod == "dlog":                    # renamed discrete_log in v0.7.0
        mod = "discrete_log"
    f = getattr(importlib.import_module("cryspy." + mod), attr)
    random.seed(0)
    buf = io.StringIO()
    prof = dlog_profile if fname.startswith("dlog") else factor_profile
    prof.line_profile(f, *args, out=buf, time_limit=limit)
    with open(os.path.join(BIG, name + ".txt"), "w") as out:
        out.write(f"{name}\n{fname}\n{buf.getvalue()}")
    print("[big]", name, flush=True)


if __name__ == "__main__":
    os.chdir(REPO)
    os.makedirs(BIG, exist_ok=True)
    todo = [j for j in jobs() if not os.path.exists(os.path.join(BIG, j[0] + ".txt"))]
    with get_context("fork").Pool(4, maxtasksperchild=1) as pool:
        list(pool.imap_unordered(one, todo))
    print("done")
