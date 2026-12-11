"""The two square roots, and the gcd at the end.

Given a dependency S (relations whose product is a square on both sides):

Rational side. prod (a - b*m) over S is a perfect square of an integer,
and we know its factorization, so its square root is prod p^(e/2).
    x = f'(m) * prod p^(e/2)  (mod n)

Algebraic side. gamma = f'(alpha)^2 * prod (a - b*alpha) is a square in
Z[alpha] (the f'(alpha)^2 makes sure the root lies in Z[alpha] itself and
not only in the bigger ring of integers). We find beta with beta^2 = gamma:
    1. compute gamma exactly; Python's big integers can hold it;
    2. pick a prime p with f irreducible mod p, so Z[alpha]/p is the finite
       field with p^d elements, and take a square root there
       (Tonelli-Shanks);
    3. lift it to a root mod p^2, p^4, p^8, ... with Newton's method,
       until the coefficients stop changing and beta^2 = gamma exactly.
Then y = beta(m) mod n.

Both x and y map to the same thing: x^2 = y^2 (mod n). So gcd(x - y, n)
is a factor of n, nontrivial about half the time.
"""
import random
from math import gcd

from .factor_bases import _is_prime
from .polynomials import derivative, evaluate, is_irreducible_mod_p, mul_mod_f, pow_mod_f


def rational_root(relations, dep, f, m, n):
    total = {}
    for i in dep:
        for p, e in relations[i].rational.items():
            total[p] = total.get(p, 0) + e
    assert all(e % 2 == 0 for e in total.values()), "rational side is not a square"
    x = evaluate(derivative(f), m, n)
    for p, e in total.items():
        if p != -1:
            x = x * pow(p, e // 2, n) % n
    return x


def gamma(relations, dep, f):
    """f'(alpha)^2 * prod (a - b*alpha), exactly, as a list of d integers."""
    d = len(f) - 1
    pad = lambda A: A + [0] * (d - len(A))
    fp = pad(derivative(f))
    terms = [pad([relations[i].a, -relations[i].b]) for i in dep]
    terms += [fp, fp]
    while len(terms) > 1:                        # product tree
        terms = [mul_mod_f(terms[i], terms[i + 1], f) if i + 1 < len(terms)
                 else terms[i] for i in range(0, len(terms), 2)]
    return terms[0]


def inert_prime(f, start):
    """First prime p >= start with f irreducible mod p."""
    p = start
    while True:
        if _is_prime(p) and is_irreducible_mod_p(f, p):
            return p
        p += 1
        if p > start + 200000:
            raise ValueError("no prime with f irreducible found; is f reducible over Q, "
                             "or is it like x^4 + 1, reducible mod every prime?")


def sqrt_finite_field(g, f, p):
    """A square root of g in F_p[x]/(f), or None if g is not a square."""
    d = len(f) - 1
    q = p ** d
    one = [1] + [0] * (d - 1)
    if pow_mod_f(g, (q - 1) // 2, f, p) != one:
        return None
    s, t = 0, q - 1
    while t % 2 == 0:
        s, t = s + 1, t // 2
    while True:                                  # a non-square z
        z = [random.randrange(p) for _ in range(d)]
        if pow_mod_f(z, (q - 1) // 2, f, p) not in (one, [0] * d):
            break
    c = pow_mod_f(z, t, f, p)
    x = pow_mod_f(g, (t + 1) // 2, f, p)
    b = pow_mod_f(g, t, f, p)
    while b != one:
        i, bb = 0, b
        while bb != one:
            bb = mul_mod_f(bb, bb, f, p)
            i += 1
        for _ in range(s - i - 1):
            c = mul_mod_f(c, c, f, p)
        x = mul_mod_f(x, c, f, p)
        c = mul_mod_f(c, c, f, p)
        b = mul_mod_f(b, c, f, p)
        s = i
    return x


def algebraic_root(gam, f, p):
    """beta in Z[alpha] with beta^2 = gam exactly, or None.

    Newton's method on the inverse square root, r -> r(3 - gam r^2)/2,
    doubles the number of correct p-adic digits each step and never divides
    by anything but 2.
    """
    root = sqrt_finite_field([c % p for c in gam], f, p)
    if root is None:
        return None
    q = p ** (len(f) - 1)
    r = pow_mod_f(root, q - 2, f, p)             # 1/root in the finite field
    size = max(abs(c) for c in gam).bit_length()
    M = p
    while True:
        M = M * M
        half = (M + 1) // 2
        gr2 = mul_mod_f(gam, mul_mod_f(r, r, f, M), f, M)
        three_minus = [(3 if i == 0 else 0) - c for i, c in enumerate(gr2)]
        r = [c * half % M for c in mul_mod_f(r, three_minus, f, M)]
        beta = mul_mod_f(gam, r, f, M)
        beta = [c - M if c > M // 2 else c for c in beta]
        if mul_mod_f(beta, beta, f) == gam:
            return beta
        if M.bit_length() > size + 256:
            return None


def try_dependency(relations, dep, f, m, n, p):
    """Returns (factor, x, y); factor is None if this dependency fails."""
    x = rational_root(relations, dep, f, m, n)
    beta = algebraic_root(gamma(relations, dep, f), f, p)
    if beta is None:
        return None, x, None
    y = evaluate(beta, m, n)
    assert (x * x - y * y) % n == 0, "x^2 and y^2 disagree mod n"
    g = gcd(x - y, n)
    return (g if 1 < g < n else None), x, y
