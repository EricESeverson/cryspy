"""What does it cost to make our own random numbers?

cryspy used to take random numbers from Python: secrets (secret exponents,
padding bits) and random (Miller-Rabin bases, rho starting points). Now it
takes all of them from cryspy.prng: the ChaCha20 keystream, written in
Python, seeded once with 32 bytes from the operating system.

This times both ways in one run. Part 1 times single draws. Part 2 times
real cryspy calls twice: once with cryspy's own stream, once with
cryspy.prng's functions pointed back at Python's secrets and random (the
old behaviour), so only the source of randomness differs. Each case keeps
its fastest of several tries.

Run from the repo folder:

    python3 benchmarks/random_profile.py

This file imports secrets and random only to compare against them; the
cryspy package itself imports neither.
"""
import random
import secrets
import time

import cryspy as cp
from cryspy import prng

OURS = {name: getattr(prng, name) for name in
        ["randbits", "randbelow", "randrange", "randint", "ChaCha20Random"]}


class PythonRandom(random.Random):
    """random.Random with the same method names as ChaCha20Random."""
    def randbits(self, k):
        return self.getrandbits(k) if k else 0

    def randbelow(self, n):
        return self.randrange(n)


PYTHON = {
    "randbits": lambda k: secrets.randbits(k) if k else 0,
    "randbelow": secrets.randbelow,
    "randrange": random.randrange,
    "randint": random.randint,
    "ChaCha20Random": PythonRandom,
}


def use(functions):
    for name, f in functions.items():
        setattr(prng, name, f)


def best(f, repeat=5):
    times = []
    for _ in range(repeat):
        t = time.perf_counter()
        f()
        times.append(time.perf_counter() - t)
    return min(times)


def show(rows, header):
    print(f"\n{header[0]:44} {header[1]:>12} {header[2]:>12} {'ratio':>7}")
    for label, old, new in rows:
        print(f"{label:44} {fmt(old):>12} {fmt(new):>12} {new / old:7.2f}")


def fmt(seconds):
    if seconds < 1e-3:
        return f"{seconds * 1e6:.1f} us"
    if seconds < 1:
        return f"{seconds * 1e3:.1f} ms"
    return f"{seconds:.2f} s"


# ---- Part 1: one draw ------------------------------------------------
r = prng.ChaCha20Random()
N = 2000
draws = [
    ("randbits(32)", lambda: secrets.randbits(32), lambda: r.randbits(32)),
    ("randbits(256)", lambda: secrets.randbits(256), lambda: r.randbits(256)),
    ("randbits(2048)", lambda: secrets.randbits(2048), lambda: r.randbits(2048)),
    ("randbelow(10**6)", lambda: secrets.randbelow(10**6), lambda: r.randbelow(10**6)),
    ("randbelow(2048-bit n)", lambda: secrets.randbelow(2**2047 + 12345),
     lambda: r.randbelow(2**2047 + 12345)),
    ("randint(2, n-1), 64-bit n (random module)",
     lambda: random.randint(2, 2**64), lambda: r.randint(2, 2**64)),
]
rows = []
for label, old, new in draws:
    t_old = best(lambda: [old() for _ in range(N)]) / N
    t_new = best(lambda: [new() for _ in range(N)]) / N
    rows.append((label, t_old, t_new))
show(rows, ("one draw", "Python", "cryspy"))

# ---- Part 2: cryspy calls ----------------------------------------------
text = "Meet at the Winter Festival. " * 40          # about 1 KB
P = 2 ** 1279 - 1                                   # Mersenne prime
el = cp.ElGamalCipher(P, 3)
el_stack = cp.CryptoStack(cp.TextEncoder(), el.block_size, el)
A = pow(3, 123456789, P)
G = cp.ZpStar(P)
p1024 = cp.next_prime(2 ** 1023 + 2 ** 500)
smalls = [cp.next_prime(10**6 + 1000 * i) for i in range(200)]
semi = cp.next_prime(10**9) * cp.next_prime(2 * 10**9)
pb = 1000000007

cases = [
    ("secret exponent, 1279-bit group", lambda: [cp.group_protocols.private_exponent(G) for _ in range(100)], 5),
    ("ElGamal stack, send 1 KB (1279-bit p)", lambda: el_stack.send(text, A), 3),
    ("Miller-Rabin, one 1024-bit prime (k=100)", lambda: cp.is_prime_miller_rabin(p1024), 3),
    ("Miller-Rabin, 200 primes near 10^6 (k=100)", lambda: [cp.is_prime_miller_rabin(q) for q in smalls], 3),
    ("next_prime after a 1024-bit number", lambda: cp.next_prime(2 ** 1023 + 2 ** 700), 3),
    ("factor_rho, 60-bit semiprime", lambda: cp.factor_rho(semi), 5),
    ("dlog_rho mod 10^9 + 7", lambda: cp.dlog_rho(5, pow(5, 987654321, pb), pb), 3),
]
rows = []
for label, f, repeat in cases:
    use(PYTHON)
    t_old = best(f, repeat)
    use(OURS)
    t_new = best(f, repeat)
    rows.append((label, t_old, t_new))
use(OURS)
show(rows, ("cryspy call", "Python", "cryspy"))
