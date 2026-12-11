"""Polynomials for the number field sieve.

A polynomial is a list of integer coefficients, lowest degree first:
[8, 29, 15, 1] means x^3 + 15x^2 + 29x + 8.

Three kinds of arithmetic show up in NFS:
  * over the integers, for choosing f and for the exact algebraic square root;
  * mod a prime p, for finding roots of f mod p (the algebraic factor base);
  * mod f, which is arithmetic in Z[alpha], where alpha is a root of f.
"""
import random


# ---------- choosing the polynomial ----------

def iroot(n, d):
    """Largest integer m with m**d <= n."""
    lo, hi = 0, 1 << (n.bit_length() // d + 1)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if mid ** d <= n:
            lo = mid
        else:
            hi = mid - 1
    return lo


def base_m(n, d, m=None):
    """GNFS polynomial: the digits of n in base m, so that f(m) = n.

    With the default m = floor(n^(1/d)) the leading digit is 1 once n is
    a few digits long, so f is monic. Returns (f, m).
    """
    if m is None:
        m = iroot(n, d)
    f, r = [], n
    for _ in range(d + 1):
        f.append(r % m)
        r //= m
    if r:
        raise ValueError("m is too small: n needs more than d + 1 digits in base m")
    if f[-1] != 1:
        raise ValueError(f"leading coefficient is {f[-1]}, not 1; try a smaller m")
    return f, m


def power_form(base, e, k, d):
    """SNFS polynomial for N = base**e + k (k may be negative).

    Write e = d*q + r. If r = 0, take f = x^d + k and m = base^q.
    Otherwise multiply N by base^(d - r), which makes the exponent a
    multiple of d: f = x^d + k*base^(d - r) and m = base^(q + 1).
    Either way f is monic and f(m) is a multiple of N, so f(m) = 0 mod
    every divisor of N. Returns (f, m).
    """
    q, r = divmod(e, d)
    if r == 0:
        c, m = k, base ** q
    else:
        c, m = k * base ** (d - r), base ** (q + 1)
    f = [c] + [0] * (d - 1) + [1]
    return f, m


def evaluate(f, x, mod=None):
    """f(x), by Horner's rule, optionally mod `mod`."""
    v = 0
    for c in reversed(f):
        v = v * x + c
        if mod:
            v %= mod
    return v


def homogeneous(f, a, b):
    """F(a, b) = b^d f(a/b). For monic f this is the norm of a - b*alpha."""
    d = len(f) - 1
    v = 0
    for i in range(d, -1, -1):
        v = v * a + f[i] * b ** (d - i)
    return v


def derivative(f):
    return [i * f[i] for i in range(1, len(f))]


# ---------- arithmetic mod a prime p ----------

def trim(A):
    while A and A[-1] == 0:
        A.pop()
    return A


def poly_mul_p(A, B, p):
    if not A or not B:
        return []
    C = [0] * (len(A) + len(B) - 1)
    for i, a in enumerate(A):
        if a:
            for j, b in enumerate(B):
                C[i + j] += a * b
    return trim([c % p for c in C])


def poly_rem_p(A, B, p):
    """Remainder of A divided by B, mod p (B nonzero)."""
    A = trim([a % p for a in A])
    B = trim([b % p for b in B])
    inv = pow(B[-1], -1, p)
    while len(A) >= len(B):
        c = A[-1] * inv % p
        shift = len(A) - len(B)
        for j, b in enumerate(B):
            A[shift + j] = (A[shift + j] - c * b) % p
        trim(A)
    return A


def poly_gcd_p(A, B, p):
    A = trim([a % p for a in A])
    B = trim([b % p for b in B])
    while B:
        A, B = B, poly_rem_p(A, B, p)
    if A:
        inv = pow(A[-1], -1, p)
        A = [a * inv % p for a in A]
    return A


def poly_pow_p(A, e, M, p):
    """A^e mod (M, p)."""
    result, A = [1], poly_rem_p(A, M, p)
    while e:
        if e & 1:
            result = poly_rem_p(poly_mul_p(result, A, p), M, p)
        A = poly_rem_p(poly_mul_p(A, A, p), M, p)
        e >>= 1
    return result


def poly_sub_p(A, B, p):
    n = max(len(A), len(B))
    A, B = A + [0] * (n - len(A)), B + [0] * (n - len(B))
    return trim([(a - b) % p for a, b in zip(A, B)])


def roots_mod_p(f, p):
    """All r in [0, p) with f(r) = 0 mod p, sorted.

    Small p: try every r. Larger p: g = gcd(f, x^p - x) is the product of
    (x - r) over the roots, and Cantor-Zassenhaus splits g with random
    gcd's against (x + delta)^((p - 1)/2) - 1.
    """
    if p < 50:
        return [r for r in range(p) if evaluate(f, r, p) == 0]
    g = poly_gcd_p(f, poly_sub_p(poly_pow_p([0, 1], p, f, p), [0, 1], p), p)
    roots, stack = [], [g]
    while stack:
        g = stack.pop()
        if len(g) <= 1:
            continue
        if len(g) == 2:
            roots.append(-g[0] % p)
            continue
        while True:
            delta = random.randrange(p)
            h = poly_pow_p([delta, 1], (p - 1) // 2, g, p)
            h = poly_gcd_p(g, poly_sub_p(h, [1], p), p)
            if 1 < len(h) < len(g):
                break
        q = _poly_div_exact_p(g, h, p)
        stack += [h, q]
    return sorted(roots)


def _poly_div_exact_p(A, B, p):
    A = [a % p for a in A]
    inv = pow(B[-1], -1, p)
    Q = [0] * (len(A) - len(B) + 1)
    while len(A) >= len(B) and any(A):
        c = A[-1] * inv % p
        shift = len(A) - len(B)
        Q[shift] = c
        for j, b in enumerate(B):
            A[shift + j] = (A[shift + j] - c * b) % p
        A.pop()
    return Q


def is_irreducible_mod_p(f, p):
    """True when f (monic) has no factor of degree <= deg(f)/2 mod p."""
    d = len(f) - 1
    x_power = [0, 1]
    for _ in range(d // 2):
        x_power = poly_pow_p(x_power, p, f, p)
        if len(poly_gcd_p(f, poly_sub_p(x_power, [0, 1], p), p)) > 1:
            return False
    return True


# ---------- arithmetic mod f: the ring Z[alpha] ----------

def mul_mod_f(A, B, f, mod=None):
    """A*B in Z[alpha] (f monic), coefficients optionally reduced mod `mod`."""
    d = len(f) - 1
    C = [0] * (2 * d - 1)
    for i, a in enumerate(A):
        if a:
            for j, b in enumerate(B):
                C[i + j] += a * b
    for k in range(len(C) - 1, d - 1, -1):
        c = C[k]
        if c:
            for j in range(d):
                C[k - d + j] -= c * f[j]
    C = C[:d]
    if mod:
        C = [c % mod for c in C]
    return C


def pow_mod_f(A, e, f, mod):
    result = [1] + [0] * (len(f) - 2)
    while e:
        if e & 1:
            result = mul_mod_f(result, A, f, mod)
        A = mul_mod_f(A, A, f, mod)
        e >>= 1
    return result
