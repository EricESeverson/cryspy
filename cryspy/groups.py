"""Finite groups behind one small interface, so algorithms are written once.

A dlog algorithm, Diffie-Hellman or ElGamal only ever uses four things from
a group: the operation, inverses, the identity and the order. Group asks for
exactly those. Each kind of group is a short class that fills them in:

    ZpStar(p)                  the nonzero numbers mod a prime p, times
    F2nStar(modulus)           the nonzero elements of F_(2^n), times
    EllipticCurve(a, b, p)     the points of y^2 = x^3 + ax + b over F_p, plus

The group is written multiplicatively throughout: op(a, b) is a * b, and
power(g, k) is g^k. On a curve, op(P, Q) is P + Q and power(P, k) is kP.

Elements must be hashable: BSGS keeps them in a dict and rho sorts them
by hash.
"""

from .number_theory import isqrt


class Group:
    """A finite group. A subclass sets identity and writes op, inv, order."""
    identity = None

    def op(self, a, b):
        """The group operation: a * b (or P + Q on a curve)."""
        raise NotImplementedError

    def inv(self, a):
        """The inverse: a^-1 (or -P on a curve)."""
        raise NotImplementedError

    def order(self) -> int:
        """|G|, the number of elements."""
        raise NotImplementedError

    def power(self, g, k: int):
        """g^k by square-and-multiply (kP by double-and-add on a curve)."""
        if k < 0:
            g, k = self.inv(g), -k
        result = self.identity
        while k:
            if k & 1:
                result = self.op(result, g)
            g = self.op(g, g)
            k >>= 1
        return result


class ZpStar(Group):
    """The nonzero numbers mod a prime p, under multiplication.

    Args:
        p: the prime modulus.
    """
    def __init__(self, p: int) -> None:
        self.p = p
        self.identity = 1

    def op(self, a: int, b: int) -> int:
        return a * b % self.p

    def inv(self, a: int) -> int:
        return pow(a, -1, self.p)

    def order(self) -> int:
        return self.p - 1


class F2nStar(Group):
    """The nonzero elements of F_(2^n), under multiplication.

    An element is a polynomial over F_2 stored as the bits of an int:
    0b1011 is x^3 + x + 1. Multiplication is mod an irreducible modulus
    of degree n, for example 0b100011011 = x^8 + x^4 + x^3 + x + 1 (AES).

    Args:
        modulus: an irreducible polynomial of degree n, as bits.
    """
    def __init__(self, modulus: int) -> None:
        self.modulus = modulus
        self.n = modulus.bit_length() - 1
        self.identity = 1

    def op(self, a: int, b: int) -> int:
        result = 0
        while b:
            if b & 1:
                result ^= a          # adding polynomials over F_2 is xor
            b >>= 1
            a <<= 1                  # a times x
            if a >> self.n:
                a ^= self.modulus    # reduce mod the modulus
        return result

    def inv(self, a: int) -> int:
        return self.power(a, 2 ** self.n - 2)    # a^(2^n - 1) = 1

    def order(self) -> int:
        return 2 ** self.n - 1


class EllipticCurve(Group):
    """The points of y^2 = x^3 + ax + b over F_p, under point addition.

    A point is a tuple (x, y); the point at infinity is None.

    Args:
        a, b: the curve's coefficients.
        p: the prime of the field.
        order: the number of points, if known. If not, order() counts them
            (about p steps, fine for p up to about 10^7).
    """
    def __init__(self, a: int, b: int, p: int, order: int | None = None) -> None:
        self.a, self.b, self.p = a, b, p
        self._order = order
        self.identity = None

    def is_point(self, P) -> bool:
        if P is None:
            return True
        x, y = P
        return (y * y - (x ** 3 + self.a * x + self.b)) % self.p == 0

    def inv(self, P):
        return None if P is None else (P[0], -P[1] % self.p)

    def op(self, P, Q):
        if P is None:
            return Q
        if Q is None:
            return P
        p = self.p
        if P[0] == Q[0] and (P[1] + Q[1]) % p == 0:
            return None                          # vertical line
        if P == Q:
            slope = (3 * P[0] ** 2 + self.a) * pow(2 * P[1], -1, p) % p
        else:
            slope = (Q[1] - P[1]) * pow(Q[0] - P[0], -1, p) % p
        x = (slope * slope - P[0] - Q[0]) % p
        return (x, (slope * (P[0] - x) - P[1]) % p)

    def order(self) -> int:
        if self._order is None:
            self._order = count_points(self.a, self.b, self.p)
        return self._order

    def points(self) -> list:
        """Every point, the point at infinity first. About p steps when
        p = 3 mod 4; about p^2 otherwise, so keep p small."""
        found = [None]
        for x in range(self.p):
            r = (x ** 3 + self.a * x + self.b) % self.p
            found += _roots(x, r, self.p)
        return found


def _roots(x: int, r: int, p: int) -> list:
    """The points (x, y) with y^2 = r mod p, by Euler's criterion and,
    for p = 3 mod 4, y = r^((p+1)/4). Other p: search."""
    if r == 0:
        return [(x, 0)]
    if pow(r, (p - 1) // 2, p) != 1:
        return []
    if p % 4 == 3:
        y = pow(r, (p + 1) // 4, p)
    else:
        y = next(y for y in range(p) if y * y % p == r)
    return [(x, y), (x, p - y)]


def count_points(a: int, b: int, p: int) -> int:
    """|E| for y^2 = x^3 + ax + b over F_p, one x at a time.

    Each x gives 2 points if x^3 + ax + b is a nonzero square mod p, 1 if it
    is 0, and none otherwise; Euler's criterion tells which. Plus the point at
    infinity. About p steps.
    """
    total = 1
    for x in range(p):
        r = (x ** 3 + a * x + b) % p
        if r == 0:
            total += 1
        elif pow(r, (p - 1) // 2, p) == 1:
            total += 2
    return total


def hasse_candidates(E: EllipticCurve, P) -> list[int]:
    """Every N in Hasse's window p + 1 - 2 sqrt p <= N <= p + 1 + 2 sqrt p with
    NP = O, by baby step giant step: about p^(1/4) steps.

    |E| is always on the list. When the list has one entry, that is |E|.
    """
    p = E.p
    low = p + 1 - 2 * isqrt(p) - 1
    width = 4 * isqrt(p) + 3
    m = isqrt(width) + 1
    baby, Q = {}, None                           # j: jP, for 0 <= j < m
    for j in range(m):
        baby.setdefault(Q, []).append(j)
        Q = E.op(Q, P)
    found = []
    R = E.inv(E.power(P, low))                   # -(low + km) P
    giant = E.inv(E.power(P, m))
    for k in range(m + 1):
        for j in baby.get(R, []):                # (low + km + j) P = O
            N = low + k * m + j
            if low <= N <= low + width:
                found.append(N)
        R = E.op(R, giant)
    return sorted(set(found))
