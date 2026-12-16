"""Finite groups behind one small interface, so algorithms are written once.

A dlog algorithm, Diffie-Hellman or ElGamal only ever uses four things from
a group: the operation, inverses, the identity and the order. Group asks for
exactly those. Each kind of group is a short class that fills them in:

    Zp(n)                      the numbers mod n, plus
    ZpStar(p)                  the nonzero numbers mod a prime p, times
    F2nStar(modulus)           the nonzero elements of F_(2^n), times
    EllipticCurve(a, b, p)     the points of y^2 = x^3 + ax + b over F_p, plus

The group is written multiplicatively throughout: op(a, b) is a * b, and
power(g, k) is g^k. On a curve, op(P, Q) is P + Q and power(P, k) is kP.

Elements are plain values (ints, tuples, None), so the fast algorithms
never wrap anything. For code that should read like the math, G(x) wraps
x in an Element that knows its group, and then

    g ** k * h ** r          is   G.op(G.power(g, k), G.power(h, r))
    k * P + r * Q            is   the same thing, written for additive
                                  groups (Zp and curves)

Elements must be hashable: BSGS keeps them in a dict and rho sorts them
by hash.

Originally from Eric's PR #102 (claude/generic-groups); the dunder
methods and Element were added here.
"""

from .number_theory import isqrt


class Group:
    """A finite group. A subclass sets identity and writes op, inv, order,
    __contains__ (is x an element?) and _key (what makes two groups equal).

    Dunder methods:
        x in G      is x an element of G?
        G == H      same kind of group with the same numbers
        G(x)        x as an Element, so * ** + - work on it
        repr(G)     e.g. ZpStar(p=1019)

    There is no len(G): Python needs len to fit in 64 bits, and secp256k1
    has about 2^256 points. Use G.order().
    """
    identity = None
    additive = False   # True if the operation is written +, as in Zp and on curves

    def __contains__(self, a) -> bool:
        raise NotImplementedError

    def _key(self) -> tuple:
        """The numbers that pin down this group."""
        raise NotImplementedError

    def __eq__(self, other) -> bool:
        return type(self) is type(other) and self._key() == other._key()

    def __hash__(self) -> int:
        return hash((type(self).__name__, self._key()))

    def __repr__(self) -> str:
        return f"{type(self).__name__}{self._key()}"

    def __call__(self, value) -> "Element":
        """value as an Element of this group. Raises if it is not one."""
        if value not in self:
            raise ValueError(f"{value!r} is not an element of {self!r}")
        return Element(self, value)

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


class Zp(Group):
    """The numbers mod n, under addition. n need not be prime.

    The operation is +, so power(a, k) is k * a mod n: what other groups
    call a power is multiplication here.

    Args:
        n: the modulus.
    """
    additive = True

    def __init__(self, n: int) -> None:
        self.n = n
        self.identity = 0

    def op(self, a: int, b: int) -> int:
        return (a + b) % self.n

    def inv(self, a: int) -> int:
        return -a % self.n

    def order(self) -> int:
        return self.n

    def power(self, a: int, k: int) -> int:
        return k * a % self.n            # no need to double-and-add

    def __contains__(self, a) -> bool:
        return isinstance(a, int) and 0 <= a < self.n

    def _key(self) -> tuple:
        return (self.n,)

    def __repr__(self) -> str:
        return f"Zp(n={self.n})"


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

    def __contains__(self, a) -> bool:
        return isinstance(a, int) and 0 < a < self.p

    def _key(self) -> tuple:
        return (self.p,)

    def __repr__(self) -> str:
        return f"ZpStar(p={self.p})"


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

    def __contains__(self, a) -> bool:
        return isinstance(a, int) and 0 < a < 2 ** self.n

    def _key(self) -> tuple:
        return (self.modulus,)

    def __repr__(self) -> str:
        return f"F2nStar(modulus={bin(self.modulus)})"


class EllipticCurve(Group):
    """The points of y^2 = x^3 + ax + b over F_p, under point addition.

    A point is a tuple (x, y); the point at infinity is None.
    The operation is written +, so power(P, k) is kP.

    Args:
        a, b: the curve's coefficients.
        p: the prime of the field.
        order: the number of points, if known. If not, order() counts them
            (about p steps, fine for p up to about 10^7).
    """
    additive = True

    def __init__(self, a: int, b: int, p: int, order: int | None = None) -> None:
        self.a, self.b, self.p = a, b, p
        self._order = order
        self.identity = None

    def is_point(self, P) -> bool:
        if P is None:
            return True
        x, y = P
        return (y * y - (x ** 3 + self.a * x + self.b)) % self.p == 0

    def __contains__(self, P) -> bool:
        """P in E: None, or a pair of numbers in [0, p) on the curve."""
        if P is None:
            return True
        if not (isinstance(P, tuple) and len(P) == 2):
            return False
        return all(0 <= c < self.p for c in P) and self.is_point(P)

    def _key(self) -> tuple:
        return (self.a % self.p, self.b % self.p, self.p)

    def __repr__(self) -> str:
        return f"EllipticCurve(a={self.a}, b={self.b}, p={self.p})"

    def __iter__(self):
        """for P in E: every point. Small curves only (see points)."""
        return iter(self.points())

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


class Element:
    """An element of a group that knows its group, so math reads like math.

    Make one with G(x). Every group has the multiplicative notation;
    additive groups (Zp and curves) also have the additive one, which is
    how they are written:

        multiplicative (every group)      additive (Zp, curves)
        g * h                             P + Q
        g ** k                            k * P   (or P * k)
        ~g  or  g ** -1                   -P
        g / h                             P - Q

    The additive notation is only for additive groups because in
    ZpStar(p), G(2) * 3 would be 2^3 = 8, not 6, and G(2) + G(3) would be 6.

    .value is the plain value inside (an int, a tuple, or None).
    Mixing elements of two different groups raises ValueError.
    """
    __slots__ = ("group", "value")

    def __init__(self, group: Group, value) -> None:
        self.group = group
        self.value = value

    def _other(self, other) -> "Element":
        if not isinstance(other, Element):
            return NotImplemented
        if other.group != self.group:
            raise ValueError(f"{self.group!r} and {other.group!r} are different groups")
        return other

    def _new(self, value) -> "Element":
        return Element(self.group, value)

    def _additive(self) -> bool:
        return self.group.additive

    # the group operation
    def __mul__(self, other):
        if isinstance(other, int):               # P * k, same as k * P
            return self ** other if self._additive() else NotImplemented
        other = self._other(other)
        if other is NotImplemented:
            return other
        return self._new(self.group.op(self.value, other.value))

    def __add__(self, other):
        return self * other if self._additive() else NotImplemented

    def __rmul__(self, k):
        if isinstance(k, int) and self._additive():   # k * P
            return self ** k
        return NotImplemented

    def __pow__(self, k: int) -> "Element":
        return self._new(self.group.power(self.value, k))

    def __invert__(self) -> "Element":
        return self._new(self.group.inv(self.value))

    def __neg__(self):
        if not self._additive():
            raise TypeError(f"use ~g, not -g, in {self.group!r}")
        return ~self

    def __truediv__(self, other):
        other = self._other(other)
        if other is NotImplemented:
            return other
        return self * ~other

    def __sub__(self, other):
        return self / other if self._additive() else NotImplemented

    # comparing, hashing, printing
    def __eq__(self, other) -> bool:
        if isinstance(other, Element):
            return self.group == other.group and self.value == other.value
        return NotImplemented

    def __hash__(self) -> int:
        return hash((self.group, self.value))

    def __bool__(self) -> bool:
        """False for the identity (1, or the point at infinity)."""
        return self.value != self.group.identity

    def __repr__(self) -> str:
        return f"{self.group!r}({self.value!r})"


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


# secp256k1, the curve Bitcoin uses: y^2 = x^3 + 7 over F_p.
SECP256K1_P = 2**256 - 2**32 - 977
SECP256K1_A = 0
SECP256K1_B = 7
SECP256K1_G = (0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
               0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)
SECP256K1_N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
# The order is given so the curve never tries to count its 2^256 points.
SECP256K1 = EllipticCurve(SECP256K1_A, SECP256K1_B, SECP256K1_P, order=SECP256K1_N)
