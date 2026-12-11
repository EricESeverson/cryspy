from abc import ABC, abstractmethod
import secrets

from .hashes import sha256
from .number_theory import gcd, mult_inverse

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
    @abstractmethod
    def sign(self, message: str, key) -> str:
        pass

    @abstractmethod
    def verify(self, message: str, signature: str, key) -> bool:
        pass

class RSASignatureStack(SignatureStack):
    def __init__(self, mod: int, text_format: str = "hex") -> None:
        pass

class ElGamalSignatureStack(SignatureStack):
    def __init__(self, p: int, g: int, text_format: str = "hex") -> None:
        pass

class DSASignatureStack(SignatureStack):
    def __init__(self, p: int, g: int, q: int, text_format: str = "hex") -> None:
        pass
