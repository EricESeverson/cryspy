"""Time the same cryspy calls on two versions, back to back, on this machine.

Absolute times depend on the machine, so this compares two git refs
(default: main and the current branch) in the same run. Each round runs
every case once on each ref, alternating, and the table keeps each case's
fastest time: the slower runs are the machine doing something else.

Run from the repo folder:

    python3 benchmarks/compare_refs.py                  # main vs HEAD
    python3 benchmarks/compare_refs.py v0.7.0 HEAD --rounds 7

A refactor should not make anything here more than about 10% slower.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

# One process per ref and round. Every case uses only names that exist in
# both old and new versions, so the same code times both.
CASES = r'''
import json, sys, time
import cryspy as cp

def best(f, repeat):
    times = []
    for _ in range(repeat):
        t = time.perf_counter()
        f()
        times.append(time.perf_counter() - t)
    return min(times)

text = "Meet at the Winter Festival. " * 40          # about 1 KB
out = {}

# RSA stack, 1024-bit n: send and receive
p, q = 2 ** 521 - 1, 2 ** 607 - 1                   # two Mersenne primes
n, e = p * q, 65537
d = pow(e, -1, (p - 1) * (q - 1))
rsa = cp.CryptoStack(cp.TextEncoder(), n.bit_length() - 1, cp.RSACipher(n))
out["RSA stack, send + receive"] = best(lambda: rsa.receive(rsa.send(text, e), d), 3)

# ElGamal stack mod a 1279-bit prime: send (v0.7.0 has no ElGamal decrypt)
P = 2 ** 1279 - 1
el = cp.ElGamalCipher(P, 3)
el_stack = cp.CryptoStack(cp.TextEncoder(), el.block_size, el)
A = pow(3, 123456789, P)
out["ElGamal stack, send"] = best(lambda: el_stack.send(text, A), 3)

# PowerCipher at 2203 bits: send and receive
P2 = 2 ** 2203 - 1
key = 65537
pc = cp.CryptoStack(cp.TextEncoder(), P2.bit_length() - 1, cp.PowerCipher(P2))
out["PowerCipher 2203-bit, send + receive"] = best(lambda: pc.receive(pc.send(text[:200], key), key), 3)

# Addition cipher stack, the Unit 1 case: many small blocks
ad = cp.CryptoStack(cp.TextEncoder(), 8, cp.AdditionCipher(256))
out["AdditionCipher(256) stack, send + receive"] = best(lambda: ad.receive(ad.send(text, 77), 77), 5)

# dlog front door: small and medium p
small = [(2, pow(2, x, 1000003), 1000003) for x in range(1000, 1200)]
out["dlog mod 1000003, 200 logs"] = best(lambda: [cp.dlog(*c) for c in small], 3)
pm = cp.next_prime(10 ** 12)
gm = cp.find_gen(pm)
medium = [(gm, pow(gm, x, pm), pm) for x in range(10 ** 9, 10 ** 9 + 20)]
out["dlog mod 10^12 + 39, 20 logs"] = best(lambda: [cp.dlog(*c) for c in medium], 3)

# baby step giant step mod p (the integer version, in both)
pb = 1000000007
out["dlog_window mod 10^9 + 7"] = best(lambda: cp.dlog_window(5, pow(5, 987654321, pb), pb), 3)

print(json.dumps(out))
'''


def worktree(ref: str, where: str) -> str:
    """Check out ref into its own folder, so both versions sit side by side."""
    path = os.path.join(where, ref.replace("/", "_"))
    subprocess.run(["git", "worktree", "add", "--detach", "-q", path, ref], check=True)
    return path


def run(path: str) -> dict:
    """Time every case with the cryspy in path."""
    env = dict(os.environ, PYTHONPATH=path)
    result = subprocess.run([sys.executable, "-c", CASES], env=env, cwd=path,
                            capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("old", nargs="?", default="main")
    parser.add_argument("new", nargs="?", default="HEAD")
    parser.add_argument("--rounds", type=int, default=5)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as where:
        paths = {ref: worktree(ref, where) for ref in (args.old, args.new)}
        best = {ref: {} for ref in paths}
        try:
            for _ in range(args.rounds):
                for ref, path in paths.items():
                    for case, t in run(path).items():
                        best[ref][case] = min(t, best[ref].get(case, t))
        finally:
            for path in paths.values():
                subprocess.run(["git", "worktree", "remove", "--force", path])
    print(f"| case | {args.old} | {args.new} | change |")
    print("|---|---|---|---|")
    for case, old in best[args.old].items():
        new = best[args.new][case]
        print(f"| {case} | {old * 1e3:.1f} ms | {new * 1e3:.1f} ms | {100 * (new / old - 1):+.0f}% |")


if __name__ == "__main__":
    main()
