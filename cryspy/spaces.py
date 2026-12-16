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

Zn(n) is the old range(n): the numbers 0, ..., n - 1.
"""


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
