"""Spaces: the sets a cipher's messages and ciphertexts live in.

Before v0.8.0 every cipher worked on numbers: messages were range(n) and
ciphertexts were numbers below cipher.mod. That fits the addition, affine,
power and RSA ciphers, but not ElGamal (a ciphertext is a pair) or a block
cipher on bytes. So each cipher now names two spaces:

    cipher.message_space        what encrypt takes
    cipher.ciphertext_space     what encrypt gives back

A CryptoStack needs exactly four things from a space, and nothing else:

    bits                     how many bits of message one element can carry
    embed(n) / unembed(x)    a block number n < 2**bits  <->  an element
    nbytes                   how many bytes one element takes to send
    to_bytes / from_bytes    an element  <->  exactly nbytes bytes
    x in space               is x an element?

The spaces in cryspy:

    Zn(n), ZpStar(p)         groups of numbers (groups.py); every group is a Space
    Bytes(k)                 strings of exactly k bytes
    Pair(A, B)               pairs (a, b) with a in A and b in B
    IntVectors(dim, lo, hi)  vectors of dim integers, each lo <= x < hi

Zn(n) is the old range(n): the numbers 0, ..., n - 1.
"""
from numbers import Integral


class Space:
    """A set that a cipher's messages or ciphertexts come from.

    A subclass fills in what it can. A message space needs bits, embed and
    unembed; a ciphertext space needs nbytes, to_bytes and from_bytes. Most
    spaces are both, so most fill in everything.

    Attributes:
        bits: a block of this many bits fits in one element (via embed).
        nbytes: every element is sent as exactly this many bytes.
    """
    bits: int
    nbytes: int
    # True when embed and unembed do nothing (a block number already is an
    # element, as in Zn). A CryptoStack then skips them: a call per block
    # is about a fifth of the time for small ciphers like AdditionCipher(256).
    embeds_as_itself = False

    def embed(self, n: int):
        """The element that carries the block number n, for 0 <= n < 2**bits.

        Different blocks must give different elements, so that unembed can
        get n back.
        """
        raise NotImplementedError(f"{self!r} cannot carry message blocks")

    def unembed(self, x) -> int:
        """The block number carried by the element x. Undoes embed."""
        raise NotImplementedError(f"{self!r} cannot carry message blocks")

    def to_bytes(self, x) -> bytes:
        """x written as exactly nbytes bytes, so a list of elements can be
        cut apart again without separators."""
        raise NotImplementedError(f"{self!r} cannot be sent as bytes")

    def from_bytes(self, data: bytes):
        """The element written as data by to_bytes. Undoes to_bytes."""
        raise NotImplementedError(f"{self!r} cannot be sent as bytes")

    def __contains__(self, x) -> bool:
        """x in space: is x an element of this space?"""
        raise NotImplementedError


class Bytes(Space):
    """Strings of exactly k bytes: what a block cipher on bytes works on.

    A block number n becomes its k bytes, high byte first, so one element
    carries 8k bits.

    Args:
        k: the number of bytes in an element.
    """

    def __init__(self, k: int) -> None:
        self.k = k
        self.bits = 8 * k
        self.nbytes = k

    def embed(self, n: int) -> bytes:
        """The block number n as k bytes, high byte first."""
        return n.to_bytes(self.k, "big")

    def unembed(self, x: bytes) -> int:
        """The k bytes x read back as a number. Undoes embed."""
        return int.from_bytes(x, "big")

    def to_bytes(self, x: bytes) -> bytes:
        """An element is already bytes, so it is sent as it is."""
        return x

    def from_bytes(self, data: bytes) -> bytes:
        """The bytes received are the element."""
        return bytes(data)

    def __contains__(self, x) -> bool:
        """x in Bytes(k): x is bytes, exactly k of them."""
        return isinstance(x, (bytes, bytearray)) and len(x) == self.k

    def __repr__(self) -> str:
        return f"Bytes({self.k})"


class Pair(Space):
    """Pairs (a, b) with a in A and b in B, such as an ElGamal ciphertext
    (c1, c2) with both in the group.

    A pair is sent as a's bytes followed by b's bytes. Each part has a fixed
    length, so the two halves can be cut apart again.

    Pairs are only ever ciphertexts here, so a Pair has no bits, embed or
    unembed.

    Args:
        A: the space of first entries.
        B: the space of second entries.
    """

    def __init__(self, A: Space, B: Space) -> None:
        self.A = A
        self.B = B
        self.nbytes = A.nbytes + B.nbytes

    def to_bytes(self, x) -> bytes:
        """a's bytes, then b's bytes."""
        a, b = x
        return self.A.to_bytes(a) + self.B.to_bytes(b)

    def from_bytes(self, data: bytes) -> tuple:
        """Cut data after A.nbytes bytes and read each half. Undoes to_bytes."""
        cut = self.A.nbytes
        return (self.A.from_bytes(data[:cut]), self.B.from_bytes(data[cut:]))

    def __contains__(self, x) -> bool:
        """x in Pair(A, B): x is a pair (a, b) with a in A and b in B."""
        if not (isinstance(x, tuple) and len(x) == 2):
            return False
        return x[0] in self.A and x[1] in self.B

    def __repr__(self) -> str:
        return f"Pair({self.A!r}, {self.B!r})"


class IntVectors(Space):
    """Vectors of dim integers, each entry lo <= x < hi, such as a GGH
    message (small entries) or a GGH ciphertext (large entries, either sign).

    An element is a tuple of dim ints. A numpy array or list of the right
    length counts as an element too (x in space), but embed and from_bytes
    always give tuples.

    Carrying a block: write the block number in base 2**b, where 2**b is the
    largest power of 2 with 2**b <= hi - lo, one digit per entry (first entry
    = highest digit), and add lo to every digit. So one element carries
    dim * b bits.

    Sending: each entry x is sent as x - lo, which is never negative, in the
    fewest bytes that fit hi - lo - 1; then the next entry.

    Args:
        dim: the number of entries.
        lo: the smallest allowed entry.
        hi: one more than the largest allowed entry.
    """

    def __init__(self, dim: int, lo: int, hi: int) -> None:
        if hi - lo < 2:
            raise ValueError("need at least two allowed entries: hi - lo >= 2")
        self.dim = dim
        self.lo = lo
        self.hi = hi
        # bits per entry when carrying a block
        self.digit_bits = (hi - lo).bit_length() - 1
        self.bits = dim * self.digit_bits
        # bytes per entry when sending
        self.entry_bytes = ((hi - lo - 1).bit_length() + 7) // 8
        self.nbytes = dim * self.entry_bytes

    def embed(self, n: int) -> tuple:
        """The block number n as dim digits base 2**digit_bits, each plus lo."""
        mask = (1 << self.digit_bits) - 1
        digits = [(n >> (self.digit_bits * k)) & mask for k in range(self.dim)]
        return tuple(self.lo + d for d in reversed(digits))

    def unembed(self, x) -> int:
        """Read the digits back as one number. Undoes embed."""
        n = 0
        for entry in x:
            n = (n << self.digit_bits) | (int(entry) - self.lo)
        return n

    def to_bytes(self, x) -> bytes:
        """Each entry minus lo, entry_bytes bytes each, high byte first."""
        return b"".join((int(e) - self.lo).to_bytes(self.entry_bytes, "big") for e in x)

    def from_bytes(self, data: bytes) -> tuple:
        """Cut data into entries of entry_bytes bytes and add lo back.
        Undoes to_bytes."""
        k = self.entry_bytes
        return tuple(int.from_bytes(data[i:i + k], "big") + self.lo
                     for i in range(0, len(data), k))

    def __contains__(self, x) -> bool:
        """x in IntVectors(dim, lo, hi): dim integers, each lo <= entry < hi."""
        try:
            entries = list(x)
        except TypeError:
            return False
        return (len(entries) == self.dim
                and all(isinstance(e, Integral) and self.lo <= e < self.hi
                        for e in entries))

    def __repr__(self) -> str:
        return f"IntVectors({self.dim}, {self.lo}, {self.hi})"
