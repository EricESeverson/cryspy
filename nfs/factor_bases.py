"""The three factor bases of NFS.

rational:   primes p <= B. A relation's a - b*m must factor over these.
algebraic:  pairs (p, r) with p <= B and f(r) = 0 mod p. Each pair stands
            for a prime ideal of Z[alpha] of norm p. When p divides the norm
            of a - b*alpha, it does so through exactly one pair: the one
            with r = a/b mod p.
characters: pairs (q, s) with q > B, f(s) = 0 mod q and f'(s) != 0 mod q.
            The Legendre symbol ((a - b*s)/q) is a test that a true square
            in Z[alpha] always passes. Each character adds one column to the
            matrix, so that the product we build passes all of them.
"""
from .polynomials import derivative, evaluate, roots_mod_p


def primes_up_to(B):
    sieve = bytearray([1]) * (B + 1)
    sieve[0:2] = b"\x00\x00"
    for p in range(2, int(B ** 0.5) + 1):
        if sieve[p]:
            sieve[p * p::p] = bytearray(len(sieve[p * p::p]))
    return [p for p in range(B + 1) if sieve[p]]


def _is_prime(n):
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d, s = d // 2, s + 1
    for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def rational_base(B):
    return primes_up_to(B)


def algebraic_base(f, B):
    """List of (p, r) with p <= B and f(r) = 0 mod p."""
    return [(p, r) for p in primes_up_to(B) for r in roots_mod_p(f, p)]


def character_base(f, B, count):
    """`count` pairs (q, s) with q > B prime, f(s) = 0 and f'(s) != 0 mod q."""
    fprime = derivative(f)
    chars, q = [], B + 1
    while len(chars) < count:
        if _is_prime(q):
            for s in roots_mod_p(f, q):
                if evaluate(fprime, s, q) != 0 and len(chars) < count:
                    chars.append((q, s))
        q += 1
    return chars
