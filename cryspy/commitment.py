from abc import ABC, abstractmethod
import secrets

from .elliptic import SECP256K1, SECP256K1_G, SECP256K1_N, EllipticCurve, EllipticPoint
from .groups import Group, ZpStar
from .hashes import sha256


class CommitmentScheme(ABC):
    """Abstract base class for cryptographic commitment schemes."""

    @abstractmethod
    def commit(self, message: str, salt: str) -> str:
        """Create a commitment to a message."""

    @abstractmethod
    def verify(self, commitment: str, message: str, salt: str) -> bool:
        """Verify that a commitment opens to a message."""


class GroupPedersenCommitment(CommitmentScheme):
    """Pedersen commitment in any group: C = g^m * h^r.

    m is sha256(message) mod n and r is the salt. g and h generate the
    same group of order n, and nobody may know log_g(h): whoever knows it
    can open a commitment to any message they like.

    Subclasses write to_hex, which writes a group element as text.

    Args:
        group: the group, e.g. ZpStar(p) or an EllipticCurve.
        g, h: the two generators.
        n: the order of g and h.
    """
    def __init__(self, group: Group, g, h, n: int) -> None:
        self.group = group
        self.g = g
        self.h = h
        self.n = n
        # as Elements, so commit can write g ** m * h ** r
        # (this also checks that g and h are in the group)
        self._g = group(g)
        self._h = group(h)

    @abstractmethod
    def to_hex(self, element) -> str:
        """Writes a group element as hex."""

    def generate_salt(self) -> str:
        """A random r in [0, n-1], as hex."""
        return f"{secrets.randbelow(self.n):x}"

    def commit(self, message: str, salt: str) -> str:
        """Returns g^m * h^r as hex."""
        m = sha256(message) % self.n
        r = int(salt, 16)
        C = self._g ** m * self._h ** r
        return self.to_hex(C.value)

    def verify(self, commitment: str, message: str, salt: str) -> bool:
        """Checks that commitment opens to message with this salt."""
        return self.commit(message, salt) == commitment.lower()


class PedersenCommitment(GroupPedersenCommitment):
    """Pedersen commitment mod a prime: C = g^m * h^r mod p.

    Args:
        p: the prime modulus.
        g: a generator mod p.
        h: another generator mod p with unknown log base g.
    """
    def __init__(self, p: int, g: int, h: int) -> None:
        super().__init__(ZpStar(p), g, h, p - 1)
        self.p = p
        # every commitment is less than p, so it fits in this many hex digits
        self.hex_digits = 2 * (((p - 1).bit_length() + 7) // 8)

    def to_hex(self, c: int) -> str:
        return f"{c:0{self.hex_digits}x}"


def hash_to_point(E: EllipticCurve, label: str) -> EllipticPoint:
    """A point on E that nobody knows the log of.

    Hashes label (with a counter) to an x-coordinate until x^3 + ax + b is
    a square, then takes its square root as y. Anyone can rerun this and
    see there was no room to pick a point with a known log.
    Needs p = 3 mod 4, as secp256k1 has, so y = r^((p+1)/4).
    """
    p = E.p
    counter = 0
    while True:
        x = sha256(f"{label}:{counter}") % p
        r = (x ** 3 + E.a * x + E.b) % p
        y = pow(r, (p + 1) // 4, p)
        if y * y % p == r:
            return E.point(x, y)
        counter += 1


class ECPedersenCommitment(GroupPedersenCommitment):
    """Pedersen commitment on an elliptic curve: C = mG + rH.

    Defaults to secp256k1, with H from hash_to_point so nobody knows its
    log. The commitment is written as a compressed point: 02 or 03 (y
    even or odd) and then x, which is 66 hex digits on secp256k1.

    Args:
        E: the curve.
        G: a base point of prime order n.
        n: the order of G.
        H: a second point, with unknown log base G.
    """
    def __init__(self, E: EllipticCurve = SECP256K1, G=SECP256K1_G,
                 n: int = SECP256K1_N, H=None) -> None:
        if H is None:
            H = hash_to_point(E, "cryspy Pedersen H")
        super().__init__(E, G, H, n)
        self.hex_digits = 2 * ((E.p.bit_length() + 7) // 8)

    def to_hex(self, P: EllipticPoint) -> str:
        if P.is_infinity():
            return "00"   # the point at infinity
        x, y = P.X, P.Y
        return f"{2 + (y & 1):02x}{x:0{self.hex_digits}x}"


class HashCommitment(CommitmentScheme):
    """Hash-based commitment scheme: C = sha256(salt + message).

    The random salt hides the message: without it, anyone could hash
    guesses until one matched.

    Args:
        salt_bytes: how many random bytes go in a salt.
    """
    def __init__(self, salt_bytes: int = 16) -> None:
        self.salt_bytes = salt_bytes

    def generate_salt(self) -> str:
        """salt_bytes random bytes, as hex."""
        return secrets.token_hex(self.salt_bytes)

    def commit(self, message: str, salt: str) -> str:
        """Returns sha256(salt + message) as 64 hex digits."""
        return f"{sha256(salt + message):064x}"

    def verify(self, commitment: str, message: str, salt: str) -> bool:
        """Checks that commitment opens to message with this salt."""
        return self.commit(message, salt) == commitment.lower()
