"""Ciphers on numbers: addition, affine, exponentiation, power, RSA and ElGamal."""
from abc import ABC, abstractmethod
import secrets

from .group_protocols import elgamal_decrypt, elgamal_encrypt
from .groups import (SECP256K1, SECP256K1_G, EllipticCurve, F2nStar, Group,
                     Zp, ZpStar, _roots)
from .number_theory import mult_inverse, totient


class Cipher(ABC):
    """A cipher on numbers: encrypt and decrypt one message at a time.

    Each cipher sets self.messages, the range of numbers it can encrypt, and
    writes encrypt. A cipher that writes no decrypt gets a brute force one.
    """
    messages: range    # M, the set of messages; each cipher sets it in __init__

    @abstractmethod
    def encrypt(self, num: int, key) -> int:
        """Encrypts a singular number.

        Args:
            num: the number to encrypt.
            key: the key.

        Returns:
            The encrypted number.
        """

    # A cipher that writes no decrypt gets this brute force one.
    def decrypt(self, num: int, key) -> int:
        """Decrypts a singular number.

        Args:
            num: the number to decrypt.
            key: the key.

        Returns:
            The decrypted number.
        """
        return self.brute_force_decrypt(num, key)

    # Tries every message, about len(messages) encryptions.
    def brute_force_decrypt(self, num: int, key) -> int:
        """Decrypts num by brute force testing all possible messages"""
        for m in self.messages:
            if self.encrypt(m, key) == num:
                return m
        raise ValueError(f"no message encrypts to {num}")

    # decrypt undoes encrypt on every message, so encrypt is one-to-one.
    # With the brute force decrypt this takes about len(messages)^2 steps.
    def is_valid(self, key) -> bool:
        """
        Tests to see if a cipher is a bijection

        Args:
            key: the key

        Returns:
            True if cipher is valid, False otherwise
        """
        for m in self.messages:
            if self.decrypt(self.encrypt(m, key), key) != m:
                return False
        return True


# The two ciphers every group has. In the two groups of numbers mod n:
#
#                      Zp(n), written +             ZpStar(p), written *
#   GroupCipher        num + key  (Addition)        num * key
#   GroupPowerCipher   key * num  (Multiplication)  num^key  (Power)
#
# so the addition, multiplication and power ciphers are these two ciphers
# in Zp and ZpStar. (num * key in ZpStar is a multiplication cipher too,
# but it leaves out 0, so MultiplicationCipher uses Zp.)

class GroupCipher(Cipher):
    """Encrypts num as num * key in a group: the key is an element.

    Decrypts with the inverse: num * key^-1. In Zp this is num + key.

    Args:
        group: the group (see groups.py).
        messages: the numbers this cipher encrypts (elements of the group).
        mod: every ciphertext is less than this.
    """
    def __init__(self, group: Group, messages: range, mod: int) -> None:
        self.group = group
        self.messages = messages
        self.mod = mod

    def encrypt(self, num: int, key) -> int:
        """Returns num * key in the group."""
        return self.group.op(num, key)

    def decrypt(self, num: int, key) -> int:
        """Returns num * key^-1 in the group. Inverse of encrypt."""
        return self.group.op(num, self.group.inv(key))


class GroupPowerCipher(Cipher):
    """Encrypts num as num^key in a group: the key is an exponent.

    Decrypts by raising to key^-1 mod |G|, since num^|G| = 1; so key must
    be relatively prime to |G|. In Zp, num^key is key * num.

    Args:
        group: the group (see groups.py).
        messages: the numbers this cipher encrypts (elements of the group).
        mod: every ciphertext is less than this.
    """
    def __init__(self, group: Group, messages: range, mod: int) -> None:
        self.group = group
        self.messages = messages
        self.mod = mod

    def encrypt(self, num: int, key: int) -> int:
        """Returns num^key in the group."""
        return self.group.power(num, key)

    def decrypt(self, num: int, key: int) -> int:
        """Returns num^(key^-1 mod |G|). Inverse of encrypt."""
        return self.group.power(num, mult_inverse(key, self.group.order()))


class AdditionCipher(GroupCipher):
    """Adds the key mod mod: GroupCipher in Zp(mod).
    Messages and keys are 0, ..., mod - 1.

    Args:
        mod: the modulus.
    """
    def __init__(self, mod: int) -> None:
        super().__init__(Zp(mod), range(mod), mod)


class MultiplicationCipher(GroupPowerCipher):
    """Multiplies by the key mod mod: GroupPowerCipher in Zp(mod), since
    the power key * num in Zp is num added to itself key times.

    Messages are 0, ..., mod - 1; the key must be relatively prime to mod.

    Args:
        mod: the modulus.
    """
    def __init__(self, mod: int) -> None:
        super().__init__(Zp(mod), range(mod), mod)


# Encrypt checks the inverse exists too, so nothing gets encrypted that
# can't be decrypted.
class AffineCipher(Cipher):
    """Encrypts num as a * num + b mod mod, with key (a, b).

    a must have an inverse mod mod; encrypt raises ValueError if it does not.
    Inverses are computed once and remembered.

    Args:
        mod: the modulus.
    """

    def __init__(self, mod: int) -> None:
        self.mod = mod
        self.messages = range(mod)
        self.inverses = {}

    def _inverse(self, key_a):
        """Returns inverse. If not already calculated, calculates it.

        Args:
            key_a: the multiplicative number in the key tuple

        Returns:
            The multiplicative inverse of `key_a` mod `self.mod`
        """
        if key_a not in self.inverses:
            self.inverses[key_a] = mult_inverse(key_a, self.mod)

        return self.inverses[key_a]

    def encrypt(self, num: int, key: tuple[int, int]) -> int:
        """Returns the num encrypted using the key

        Args:
            num: the integer to encrypt
            key: a tuple (a, b)

        Returns:
            encrypted num with affine cipher applied
        """
        a, b = key
        self._inverse(a)
        return (a * num + b) % self.mod

    def decrypt(self, num: int, key: tuple[int, int]) -> int:
        """Returns the decrypted num using the key

        Args:
            num: integer to decrypt
            key: a tuple (a, b)

        Returns:
            decrypted num using affine cipher
        """
        a, b = key
        return ((num - b) * self._inverse(a)) % self.mod


# The key g is the base; messages are exponents 0, ..., mod - 2.
# When mod is a prime p, is_valid(g) exactly when g is a primitive root
# mod p.
class ExponentiationCipher(Cipher):
    """Encrypts num as key^num mod mod: the key is the base.

    Messages are the exponents 0, ..., mod - 2.

    Args:
        mod: the modulus.
    """
    def __init__(self, mod: int) -> None:
        self.mod = mod
        self.messages = range(mod - 1)

    def encrypt(self, num: int, key: int) -> int:
        """Returns key^num mod self.mod."""
        return pow(key, num, self.mod)


# The key k is the exponent; messages are bases 0, ..., mod - 1.
class PowerCipher(GroupPowerCipher):
    """Encrypts num as num^key mod mod: GroupPowerCipher in ZpStar(mod).

    Messages are the bases 0, ..., mod - 1 (0 is not in ZpStar, but
    0^key = 0 still encrypts and decrypts). The key must be relatively
    prime to p - 1.

    Args:
        mod: the modulus, a prime p.
    """
    def __init__(self, mod: int) -> None:
        super().__init__(ZpStar(mod), range(mod), mod)


# The public key is (n, e): encrypt with e, decrypt with d.
class RSACipher(Cipher):
    """RSA encryption: encrypts num as num^key mod n, where n = p * q.

    Messages are 0, ..., n - 1. block_size is the largest block size a
    CryptoStack can use with this cipher.

    Args:
        n: the modulus, a product of two primes.
    """
    def __init__(self, n: int) -> None:
        self.mod = n
        self.messages = range(n)
        self.block_size = n.bit_length() - 1

    def encrypt(self, num: int, key: int) -> int:
        """Returns num^key mod n; the key is e."""
        return pow(num, key, self.mod)

    def decrypt(self, num, decrypt_key):
        """Returns num^decrypt_key mod n; the decrypt key is d."""
        return pow(num, decrypt_key, self.mod)


def find_key(e, mod):
    """Returns the decrypt key d for e, by factoring mod (through totient)."""
    phi = totient(mod)
    return mult_inverse(e, phi)


def find_key_from_factors(e, mod, factors: list[int]):
    """Returns the decrypt key d for e, given the distinct primes of mod."""
    phi = 1
    for i in factors:
        phi *= i - 1
    phi = int(phi)
    return mult_inverse(e, phi)


class GroupElGamalCipher(Cipher):
    """ElGamal encryption in any group, as a Cipher for a CryptoStack.

    The key to encrypt is the receiver's public key A = g^a; the key to
    decrypt is their secret a. Each encryption picks a fresh random k and
    makes the pair c1 = g^k, c2 = m * A^k (elgamal_encrypt in
    group_protocols.py). A CryptoStack works with numbers, so a subclass
    says how to
        embed / unembed            turn a block number into an element and back
        to_int / from_int          turn an element into a number < size and back
    and the pair is sent as the single number to_int(c1) * size + to_int(c2):
    ciphertexts are 0, ..., size^2 - 1.

    The defaults are for groups whose elements are already numbers
    (ZpStar, F2nStar): every one does nothing.

    Args:
        group: the group, e.g. ZpStar(p) or an EllipticCurve.
        g: the base.
        messages: the block numbers that can be embedded.
        size: every element's to_int is less than this.
    """
    def __init__(self, group: Group, g, messages: range, size: int) -> None:
        self.group = group
        self.g = g
        self.messages = messages
        self.size = size
        self.mod = size * size
        # the largest block size a CryptoStack can use: 2^block_size <= len(messages)
        self.block_size = messages.stop.bit_length() - 1

    def embed(self, num: int):
        return num

    def unembed(self, m) -> int:
        return m

    def to_int(self, element) -> int:
        return element

    def from_int(self, num: int):
        return num

    def encrypt(self, num: int, key) -> int:
        """Returns to_int(c1) * size + to_int(c2); the key is the public key A."""
        c1, c2 = elgamal_encrypt(self.group, self.g, key, self.embed(num))
        return self.to_int(c1) * self.size + self.to_int(c2)

    def decrypt(self, num: int, key: int) -> int:
        """Undoes encrypt: c2 / c1^a; the key is the secret a."""
        c1, c2 = divmod(num, self.size)
        m = elgamal_decrypt(self.group, key, (self.from_int(c1), self.from_int(c2)))
        return self.unembed(m)


class ElGamalCipher(GroupElGamalCipher):
    """ElGamal encryption mod a prime p, with base g.

    The pair is sent as the single number c1 * p + c2, so ciphertexts are
    0, ..., p^2 - 1. Messages are 0, ..., p - 1 (0 is not in the group,
    but 0 * A^k = 0 still encrypts and decrypts).

    Args:
        p: the prime modulus.
        g: the base.
    """
    def __init__(self, p: int, g: int) -> None:
        super().__init__(ZpStar(p), g, range(p), p)
        self.p = p


class F2nElGamalCipher(GroupElGamalCipher):
    """ElGamal encryption in F_(2^n), elements stored as bits (see F2nStar).

    Messages are 0, ..., 2^n - 1, so a block of n bits is one element.

    Args:
        modulus: an irreducible polynomial of degree n, as bits.
        g: the base.
    """
    def __init__(self, modulus: int, g: int) -> None:
        field = F2nStar(modulus)
        super().__init__(field, g, range(2 ** field.n), 2 ** field.n)


class ECElGamalCipher(GroupElGamalCipher):
    """ElGamal encryption on an elliptic curve. Defaults to secp256k1.

    A block m becomes a point by Koblitz's trick: try x = m*K, m*K + 1, ...,
    m*K + K - 1 until x^3 + ax + b is a square, and take its root as y.
    Each try works about half the time, so all K fail with chance about
    2^-K. Going back is x // K. So messages are 0, ..., p // K - 1.

    A point is sent as 0 (infinity) or 1 + x*p + y, a number < p^2 + 1.

    Finding y is fast when p = 3 mod 4 (secp256k1); otherwise it is a
    search over all y, so keep p small.

    Args:
        E: the curve.
        G: the base point.
        tries_bits: K = 2^tries_bits tries per block.
    """
    def __init__(self, E: EllipticCurve = SECP256K1, G=SECP256K1_G,
                 tries_bits: int = 8) -> None:
        if G is None or G not in E:
            raise ValueError("G is not on the curve")
        self.K = 2 ** tries_bits
        super().__init__(E, G, range(E.p // self.K), E.p * E.p + 1)

    def embed(self, num: int):
        E = self.group
        for x in range(num * self.K, num * self.K + self.K):
            points = _roots(x, (x ** 3 + E.a * x + E.b) % E.p, E.p)
            if points:
                return points[0]
        raise ValueError(f"no point for block {num}: try a bigger tries_bits")

    def unembed(self, P) -> int:
        return P[0] // self.K

    def to_int(self, P) -> int:
        return 0 if P is None else 1 + P[0] * self.group.p + P[1]

    def from_int(self, num: int):
        return None if num == 0 else divmod(num - 1, self.group.p)
