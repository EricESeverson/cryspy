from abc import ABC, abstractmethod
import secrets

from .hashes import sha256
from .number_theory import gcd, mult_inverse
from .stack import from_text, to_text

# TODO: Add RSA, ElGamal, DSA, ECDSA signatures


def sign_RSA(message, secret_key: int, mod: int) -> int:
    """Signs a message with RSA: sha256(message)^d mod n.

    Args:
        message: the message to sign (int, bytes, or str).
        secret_key: the private exponent d.
        mod: the RSA modulus n = p * q.

    Returns:
        The signature, an integer in [0, mod).
    """
    # The hash is 256 bits, so it is reduced mod n when n is smaller.
    return pow(sha256(message) % mod, secret_key, mod)


def verify_RSA(message, signature: int, public_key: int, mod: int) -> bool:
    """Verifies an RSA signature: checks signature^e == sha256(message) mod n.

    Args:
        message: the signed message (int, bytes, or str).
        signature: the signature from sign_RSA.
        public_key: the public exponent e.
        mod: the RSA modulus n = p * q.

    Returns:
        True if the signature is valid, False otherwise.
    """
    if not 0 <= signature < mod:
        return False
    return pow(signature, public_key, mod) == sha256(message) % mod


def sign_ElGamal(message, secret_key: int, p: int, g: int) -> tuple[int, int]:
    """Signs a message with ElGamal.

    Picks a random k with gcd(k, p-1) = 1, then
        r = g^k mod p
        s = (H - a*r) * k^-1 mod (p-1)
    where H = sha256(message) mod (p-1) and a is the secret key.

    Args:
        message: the message to sign (int, bytes, or str).
        secret_key: the secret exponent a.
        p: the prime modulus.
        g: a generator mod p.

    Returns:
        The signature (r, s).
    """
    h = sha256(message) % (p - 1)
    while True:
        k = secrets.randbelow(p - 3) + 2   # k in [2, p-2]
        if gcd(k, p - 1) != 1:
            continue
        r = pow(g, k, p)
        s = (h - secret_key * r) * mult_inverse(k, p - 1) % (p - 1)
        if s != 0:   # s = 0 would leak the secret key
            return r, s


def verify_ElGamal(message, signature: tuple[int, int], public_key: int,
                   p: int, g: int) -> bool:
    """Verifies an ElGamal signature: checks A^r * r^s == g^H mod p.

    Args:
        message: the signed message (int, bytes, or str).
        signature: the pair (r, s) from sign_ElGamal.
        public_key: A = g^a mod p.
        p: the prime modulus.
        g: a generator mod p.

    Returns:
        True if the signature is valid, False otherwise.
    """
    r, s = signature
    if not (0 < r < p and 0 < s < p - 1):
        return False
    h = sha256(message) % (p - 1)
    return pow(public_key, r, p) * pow(r, s, p) % p == pow(g, h, p)


def sign_DSA(message, secret_key: int, p: int, q: int, g: int) -> tuple[int, int]:
    """Signs a message with DSA.

    Picks a random k in [1, q-1], then
        r = (g^k mod p) mod q
        s = k^-1 * (H + x*r) mod q
    where H = sha256(message) mod q and x is the secret key.

    Args:
        message: the message to sign (int, bytes, or str).
        secret_key: the secret exponent x, in [1, q-1].
        p: the prime modulus.
        q: a prime dividing p-1; the order of g.
        g: an element of order q mod p.

    Returns:
        The signature (r, s).
    """
    h = sha256(message) % q
    while True:
        k = secrets.randbelow(q - 1) + 1   # k in [1, q-1]
        r = pow(g, k, p) % q
        if r == 0:
            continue
        s = mult_inverse(k, q) * (h + secret_key * r) % q
        if s != 0:
            return r, s


def verify_DSA(message, signature: tuple[int, int], public_key: int,
               p: int, q: int, g: int) -> bool:
    """Verifies a DSA signature.

    With w = s^-1 mod q, u1 = H*w mod q, u2 = r*w mod q, checks
        (g^u1 * y^u2 mod p) mod q == r.

    Args:
        message: the signed message (int, bytes, or str).
        signature: the pair (r, s) from sign_DSA.
        public_key: y = g^x mod p.
        p: the prime modulus.
        q: the order of g.
        g: an element of order q mod p.

    Returns:
        True if the signature is valid, False otherwise.
    """
    r, s = signature
    if not (0 < r < q and 0 < s < q):
        return False
    h = sha256(message) % q
    w = mult_inverse(s, q)
    u1 = h * w % q
    u2 = r * w % q
    return pow(g, u1, p) * pow(public_key, u2, p) % p % q == r



class SignatureStack(ABC):
    """Signs messages and writes the signature as text (hex or base64).

    A signature is one or more ints, each less than self.mod. Every int
    takes the same number of bytes, so verify can cut the text back up:
    for a two-int signature the first half is one int, the second half
    the other (like CryptoStack.send and receive).

    Subclasses set self.mod, self.text_format and self.num_ints, and
    write sign_ints and verify_ints.
    """
    mod: int          # every signature int is less than this
    text_format: str  # "hex" or "base64"
    num_ints: int     # how many ints make up one signature

    @property
    def bytes_per_int(self) -> int:
        return ((self.mod - 1).bit_length() + 7) // 8

    @abstractmethod
    def sign_ints(self, message, key) -> tuple[int, ...]:
        """Signs message, returning the signature as a tuple of ints."""

    @abstractmethod
    def verify_ints(self, message, ints: tuple[int, ...], key) -> bool:
        """Checks a signature given as a tuple of ints."""

    def sign(self, message: str, key) -> str:
        """Signs message with the secret key and returns the signature as text."""
        ints = self.sign_ints(message, key)
        data = b"".join(num.to_bytes(self.bytes_per_int, "big") for num in ints)
        return to_text(data, self.text_format)

    def verify(self, message: str, signature: str, key) -> bool:
        """Reads signature text made by sign and checks it with the public key."""
        try:
            data = from_text(signature, self.text_format)
        except ValueError:
            return False
        n = self.bytes_per_int
        if len(data) != n * self.num_ints:
            return False
        ints = tuple(int.from_bytes(data[k:k + n], "big")
                     for k in range(0, len(data), n))
        return self.verify_ints(message, ints, key)


class RSASignatureStack(SignatureStack):
    """RSA signatures mod n. Sign with d, verify with e."""
    def __init__(self, mod: int, text_format: str = "hex") -> None:
        self.mod = mod
        self.text_format = text_format
        self.num_ints = 1

    def sign_ints(self, message, key: int) -> tuple[int]:
        return (sign_RSA(message, key, self.mod),)

    def verify_ints(self, message, ints, key: int) -> bool:
        return verify_RSA(message, ints[0], key, self.mod)


class ElGamalSignatureStack(SignatureStack):
    """ElGamal signatures mod the prime p with generator g.
    Sign with a, verify with A = g^a mod p."""
    def __init__(self, p: int, g: int, text_format: str = "hex") -> None:
        self.p = p
        self.g = g
        self.mod = p   # r < p and s < p-1
        self.text_format = text_format
        self.num_ints = 2

    def sign_ints(self, message, key: int) -> tuple[int, int]:
        return sign_ElGamal(message, key, self.p, self.g)

    def verify_ints(self, message, ints, key: int) -> bool:
        return verify_ElGamal(message, ints, key, self.p, self.g)


class DSASignatureStack(SignatureStack):
    """DSA signatures with prime p, g of order q, q a prime dividing p-1.
    Sign with x, verify with y = g^x mod p."""
    def __init__(self, p: int, g: int, q: int, text_format: str = "hex") -> None:
        self.p = p
        self.g = g
        self.q = q
        self.mod = q   # r, s < q
        self.text_format = text_format
        self.num_ints = 2

    def sign_ints(self, message, key: int) -> tuple[int, int]:
        return sign_DSA(message, key, self.p, self.q, self.g)

    def verify_ints(self, message, ints, key: int) -> bool:
        return verify_DSA(message, ints, key, self.p, self.q, self.g)
