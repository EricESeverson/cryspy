"""Elliptic curves and F_(2^n) as groups (see groups.py), and ElGamal in them.

    F2nStar(modulus)           the nonzero elements of F_(2^n), times
    EllipticCurve(a, b, p)     the points of y^2 = x^3 + ax + b over F_p, plus

Each is a Group, so the dlogs in group_dlog.py, Diffie-Hellman and ElGamal
in group_protocols.py, cryspy.dlog(g, h, G), ElGamalCipher(G, g) and a
CryptoStack all run on them with no curve-specific code.

On a curve the operation is written +: op(P, Q) is P + Q and power(P, k)
is kP. A point is a tuple (x, y); the point at infinity is None.

Each is also a message space (spaces.py):

    F2nStar      the block number n is carried as the element n + 1
                 (0 is not in the group), as in ZpStar
    EllipticCurve  the block m is carried by a point with x = m*K + j,
                 0 <= j < K (Koblitz's trick, see EllipticCurve.embed)

Also here: count_points and hasse_candidates (the number of points), and
the curve secp256k1 that Bitcoin uses.
"""

from .ciphers import ElGamalCipher
from .groups import Group
from .number_theory import isqrt


class F2nStar(Group):
    """The nonzero elements of F_(2^n), under multiplication.

    An element is a polynomial over F_2 stored as the bits of an int:
    0b1011 is x^3 + x + 1. Multiplication is mod an irreducible modulus
    of degree n, for example 0b100011011 = x^8 + x^4 + x^3 + x + 1 (AES).

    As a message space the block number n is carried as the element n + 1,
    so a block has n - 1 bits.

    Args:
        modulus: an irreducible polynomial of degree n, as bits.
    """
    def __init__(self, modulus: int) -> None:
        self.modulus = modulus
        self.n = modulus.bit_length() - 1
        self.identity = 1
        # the blocks 0, ..., 2**bits - 1 become 1, ..., 2**bits, all below 2^n
        self.bits = self.n - 1
        # every element is below 2^n, so it fits in this many bytes
        self.nbytes = (self.n + 7) // 8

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

    def embed(self, n: int) -> int:
        """The block number n as the element n + 1 (0 is not in the group)."""
        return n + 1

    def unembed(self, a: int) -> int:
        """The block number carried by a: a - 1. Undoes embed."""
        return a - 1

    def to_bytes(self, a: int) -> bytes:
        """a's bits as nbytes bytes, high byte first."""
        return a.to_bytes(self.nbytes, "big")

    def from_bytes(self, data: bytes) -> int:
        """The element written by to_bytes."""
        return int.from_bytes(data, "big")

    def __contains__(self, a) -> bool:
        return isinstance(a, int) and 0 < a < 2 ** self.n

    def __iter__(self):
        """for a in F2nStar: 1, 2, ..., 2^n - 1."""
        return iter(range(1, 2 ** self.n))

    def _key(self) -> tuple:
        return (self.modulus,)

    def __repr__(self) -> str:
        return f"F2nStar(modulus={bin(self.modulus)})"


class EllipticCurve(Group):
    """The points of y^2 = x^3 + ax + b over F_p, under point addition.

    A point is a tuple (x, y); the point at infinity is None.
    The operation is written +, so power(P, k) is kP.

    As a message space, a block m becomes a point by Koblitz's trick (see
    embed), with K = 2^tries_bits tries per block, so the blocks are
    0, ..., p // K - 1. A point is sent as the number 0 (infinity) or
    1 + x*p + y (see to_int).

    Args:
        a, b: the curve's coefficients.
        p: the prime of the field.
        order: the number of points, if known. If not, order() counts them
            (about p steps, fine for p up to about 10^7).
        tries_bits: K = 2^tries_bits tries per block when embedding.
    """
    additive = True

    def __init__(self, a: int, b: int, p: int, order: int | None = None,
                 tries_bits: int = 8) -> None:
        self.a, self.b, self.p = a, b, p
        self._order = order
        self.identity = None
        self.tries_bits = tries_bits
        self.K = 2 ** tries_bits
        # 2**bits <= p // K, so every block below 2**bits has its K tries below p
        self.bits = (p // self.K).bit_length() - 1
        # to_int is at most p^2, so a point fits in this many bytes
        self.nbytes = ((p * p).bit_length() + 7) // 8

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

    # the message space: Koblitz's embedding, and points as numbers

    def embed(self, num: int):
        """The block num as a point, by Koblitz's trick: try x = num*K,
        num*K + 1, ..., num*K + K - 1 until x^3 + ax + b is a square, and
        take its root as y. Each try works about half the time, so all K
        fail with chance about 2^-K.

        Finding y is fast when p = 3 mod 4 (secp256k1); otherwise it is a
        search over all y, so keep p small.

        Raises:
            ValueError: if none of the K tries is on the curve.
        """
        for x in range(num * self.K, num * self.K + self.K):
            points = _roots(x, (x ** 3 + self.a * x + self.b) % self.p, self.p)
            if points:
                return points[0]
        raise ValueError(f"no point for block {num}: try a bigger tries_bits")

    def unembed(self, P) -> int:
        """The block carried by P: x // K. Undoes embed."""
        return P[0] // self.K

    def to_int(self, P) -> int:
        """P as a number: 0 for infinity, else 1 + x*p + y (at most p^2)."""
        return 0 if P is None else 1 + P[0] * self.p + P[1]

    def from_int(self, num: int):
        """The point written by to_int."""
        return None if num == 0 else divmod(num - 1, self.p)

    def to_bytes(self, P) -> bytes:
        """to_int(P) as nbytes bytes, high byte first."""
        return self.to_int(P).to_bytes(self.nbytes, "big")

    def from_bytes(self, data: bytes):
        """The point written by to_bytes."""
        return self.from_int(int.from_bytes(data, "big"))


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


class F2nElGamalCipher(ElGamalCipher):
    """ElGamal encryption in F_(2^n), elements stored as bits (see F2nStar):
    ElGamalCipher(F2nStar(modulus), g).

    A block of n - 1 bits is one element (the block n is the element n + 1).

    Args:
        modulus: an irreducible polynomial of degree n, as bits.
        g: the base.
    """
    def __init__(self, modulus: int, g: int) -> None:
        super().__init__(F2nStar(modulus), g)


class ECElGamalCipher(ElGamalCipher):
    """ElGamal encryption on an elliptic curve: ElGamalCipher(E, G).
    Defaults to secp256k1.

    A block becomes a point by Koblitz's trick (EllipticCurve.embed), with
    K = 2^tries_bits tries per block, so the blocks are 0, ..., p // K - 1.

    Args:
        E: the curve.
        G: the base point.
        tries_bits: K = 2^tries_bits tries per block.
    """
    def __init__(self, E: EllipticCurve = SECP256K1, G=SECP256K1_G,
                 tries_bits: int = 8) -> None:
        if G is None or G not in E:
            raise ValueError("G is not on the curve")
        if tries_bits != E.tries_bits:
            # the same curve (equal as a group), embedding with K = 2^tries_bits
            E = EllipticCurve(E.a, E.b, E.p, E._order, tries_bits)
        super().__init__(E, G)
