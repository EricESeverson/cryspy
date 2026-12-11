from abc import ABC, abstractmethod
import secrets

from .hashes import sha256


class CommitmentScheme(ABC):
    """Abstract base class for cryptographic commitment schemes."""

    @abstractmethod
    def commit(self, message: str, salt: str) -> str:
        """Create a commitment to a message."""

    @abstractmethod
    def verify(self, commitment: str, message: str, salt: str) -> bool:
        """Verify that a commitment opens to a message."""


class PedersenCommitment(CommitmentScheme):
    """Pedersen commitment scheme: C = g^m * h^r mod p.

    m is sha256(message) mod (p-1) and r is the salt. g and h generate the
    same group, and nobody may know log_g(h): whoever knows it can open a
    commitment to any message they like.

    Args:
        p: the prime modulus.
        g: a generator mod p.
        h: another generator mod p with unknown log base g.
    """
    def __init__(self, p: int, g: int, h: int) -> None:
        self.p = p
        self.g = g
        self.h = h
        # every commitment is less than p, so it fits in this many hex digits
        self.hex_digits = 2 * (((p - 1).bit_length() + 7) // 8)

    def generate_salt(self) -> str:
        """A random r in [0, p-2], as hex."""
        return f"{secrets.randbelow(self.p - 1):x}"

    def commit(self, message: str, salt: str) -> str:
        """Returns g^m * h^r mod p as hex."""
        m = sha256(message) % (self.p - 1)
        r = int(salt, 16)
        c = pow(self.g, m, self.p) * pow(self.h, r, self.p) % self.p
        return f"{c:0{self.hex_digits}x}"

    def verify(self, commitment: str, message: str, salt: str) -> bool:
        """Checks that commitment opens to message with this salt."""
        return self.commit(message, salt) == commitment.lower()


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
