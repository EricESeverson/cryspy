"""Build the elliptic curve challenges (request 7 in claude-requests.md).

Each challenge is a curve Y^2 = X^3 + aX + b mod p, a point P and a point
Q = kP. The job is to find k. Every curve but the last has one weakness from
Jayden's checklist. Run from the repo folder:

    python3 experiments/elliptic-curve-challenges/make_challenges.py

It writes challenges.json (what to give the solver) and answers.json (k,
#E, the order of P and why the curve is weak). The same seed gives the same
challenges.

How the group orders are found without a point-counting algorithm: every
curve here (except the singular one) is Y^2 = X^3 + b with p = 1 mod 3, or
p = 2 mod 3. For p = 1 mod 3, write 4p = t^2 + 3v^2; then #E is p + 1 - T
for one of the six traces T = +-t, +-(t+3v)/2, +-(t-3v)/2, depending on b.
Which one is found by checking N * R = O for a random point R. For
p = 2 mod 3 the curve is supersingular and #E = p + 1.
"""

import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))

from cryspy import EllipticPoint, lift_x, sqrt_mod
from cryspy import is_prime_miller_rabin as is_prime
from cryspy import isqrt

rng = random.Random(20261215)
SMOOTH = 2 ** 20


def small_primes(n):
    sieve = bytearray([1]) * n
    sieve[0:2] = b"\x00\x00"
    for i in range(2, isqrt(n) + 1):
        if sieve[i]:
            sieve[i*i::i] = bytearray(len(sieve[i*i::i]))
    return [i for i in range(n) if sieve[i]]


PRIMES = small_primes(SMOOTH)
PRIMORIAL = 1
for q in PRIMES:
    PRIMORIAL *= q


def is_smooth(n):
    """True if every prime factor of n is below 2^20."""
    x = PRIMORIAL % n
    for _ in range(8):
        x = x * x % n
    return x == 0


def factor_smooth(n):
    out = {}
    for q in PRIMES:
        while n % q == 0:
            out[q] = out.get(q, 0) + 1
            n //= q
        if n == 1:
            break
    if n > 1:
        out[n] = out.get(n, 0) + 1
    return out


def random_prime(bits, mod3):
    while True:
        p = rng.randrange(2 ** (bits - 1), 2 ** bits) | 1
        if p % 3 == mod3 and is_prime(p):
            return p


def cornacchia3(p):
    """t, v with 4p = t^2 + 3v^2 (p = 1 mod 3)."""
    r = sqrt_mod(-3, p)
    if r % 2 == 0:
        r = p - r
    a, b = 2 * p, r
    limit = isqrt(4 * p)
    while b > limit:
        a, b = b, a % b
    t = b
    v2, rem = divmod(4 * p - t * t, 3)
    v = isqrt(v2)
    assert rem == 0 and v * v == v2
    return t, v


def traces(p):
    t, v = cornacchia3(p)
    ts = {t, (t + 3 * v) // 2, (t - 3 * v) // 2}
    return sorted(ts | {-x for x in ts})


def random_point(a, b, p):
    while True:
        try:
            return lift_x(rng.randrange(p), a, b, p) * rng.choice([1, -1])
        except ValueError:
            pass


def order_of_curve(b, p, candidates):
    """#E for Y^2 = X^3 + b: the one candidate N with N * R = O for random R."""
    left = list(candidates)
    for _ in range(4):
        R = random_point(0, b, p)
        left = [N for N in left if (N * R).is_infinity()]
        if len(left) == 1:
            return left[0]
    raise RuntimeError("could not pin down the order")


def curve_with_order(p, N):
    """Some b with #E(Y^2 = X^3 + b mod p) = N."""
    cands = [p + 1 - T for T in traces(p)]
    for b in range(1, 1000):
        if order_of_curve(b, p, cands) == N:
            return b
    raise RuntimeError("no b found")


def point_order(P, factors):
    """Order of P, given the factorization of a multiple of it."""
    n = 1
    for q, e in factors.items():
        n *= q ** e
    for q, e in factors.items():
        for _ in range(e):
            if (n // q * P).is_infinity():
                n //= q
            else:
                break
    return n


def embedding_degree(n, p, limit=50):
    """Least k with n | p^k - 1, or None if k > limit."""
    for k in range(1, limit + 1):
        if (pow(p, k, n) - 1) % n == 0:
            return k
    return None


def make(name, weakness, P, k, curve_order, order_of_P, factors, note):
    a, b, p = P.curve()
    Q = k * P
    challenge = {"name": name, "a": a, "b": b, "p": p,
                 "P": [P.X, P.Y], "Q": [Q.X, Q.Y], "find": "k with Q = kP"}
    answer = {"name": name, "weakness": weakness, "k": k,
              "curve_order": curve_order, "order_of_P": order_of_P,
              "order_of_P_factored": {str(q): e for q, e in factors.items()},
              "embedding_degree": embedding_degree(order_of_P, p) if order_of_P else None,
              "note": note}
    print(name, "p has", p.bit_length(), "bits")
    return challenge, answer


def singular():
    p = random_prime(128, 2)
    t = rng.randrange(2, p)
    ti = pow(t, -1, p)
    P = EllipticPoint(ti ** 2, ti ** 3, 0, 0, p)
    k = rng.randrange(2, p)
    return make("1 singular", "Nonsingularity: 4a^3 + 27b^2 = 0 mod p, so this is not an elliptic curve",
                P, k, p, p, {p: 1},
                "Y^2 = X^3 has a cusp at (0, 0). Its other points form a group isomorphic to "
                "(F_p, +) by (X, Y) -> X / Y, so k = (X_Q / Y_Q) / (X_P / Y_P) mod p. "
                "The group of nonsingular points (with O) has p elements.")


def pohlig_hellman():
    while True:
        p = random_prime(96, 1)
        good = [p + 1 - T for T in traces(p) if T not in (0, 1) and is_smooth(p + 1 - T)]
        if good:
            break
    N = good[0]
    b = curve_with_order(p, N)
    f = factor_smooth(N)
    # E(F_p) need not be cyclic, so take the point of largest order among a few
    P, n = max(((R, point_order(R, f)) for R in (random_point(0, b, p) for _ in range(20))),
               key=lambda pair: pair[1])
    k = rng.randrange(2, n)
    return make("2 smooth order", "Pohlig-Hellman: #E has only prime factors below 2^20",
                P, k, N, n, factor_smooth(n),
                "Solve k mod q^e for each prime power in #E (baby-step giant-step, at most "
                "about 2^10 steps each) and combine with CRT.")


def base_point_order():
    while True:
        p = random_prime(96, 1)
        found = None
        for T in traces(p):
            N = p + 1 - T
            h = N
            fh = {}
            for q in PRIMES[:2000]:
                while h % q == 0:
                    fh[q] = fh.get(q, 0) + 1
                    h //= q
            if h.bit_length() >= 60 and is_prime(h):
                cof = N // h
                if 2 ** 16 <= cof <= 2 ** 30:
                    found = (N, h, cof, fh)
                    break
        if found:
            break
    N, q, cof, fh = found
    b = curve_with_order(p, N)
    while True:
        P = q * random_point(0, b, p)
        n = point_order(P, fh)
        if n >= 2 ** 14:
            break
    k = rng.randrange(2, n)
    return make("3 small base point", "Base point order: #E has a large prime factor, but P has small order",
                P, k, N, n, factor_smooth(n),
                f"#E = {cof} * q with q a {q.bit_length()}-bit prime, but P lies in the small "
                "subgroup of order dividing the cofactor, so baby-step giant-step on the order of P is enough.")


def pollard_rho():
    while True:
        p = random_prime(44, 1)
        prime_orders = [p + 1 - T for T in traces(p) if T not in (0, 1) and is_prime(p + 1 - T)]
        if prime_orders:
            break
    N = prime_orders[0]
    b = curve_with_order(p, N)
    P = random_point(0, b, p)
    k = rng.randrange(2, N)
    return make("4 small prime order", "Pollard rho: #E is prime, but only 44 bits",
                P, k, N, N, {N: 1},
                "Nothing special about this curve except size: Pollard rho takes about "
                "sqrt(n) = 2^22 point additions.")


def mov():
    while True:
        q = rng.randrange(2 ** 45, 2 ** 46)
        if not is_prime(q):
            continue
        p = 6 * q - 1     # p = 2 mod 3
        if is_prime(p):
            break
    b = rng.randrange(1, p)
    while True:
        P = 6 * random_point(0, b, p)
        if not P.is_infinity():
            break
    k = rng.randrange(2, q)
    return make("5 supersingular", "MOV attack: embedding degree 2, since #E = p + 1 divides p^2 - 1",
                P, k, p + 1, q, {q: 1},
                "Y^2 = X^3 + b with p = 2 mod 3 is supersingular with p + 1 points. The Weil (or Tate) "
                "pairing sends <P> into the order-q subgroup of F_(p^2)^*, where the discrete log is "
                "the easier problem. (At this size Pollard rho on the curve also works, about 2^23 steps; "
                "the point of the challenge is the transfer.)")


def anomalous():
    while True:
        v = rng.randrange(2 ** 63, 2 ** 64) | 1
        p = (1 + 3 * v * v) // 4
        if is_prime(p):
            break
    b = curve_with_order(p, p)
    P = random_point(0, b, p)
    k = rng.randrange(2, p)
    return make("6 anomalous", "Special curves: #E = p (trace 1), weak to Smart's attack",
                P, k, p, p, {p: 1},
                "An anomalous curve: #E(F_p) = p. Lift P and Q to the p-adic numbers (mod p^2 is enough) "
                "and the discrete log becomes a division mod p (Smart 1999; Semaev; Satoh-Araki).")


def secure():
    p = 2 ** 256 - 2 ** 32 - 977
    n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
    G = EllipticPoint(0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
                      0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8, 0, 7, p)
    assert (n * G).is_infinity()
    k = rng.randrange(2, n)
    return make("7 secure", "None known: secp256k1 (the Bitcoin curve), prime order of 256 bits",
                G, k, n, n, {n: 1},
                "Nonsingular, prime order n of 256 bits (rho needs about 2^128 steps), not anomalous, "
                "embedding degree huge, P is the standard generator. Nobody can find k.")


def main():
    pairs = [f() for f in (singular, pohlig_hellman, base_point_order, pollard_rho, mov, anomalous, secure)]
    with open(os.path.join(HERE, "challenges.json"), "w") as f:
        json.dump([c for c, _ in pairs], f, indent=1)
    with open(os.path.join(HERE, "answers.json"), "w") as f:
        json.dump([a for _, a in pairs], f, indent=1)


if __name__ == "__main__":
    main()
