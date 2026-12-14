from abc import ABC, abstractmethod
import secrets

from .hashes import sha256
from .number_theory import gcd, is_prime_miller_rabin, mult_inverse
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



def random_prime(bits: int) -> int:
    """A random prime with exactly this many bits (Miller-Rabin, 40 rounds)."""
    while True:
        # top bit set so it has the full length, bottom bit set so it is odd
        n = secrets.randbits(bits) | (1 << (bits - 1)) | 1
        if is_prime_miller_rabin(n, 40):
            return n


# Elliptic curve y^2 = x^3 + a*x + b mod p. Points are (x, y) tuples;
# None is the point at infinity (the identity).

def ec_add(P, Q, a: int, p: int):
    """Adds two points on the curve y^2 = x^3 + a*x + b mod p."""
    if P is None:
        return Q
    if Q is None:
        return P
    x1, y1 = P
    x2, y2 = Q
    if x1 == x2 and (y1 + y2) % p == 0:
        return None   # P + (-P) = infinity
    if P == Q:
        slope = (3 * x1 * x1 + a) * mult_inverse(2 * y1 % p, p) % p
    else:
        slope = (y2 - y1) * mult_inverse((x2 - x1) % p, p) % p
    x3 = (slope * slope - x1 - x2) % p
    y3 = (slope * (x1 - x3) - y1) % p
    return x3, y3


def ec_mul(k: int, P, a: int, p: int):
    """Computes k*P by double-and-add."""
    result = None
    addend = P
    while k > 0:
        if k & 1:
            result = ec_add(result, addend, a, p)
        addend = ec_add(addend, addend, a, p)
        k >>= 1
    return result


def on_curve(P, a: int, b: int, p: int) -> bool:
    """True iff P is on y^2 = x^3 + a*x + b mod p (infinity counts)."""
    if P is None:
        return True
    x, y = P
    return (y * y - (x * x * x + a * x + b)) % p == 0


def sign_ECDSA(message, secret_key: int, a: int, p: int,
               G: tuple[int, int], n: int) -> tuple[int, int]:
    """Signs a message with ECDSA.

    Picks a random k in [1, n-1], then
        r = x-coordinate of k*G, mod n
        s = k^-1 * (H + d*r) mod n
    where H = sha256(message) mod n and d is the secret key.

    Args:
        message: the message to sign (int, bytes, or str).
        secret_key: the secret scalar d, in [1, n-1].
        a: the curve coefficient a in y^2 = x^3 + a*x + b.
        p: the prime field modulus.
        G: the base point.
        n: the (prime) order of G.

    Returns:
        The signature (r, s).
    """
    h = sha256(message) % n
    while True:
        k = secrets.randbelow(n - 1) + 1   # k in [1, n-1]
        r = ec_mul(k, G, a, p)[0] % n
        if r == 0:
            continue
        s = mult_inverse(k, n) * (h + secret_key * r) % n
        if s != 0:
            return r, s


def verify_ECDSA(message, signature: tuple[int, int], public_key,
                 a: int, p: int, G: tuple[int, int], n: int) -> bool:
    """Verifies an ECDSA signature.

    With w = s^-1 mod n, u1 = H*w mod n, u2 = r*w mod n, checks
        x-coordinate of (u1*G + u2*Q), mod n, == r.

    Args:
        message: the signed message (int, bytes, or str).
        signature: the pair (r, s) from sign_ECDSA.
        public_key: the point Q = d*G.
        a: the curve coefficient a in y^2 = x^3 + a*x + b.
        p: the prime field modulus.
        G: the base point.
        n: the (prime) order of G.

    Returns:
        True if the signature is valid, False otherwise.
    """
    r, s = signature
    if not (0 < r < n and 0 < s < n):
        return False
    h = sha256(message) % n
    w = mult_inverse(s, n)
    u1 = h * w % n
    u2 = r * w % n
    X = ec_add(ec_mul(u1, G, a, p), ec_mul(u2, public_key, a, p), a, p)
    if X is None:
        return False
    return X[0] % n == r


# secp256k1, the curve Bitcoin uses: y^2 = x^3 + 7 over F_p.
SECP256K1_P = 2**256 - 2**32 - 977
SECP256K1_A = 0
SECP256K1_B = 7
SECP256K1_G = (0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
               0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)
SECP256K1_N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141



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

    @staticmethod
    def generate_keys(bits: int = 2048, e: int = 65537) -> tuple[int, int, int]:
        """Makes a new RSA key pair.

        Args:
            bits: the size of n; p and q get bits // 2 bits each.
            e: the public exponent.

        Returns:
            (n, d, e): the modulus, the secret key and the public key.
            Make the stack with RSASignatureStack(n).
        """
        while True:
            p = random_prime(bits // 2)
            q = random_prime(bits - bits // 2)
            phi = (p - 1) * (q - 1)
            if p != q and gcd(e, phi) == 1:
                return p * q, mult_inverse(e, phi), e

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

    @staticmethod
    def generate_params(bits: int = 256) -> tuple[int, int]:
        """Makes a safe prime p = 2q + 1 (q prime) and a generator g mod p.

        With p - 1 = 2q, g generates iff g^2 != 1 and g^q != 1 mod p.
        Safe primes are slow to find: a few seconds at 256 bits, much
        longer at 1024+.

        Returns:
            (p, g). Make the stack with ElGamalSignatureStack(p, g).
        """
        while True:
            q = random_prime(bits - 1)
            p = 2 * q + 1
            if is_prime_miller_rabin(p, 40):
                break
        for g in range(2, p):
            if pow(g, 2, p) != 1 and pow(g, q, p) != 1:
                return p, g

    def generate_keys(self) -> tuple[int, int]:
        """Makes a new key pair (a, A = g^a mod p): (secret, public)."""
        a = secrets.randbelow(self.p - 3) + 2   # a in [2, p-2]
        return a, pow(self.g, a, self.p)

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

    @staticmethod
    def generate_params(p_bits: int = 1024, q_bits: int = 160) -> tuple[int, int, int]:
        """Makes DSA parameters: primes p and q with q | p - 1, and g of order q.

        Returns:
            (p, g, q), in the order DSASignatureStack takes them.
        """
        q = random_prime(q_bits)
        while True:
            # p = k*q + 1 with p_bits bits
            k = secrets.randbits(p_bits - q_bits) | (1 << (p_bits - q_bits - 1))
            k += k % 2   # k even, so p is odd
            p = k * q + 1
            if p.bit_length() == p_bits and is_prime_miller_rabin(p, 40):
                break
        h = 2
        while True:
            g = pow(h, (p - 1) // q, p)   # g^q = h^(p-1) = 1, so order q
            if g != 1:
                return p, g, q
            h += 1

    def generate_keys(self) -> tuple[int, int]:
        """Makes a new key pair (x, y = g^x mod p): (secret, public)."""
        x = secrets.randbelow(self.q - 1) + 1   # x in [1, q-1]
        return x, pow(self.g, x, self.p)

    def sign_ints(self, message, key: int) -> tuple[int, int]:
        return sign_DSA(message, key, self.p, self.q, self.g)

    def verify_ints(self, message, ints, key: int) -> bool:
        return verify_DSA(message, ints, key, self.p, self.q, self.g)


class ECDSASignatureStack(SignatureStack):
    """ECDSA signatures on y^2 = x^3 + a*x + b mod p, base point G of
    prime order n. Defaults to secp256k1, Bitcoin's curve.
    Sign with d, verify with the point Q = d*G."""
    def __init__(self, a: int = SECP256K1_A, b: int = SECP256K1_B,
                 p: int = SECP256K1_P, G: tuple[int, int] = SECP256K1_G,
                 n: int = SECP256K1_N, text_format: str = "hex") -> None:
        if not on_curve(G, a, b, p):
            raise ValueError("G is not on the curve")
        self.a = a
        self.b = b
        self.p = p
        self.G = G
        self.n = n
        self.mod = n   # r, s < n
        self.text_format = text_format
        self.num_ints = 2

    def generate_keys(self) -> tuple[int, tuple[int, int]]:
        """Makes a new key pair (d, Q = d*G): (secret, public)."""
        d = secrets.randbelow(self.n - 1) + 1   # d in [1, n-1]
        return d, ec_mul(d, self.G, self.a, self.p)

    def sign_ints(self, message, key: int) -> tuple[int, int]:
        return sign_ECDSA(message, key, self.a, self.p, self.G, self.n)

    def verify_ints(self, message, ints, key) -> bool:
        # a public key off the curve could fake signatures (invalid curve attack)
        if key is None or not on_curve(key, self.a, self.b, self.p):
            return False
        return verify_ECDSA(message, ints, key, self.a, self.p, self.G, self.n)
