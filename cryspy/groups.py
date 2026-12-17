"""Finite groups behind one small interface, so algorithms are written once.

A dlog algorithm, Diffie-Hellman or ElGamal only ever uses four things from
a group: the operation, inverses, the identity and the order. Group asks for
exactly those. Each kind of group is a short class that fills them in:

    Zn(n)          the numbers mod n, under +
    ZpStar(p)      the nonzero numbers mod a prime p, under *

More groups (finite fields, elliptic curves) plug in the same way: write
op, inv, order and identity, and every algorithm here works on them.

The group is written multiplicatively in the algorithms: op(a, b) is a * b,
and power(g, k) is g^k. In Zn, op(a, b) is a + b and power(a, k) is k * a.

Elements are plain values (ints here), so the algorithms never wrap
anything: wrapping costs time on small numbers, and the algorithms do not
need it. For code that should read like the math, G(x) wraps x in an
Element that knows its group, and then

    g ** k * h ** r          is   G.op(G.power(g, k), G.power(h, r))
    k * a + r * b            is   the same thing, in an additive group (Zn)

Every group is also a Space (spaces.py), so a group can be the message
space of a cipher: Zn(n) carries blocks as they are, and ZpStar(p) carries
the block n as the element n + 1 (0 is not in the group).

Elements must be hashable: baby step giant step keeps them in a dict and
rho sorts them by hash.
"""

from .spaces import Space


class Group(Space):
    """A finite group. A subclass sets identity and writes op, inv, order,
    __contains__ (is x an element?) and _key (what makes two groups equal).
    To be a cipher's message space it also writes bits, embed, unembed,
    nbytes, to_bytes and from_bytes (see spaces.py).

    Dunder methods:
        x in G      is x an element of G?
        G == H      same kind of group with the same numbers
        G(x)        x as an Element, so * ** + - work on it
        repr(G)     for example ZpStar(p=1019)

    There is no len(G): Python needs len to fit in 64 bits, and groups used
    in cryptography have far more elements than that. Use G.order().
    """
    identity = None
    # True when the operation is written +, as in Zn. Element uses it to
    # decide which notation is allowed.
    additive = False

    def __contains__(self, a) -> bool:
        """a in G: is a an element of G?"""
        raise NotImplementedError

    def _key(self) -> tuple:
        """The numbers that pin down this group, for == and hash."""
        raise NotImplementedError

    def __eq__(self, other) -> bool:
        """Two groups are equal when they are the same kind, with the same numbers."""
        return type(self) is type(other) and self._key() == other._key()

    def __hash__(self) -> int:
        """Equal groups hash the same, so groups can be dict keys."""
        return hash((type(self).__name__, self._key()))

    def __repr__(self) -> str:
        return f"{type(self).__name__}{self._key()}"

    def __call__(self, value) -> "Element":
        """value as an Element of this group. Raises if it is not one."""
        if value not in self:
            raise ValueError(f"{value!r} is not an element of {self!r}")
        return Element(self, value)

    def op(self, a, b):
        """The group operation: a * b (a + b in an additive group)."""
        raise NotImplementedError

    def inv(self, a):
        """The inverse: a^-1 (-a in an additive group)."""
        raise NotImplementedError

    def order(self) -> int:
        """|G|, the number of elements."""
        raise NotImplementedError

    def power(self, g, k: int):
        """g^k by square-and-multiply: about 2 log2(k) operations.

        This works in every group. A group with a faster way of its own
        (Python's pow for numbers mod p, plain multiplication in Zn)
        overrides it.
        """
        # a negative power is a positive power of the inverse
        if k < 0:
            g, k = self.inv(g), -k
        result = self.identity
        while k:
            # the low bit of k says whether this power of g is used
            if k & 1:
                result = self.op(result, g)
            # g, g^2, g^4, g^8, ...
            g = self.op(g, g)
            k >>= 1
        return result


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


class Element:
    """An element of a group that knows its group, so math reads like math.

    Make one with G(x). Every group has the multiplicative notation;
    additive groups (Zn) also have the additive one, which is how they are
    written:

        multiplicative (every group)      additive (Zn)
        g * h                             a + b
        g ** k                            k * a   (or a * k)
        ~g  or  g ** -1                   -a
        g / h                             a - b

    The additive notation is only for additive groups because in
    ZpStar(p), G(2) * 3 would be 2^3 = 8, not 6, and G(2) + G(3) would be 6.

    .value is the plain value inside (an int here).
    Mixing elements of two different groups raises ValueError.
    """
    # no per-element dict: elements are small and can be many
    __slots__ = ("group", "value")

    def __init__(self, group: Group, value) -> None:
        self.group = group
        self.value = value

    def _other(self, other) -> "Element":
        """other, checked to be an element of the same group."""
        if not isinstance(other, Element):
            return NotImplemented
        if other.group != self.group:
            raise ValueError(f"{self.group!r} and {other.group!r} are different groups")
        return other

    def _new(self, value) -> "Element":
        """A new element of the same group."""
        return Element(self.group, value)

    def _additive(self) -> bool:
        """Is this group written with +?"""
        return self.group.additive

    # the group operation

    def __mul__(self, other):
        """g * h, or a * k = k * a in an additive group."""
        if isinstance(other, int):
            # a * k means the k-th multiple, but only when the group is
            # written +; in ZpStar it would silently be a power
            if self._additive():
                return self ** other
            return NotImplemented
        other = self._other(other)
        if other is NotImplemented:
            return other
        return self._new(self.group.op(self.value, other.value))

    def __add__(self, other):
        """a + b, in an additive group only."""
        if self._additive():
            return self * other
        return NotImplemented

    def __rmul__(self, k):
        """k * a, in an additive group only."""
        if isinstance(k, int) and self._additive():
            return self ** k
        return NotImplemented

    def __pow__(self, k: int) -> "Element":
        """g ** k: the group's power (k * a in an additive group)."""
        return self._new(self.group.power(self.value, k))

    def __invert__(self) -> "Element":
        """~g: the inverse."""
        return self._new(self.group.inv(self.value))

    def __neg__(self):
        """-a: the inverse, in an additive group only."""
        if not self._additive():
            raise TypeError(f"use ~g, not -g, in {self.group!r}")
        return ~self

    def __truediv__(self, other):
        """g / h = g * h^-1."""
        other = self._other(other)
        if other is NotImplemented:
            return other
        return self * ~other

    def __sub__(self, other):
        """a - b = a + (-b), in an additive group only."""
        if self._additive():
            return self / other
        return NotImplemented

    # comparing, hashing, printing

    def __eq__(self, other) -> bool:
        """Equal when the groups and the values are equal."""
        if isinstance(other, Element):
            return self.group == other.group and self.value == other.value
        return NotImplemented

    def __hash__(self) -> int:
        """Equal elements hash the same, so elements can go in sets and dicts."""
        return hash((self.group, self.value))

    def __bool__(self) -> bool:
        """False for the identity (1, or 0 in an additive group)."""
        return self.value != self.group.identity

    def __repr__(self) -> str:
        return f"{self.group!r}({self.value!r})"
