"""The groups of numbers mod n: Zn(n) under + and ZpStar(p) under *.

The interface they fill in (op, inv, identity, order) is Group, in
groups.py; FieldStar (finite_field/group.py) is the same idea for a finite
field. They used to live in groups.py, and `from cryspy.groups import Zn,
ZpStar` still works.

    from cryspy import Zn, ZpStar
    Zn(1000).op(600, 500)        # 100
    ZpStar(1019).power(2, 10)    # 5
"""

from .groups import Group


class Zn(Group):
    """The numbers 0, ..., n - 1 mod n, under addition. n need not be prime.

    This is also the old range(n): the message space of the addition,
    affine and RSA ciphers. A block number is carried as itself.

    The operation is +, so power(a, k) is k * a mod n: what other groups
    call a power is multiplication here.

    Args:
        n: the modulus.
    """
    additive = True
    # embed and unembed do nothing, so a CryptoStack can skip them
    embeds_as_itself = True

    def __init__(self, n: int) -> None:
        self.n = n
        self.identity = 0
        # 2**bits <= n, so every block number below 2**bits is in the group
        self.bits = n.bit_length() - 1
        # every element is below n, so it fits in this many bytes
        self.nbytes = ((n - 1).bit_length() + 7) // 8

    def op(self, a: int, b: int) -> int:
        """a + b mod n."""
        return (a + b) % self.n

    def inv(self, a: int) -> int:
        """-a mod n."""
        return -a % self.n

    def order(self) -> int:
        """n: every number 0, ..., n - 1 is an element."""
        return self.n

    def power(self, a: int, k: int) -> int:
        """k * a mod n. One multiplication: no need to double-and-add."""
        return k * a % self.n

    def embed(self, n: int) -> int:
        """A block number is already an element."""
        return n

    def unembed(self, a: int) -> int:
        """An element is already a block number."""
        return a

    def to_bytes(self, a: int) -> bytes:
        """a as nbytes bytes, high byte first."""
        return a.to_bytes(self.nbytes, "big")

    def from_bytes(self, data: bytes) -> int:
        """The number written by to_bytes."""
        return int.from_bytes(data, "big")

    def __contains__(self, a) -> bool:
        """a in Zn(n): an int with 0 <= a < n."""
        return isinstance(a, int) and 0 <= a < self.n

    def __iter__(self):
        """for a in Zn(n): 0, 1, ..., n - 1 (brute force decrypt uses this)."""
        return iter(range(self.n))

    def _key(self) -> tuple:
        return (self.n,)

    def __repr__(self) -> str:
        return f"Zn(n={self.n})"


class ZpStar(Group):
    """The nonzero numbers 1, ..., p - 1 mod a prime p, under multiplication.

    The block number n is carried as the element n + 1, since 0 is not in
    the group.

    Args:
        p: the prime modulus.
    """

    def __init__(self, p: int) -> None:
        self.p = p
        self.identity = 1
        # the blocks 0, ..., 2**bits - 1 become 1, ..., 2**bits, all below p
        self.bits = (p - 1).bit_length() - 1
        # every element is below p, so it fits in this many bytes
        self.nbytes = ((p - 1).bit_length() + 7) // 8

    def op(self, a: int, b: int) -> int:
        """a * b mod p."""
        return a * b % self.p

    def inv(self, a: int) -> int:
        """a^-1 mod p, by Python's pow (the extended Euclidean algorithm)."""
        return pow(a, -1, self.p)

    def order(self) -> int:
        """p - 1: every nonzero number mod p is an element."""
        return self.p - 1

    def power(self, a: int, k: int) -> int:
        """a^k mod p by Python's pow.

        The same square-and-multiply as Group.power, but written in C, so
        about a third faster on numbers of cryptographic size. pow also
        takes negative k (a power of the inverse).
        """
        return pow(a, k, self.p)

    def embed(self, n: int) -> int:
        """The block number n as the element n + 1 (0 is not in the group)."""
        return n + 1

    def unembed(self, a: int) -> int:
        """The block number carried by a: a - 1. Undoes embed."""
        return a - 1

    def to_bytes(self, a: int) -> bytes:
        """a as nbytes bytes, high byte first."""
        return a.to_bytes(self.nbytes, "big")

    def from_bytes(self, data: bytes) -> int:
        """The number written by to_bytes."""
        return int.from_bytes(data, "big")

    def __contains__(self, a) -> bool:
        """a in ZpStar(p): an int with 0 < a < p."""
        return isinstance(a, int) and 0 < a < self.p

    def __iter__(self):
        """for a in ZpStar(p): 1, 2, ..., p - 1."""
        return iter(range(1, self.p))

    def _key(self) -> tuple:
        return (self.p,)

    def __repr__(self) -> str:
        return f"ZpStar(p={self.p})"
