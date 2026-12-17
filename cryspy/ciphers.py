"""Ciphers: addition, multiplication, affine, exponentiation, power, RSA and
ElGamal, plus the two ciphers every group has.

Every cipher names two spaces (spaces.py):

    message_space       what encrypt takes: Zn(26) for the addition cipher mod 26
    ciphertext_space    what encrypt gives back: pairs of elements for ElGamal

That is all a CryptoStack needs to know about a cipher, so the same stack
runs every cipher here, and any cipher written later.

The old names still work: cipher.messages is the message space (iterate it,
or ask `m in cipher.messages`), and cipher.mod is the modulus of ciphers on
numbers mod n. A cipher written the old way, setting self.messages to a
range(n) and self.mod, still works in a CryptoStack.
"""
from abc import ABC, abstractmethod

from .group_protocols import elgamal_decrypt, elgamal_encrypt
from .groups import Group
from .integer_groups import Zn, ZpStar
from .number_theory import mult_inverse, totient
from .spaces import Pair, Space


def _space_from_range(r: range) -> Space:
    """The space for an old-style `messages = range(n)`: Zn(n)."""
    if r.start != 0 or r.step != 1:
        raise ValueError("messages must be range(n); for anything else set message_space")
    return Zn(r.stop)


class Cipher(ABC):
    """A cipher: encrypt and decrypt one message at a time.

    Each cipher sets self.message_space and self.ciphertext_space in
    __init__ and writes encrypt. A cipher that writes no decrypt gets a
    brute force one, which tries every message.

    Attributes:
        message_space: the messages (see spaces.py).
        ciphertext_space: the ciphertexts.
        messages: the old name for message_space. Setting it to range(n)
            sets message_space to Zn(n).
    """
    message_space: Space

    # ---- the old names, so ciphers written before v0.8.0 keep working ----

    @property
    def messages(self):
        """The message space. Iterate it, or test `m in cipher.messages`."""
        return self.message_space

    @messages.setter
    def messages(self, r: range) -> None:
        """An old cipher sets messages = range(n): that is Zn(n)."""
        self.message_space = _space_from_range(r)

    @property
    def ciphertext_space(self) -> Space:
        """The ciphertext space. An old cipher that only set self.mod has
        ciphertexts 0, ..., mod - 1, which is Zn(mod)."""
        if "_ciphertext_space" in self.__dict__:
            return self.__dict__["_ciphertext_space"]
        return Zn(self.mod)

    @ciphertext_space.setter
    def ciphertext_space(self, space: Space) -> None:
        self.__dict__["_ciphertext_space"] = space

    # ---- encrypting and decrypting ----

    @abstractmethod
    def encrypt(self, num, key):
        """Encrypts one message.

        Args:
            num: the message, an element of message_space.
            key: the key.

        Returns:
            The ciphertext, an element of ciphertext_space.
        """

    def decrypt(self, num, key):
        """Decrypts one ciphertext. A cipher that writes no decrypt gets
        this one, which tries every message (see brute_force_decrypt).

        Args:
            num: the ciphertext.
            key: the key.

        Returns:
            The message.
        """
        return self.brute_force_decrypt(num, key)

    def brute_force_decrypt(self, num, key):
        """Decrypts num by encrypting every message until one matches.

        About len(messages) encryptions, so small message spaces only.
        """
        for m in self.message_space:
            if self.encrypt(m, key) == num:
                return m
        raise ValueError(f"no message encrypts to {num}")

    def is_valid(self, key) -> bool:
        """Does decrypt undo encrypt on every message? Then encrypt is
        one-to-one, and the key is a good key.

        With the brute force decrypt this takes about len(messages)^2 steps.

        Args:
            key: the key.

        Returns:
            True if every message comes back, False otherwise.
        """
        for m in self.message_space:
            if self.decrypt(self.encrypt(m, key), key) != m:
                return False
        return True


# The two ciphers every group has. In the two groups of numbers mod n:
#
#                      Zn(n), written +             ZpStar(p), written *
#   GroupCipher        num + key  (Addition)        num * key
#   GroupPowerCipher   key * num  (Multiplication)  num^key  (Power)
#
# so the addition, multiplication and power ciphers are these two ciphers
# in Zn and ZpStar. (num * key in ZpStar is a multiplication cipher too,
# but it leaves out 0, so MultiplicationCipher uses Zn.)

class GroupCipher(Cipher):
    """Encrypts num as num * key in a group: the key is an element.

    Decrypts with the inverse: num * key^-1. In Zn this is num + key, the
    addition cipher. Messages and ciphertexts are the group's elements.

    Args:
        group: the group (see groups.py).
    """

    def __init__(self, group: Group) -> None:
        self.group = group
        self.message_space = group
        self.ciphertext_space = group

    def encrypt(self, num, key):
        """Returns num * key in the group."""
        return self.group.op(num, key)

    def decrypt(self, num, key):
        """Returns num * key^-1 in the group. Undoes encrypt."""
        return self.group.op(num, self.group.inv(key))


class GroupPowerCipher(Cipher):
    """Encrypts num as num^key in a group: the key is an exponent.

    Decrypts by raising to key^-1 mod |G|, since num^|G| = 1; so key must
    be relatively prime to |G|. In Zn, num^key is key * num, the
    multiplication cipher. Messages and ciphertexts are the group's elements.

    Args:
        group: the group (see groups.py).
    """

    def __init__(self, group: Group) -> None:
        self.group = group
        self.message_space = group
        self.ciphertext_space = group

    def encrypt(self, num, key: int):
        """Returns num^key in the group."""
        return self.group.power(num, key)

    def decrypt(self, num, key: int):
        """Returns num^(key^-1 mod |G|). Undoes encrypt.

        Raises:
            ValueError: if key has no inverse mod |G|.
        """
        return self.group.power(num, mult_inverse(key, self.group.order()))


class AdditionCipher(GroupCipher):
    """Adds the key mod n: GroupCipher in Zn(n).

    AdditionCipher(26) is the Unit 1 cipher on 0, ..., 25. Give it a group
    instead, AdditionCipher(G), and it is GroupCipher in G.

    Args:
        mod: the modulus n, or a group.
    """

    def __init__(self, mod) -> None:
        if isinstance(mod, Group):
            super().__init__(mod)
            return
        super().__init__(Zn(mod))
        self.mod = mod


class MultiplicationCipher(GroupPowerCipher):
    """Multiplies by the key mod n: GroupPowerCipher in Zn(n), since the
    power key * num in Zn is num added to itself key times.

    Messages are 0, ..., n - 1; the key must be relatively prime to n.

    Args:
        mod: the modulus n.
    """

    def __init__(self, mod: int) -> None:
        super().__init__(Zn(mod))
        self.mod = mod


class AffineCipher(Cipher):
    """Encrypts num as a * num + b mod n, with key (a, b).

    a must have an inverse mod n; encrypt raises ValueError if it does not,
    so nothing gets encrypted that cannot be decrypted. Inverses are
    computed once and remembered. Messages and ciphertexts are Zn(n).

    Args:
        mod: the modulus n.
    """

    def __init__(self, mod: int) -> None:
        self.mod = mod
        self.message_space = Zn(mod)
        self.ciphertext_space = Zn(mod)
        self.inverses = {}

    def _inverse(self, key_a):
        """The inverse of key_a mod n, computed the first time it is needed.

        Args:
            key_a: the multiplier a in the key (a, b).

        Returns:
            a^-1 mod n.
        """
        if key_a not in self.inverses:
            self.inverses[key_a] = mult_inverse(key_a, self.mod)
        return self.inverses[key_a]

    def encrypt(self, num: int, key: tuple[int, int]) -> int:
        """Returns a * num + b mod n.

        Args:
            num: the message.
            key: a tuple (a, b).

        Returns:
            The ciphertext.
        """
        a, b = key
        # checks that a has an inverse, so the ciphertext can be decrypted
        self._inverse(a)
        return (a * num + b) % self.mod

    def decrypt(self, num: int, key: tuple[int, int]) -> int:
        """Returns (num - b) * a^-1 mod n. Undoes encrypt.

        Args:
            num: the ciphertext.
            key: a tuple (a, b).

        Returns:
            The message.
        """
        a, b = key
        return ((num - b) * self._inverse(a)) % self.mod


class ExponentiationCipher(Cipher):
    """Encrypts num as key^num mod n: the key is the base.

    Messages are the exponents 0, ..., n - 2 (Zn(n - 1)); ciphertexts are
    numbers mod n (Zn(n)). When n is a prime p, is_valid(g) exactly when g
    is a primitive root mod p. There is no decrypt to write here that is
    faster than a discrete log, so decrypt is the brute force one.

    Args:
        mod: the modulus n.
    """

    def __init__(self, mod: int) -> None:
        self.mod = mod
        self.message_space = Zn(mod - 1)
        self.ciphertext_space = Zn(mod)

    def encrypt(self, num: int, key: int) -> int:
        """Returns key^num mod n."""
        return pow(key, num, self.mod)


class PowerCipher(GroupPowerCipher):
    """Encrypts num as num^key mod p: GroupPowerCipher in ZpStar(p).

    PowerCipher(p): messages are 0, ..., p - 1 (Zn(p)). 0 is not in ZpStar,
    but 0^key = 0 still encrypts and decrypts, and keeping it means the
    messages are the same as before v0.8.0. The key must be relatively
    prime to p - 1.

    Give it a group instead, PowerCipher(G), and it is GroupPowerCipher in G.

    Args:
        mod: the prime p, or a group.
    """

    def __init__(self, mod) -> None:
        if isinstance(mod, Group):
            super().__init__(mod)
            return
        # the arithmetic is ZpStar's (Python's pow); the messages also
        # include 0, so the spaces are Zn(p)
        super().__init__(ZpStar(mod))
        self.mod = mod
        self.message_space = Zn(mod)
        self.ciphertext_space = Zn(mod)


class RSACipher(Cipher):
    """RSA: encrypts num as num^key mod n, where n = p * q.

    The public key is (n, e): encrypt with e, decrypt with d. Messages and
    ciphertexts are 0, ..., n - 1 (Zn(n)). block_size is the largest block
    size a CryptoStack can use with this cipher.

    Args:
        n: the modulus, a product of two primes.
    """

    def __init__(self, n: int) -> None:
        self.mod = n
        self.message_space = Zn(n)
        self.ciphertext_space = Zn(n)
        self.block_size = self.message_space.bits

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
    """ElGamal encryption in any group, with base g.

    The key to encrypt is the receiver's public key A = g^a; the key to
    decrypt is their secret a. Each encryption picks a fresh random k and
    makes the pair (c1, c2) = (g^k, m A^k), so the same message encrypts
    differently each time.

    Messages are the group's elements, and ciphertexts are pairs of them
    (Pair(G, G)). In a CryptoStack a block number n is carried as the
    element G.embed(n): in ZpStar(p) that is n + 1, since 0 is not in the
    group.

    ElGamalCipher(p, g) means ElGamalCipher(ZpStar(p), g).

    Before v0.8.0 the pair was sent as the single number c1 * p + c2 and
    0 was a message. Both changed: the pair is now a pair.

    Args:
        group: the group, or a prime p for ZpStar(p).
        g: the base, an element of the group.
    """

    def __init__(self, group, g) -> None:
        if not isinstance(group, Group):
            group = ZpStar(group)
            # the old attribute, for code that reads cipher.p
            self.p = group.p
        self.group = group
        self.g = g
        self.message_space = group
        self.ciphertext_space = Pair(group, group)
        # the largest block size a CryptoStack can use with this cipher
        self.block_size = group.bits

    def encrypt(self, num, key) -> tuple:
        """Returns (g^k, num * A^k) for a fresh random k; the key is A."""
        return elgamal_encrypt(self.group, self.g, key, num)

    def decrypt(self, num: tuple, key: int):
        """Returns c2 / c1^a for the pair num = (c1, c2); the key is a."""
        return elgamal_decrypt(self.group, key, num)
