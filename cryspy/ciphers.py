"""Ciphers on numbers: addition, affine, exponentiation, power, RSA and ElGamal."""
from abc import ABC, abstractmethod
import secrets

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


class AdditionCipher(Cipher):
    """Adds the key mod mod. Messages and keys are 0, ..., mod - 1.

    Args:
        mod: the modulus.
    """
    def __init__(self, mod: int) -> None:
        self.mod = mod
        self.messages = range(mod)

    def encrypt(self, num: int, key: int) -> int:
        """Returns num + key mod self.mod."""
        return (num + key) % self.mod

    def decrypt(self, num: int, key: int) -> int:
        """Returns num - key mod self.mod. Inverse of encrypt."""
        return (num - key) % self.mod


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
class PowerCipher(Cipher):
    """Encrypts num as num^key mod mod: the key is the exponent.

    Messages are the bases 0, ..., mod - 1.

    Args:
        mod: the modulus, a prime p.
    """
    def __init__(self, mod: int) -> None:
        self.mod = mod
        self.messages = range(mod)

    def encrypt(self, num: int, key: int) -> int:
        """Returns num^key mod self.mod."""
        return pow(num, key, self.mod)

    def decrypt(self, num: int, key: int) -> int:
        """Undo encrypt: raise to the inverse of key mod p - 1.

        mod is a prime p, and key must be relatively prime to p - 1.
        """
        return pow(num, mult_inverse(key, self.mod - 1), self.mod)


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


class ElGamalCipher(Cipher):
    """ElGamal encryption mod a prime p, with base g.

    The key is the receiver's public key A = g^a mod p. Each encryption
    picks a fresh random k and makes the pair c1 = g^k, c2 = num * A^k
    (mod p). The pair is sent as the single number c1 * p + c2, so it
    fits in a CryptoStack: ciphertexts are 0, ..., p^2 - 1.

    Messages are 0, ..., p - 1. block_size is the largest block size a CryptoStack can use with this
    cipher.

    Args:
        p: the prime modulus.
        g: the base.
    """
    def __init__(self, p: int, g: int) -> None:
        self.p = p
        self.g = g
        self.mod = p * p
        self.messages = range(p)
        self.block_size = p.bit_length() - 1

    def encrypt(self, num: int, key: int) -> int:
        """Returns c1 * p + c2; the key is the public key A."""
        k = secrets.randbelow(self.p - 2) + 1
        c1 = pow(self.g, k, self.p)
        c2 = num * pow(key, k, self.p) % self.p
        return c1 * self.p + c2




class GGH(Cipher):
    def __init__(self, dim: int) -> None:
        self.good_basis = self.mk_good_basis(dim)
        self.bad_basis = self.mk_bad_basis(self.good_basis)

    def encrypt(self, vec, error_bound):
        # Generate a small random error
        error = self.mk_error(len(vec), error_bound)

        # Move to the lattice and add error
        return self.bad_basis @ vec + error

    def decrypt(self, vec, good_basis):
        # Express ciphertext in good basis coordinates
        vec = np.linalg.inv(good_basis) @ vec

        # Remove error by rounding
        vec = np.round(vec)

        # Recover the original lattice point
        vec = good_basis @ vec

        # Express the lattice point in the bad basis
        vec = np.linalg.solve(self.bad_basis, vec)

        return np.round(vec).astype(int)

    @staticmethod
    def mk_good_basis(dim: int):
        # Make a scaled identity matrix
        basis = 10 * dim * np.eye(dim, dtype=int)

        # Add a matrix with relatively small random values
        basis += np.random.randint(-2, 3, size=(dim, dim))

        return basis

    @staticmethod
    def mk_bad_basis(good_basis):
        # Copy the good basis so we don't modify it
        basis = good_basis.copy()
        dim = basis.shape[1]

        # Scramble using random integer column operations
        for _ in range(10 * dim):
            i, j = np.random.choice(dim, 2, replace=False)
            k = np.random.choice([-2, -1, 1, 2])

            basis[:, i] += k * basis[:, j]

        return basis

    @staticmethod
    def mk_error(dim, bound):
        return np.random.randint(-bound, bound + 1, size=dim)

        
