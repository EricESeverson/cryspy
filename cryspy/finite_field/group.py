"""The nonzero elements of a finite field, as a Group (see cryspy/groups.py).

FieldStar(F) is to FiniteField(p, f) what ZpStar(p) is to the numbers mod p:
the nonzero elements under multiplication, a group of order p^n - 1.
With n = 1 (f = x) it is ZpStar(p) again, with elements written as
constant polynomials.

Since it is a Group, everything written once for groups runs on it:

    from cryspy import dlog, group_dlog, group_protocols, ElGamalCipher
    from cryspy.finite_field import FiniteField, FieldStar, Polynomial

    F = FiniteField(2, Polynomial([1, 1, 0, 1, 1, 0, 0, 0, 1]))   # the AES field F_256
    G = FieldStar(F)
    g = F.element([0, 1, 1])                 # x + 1 generates F_256^*
    dlog(g, G.power(g, 200), G)              # 200, by Pohlig-Hellman in the group
    ElGamalCipher(G, g)                      # ElGamal over F_256^*

Elements are Polynomial objects, already reduced (F.element does that).
As a message space, the block number n is carried by the element whose
coefficients are the base-p digits of n + 1 (0 is not in the group).
"""

from ..groups import Group
from .core import FiniteField, Polynomial


class FieldStar(Group):
    """The multiplicative group F^* of a FiniteField F: its nonzero elements.

    op is F.multiply, inv is F.inverse, power is F.power, and the order is
    p^n - 1.

    Args:
        field: the FiniteField.
    """

    def __init__(self, field: FiniteField) -> None:
        self.field = field
        self.identity = field.element([1])
        # the blocks 0, ..., 2**bits - 1 become the elements numbered 1, ..., 2**bits
        self.bits = (field.size - 1).bit_length() - 1
        # every element, read as a number below p^n, fits in this many bytes
        self.nbytes = ((field.size - 1).bit_length() + 7) // 8

    def op(self, a: Polynomial, b: Polynomial) -> Polynomial:
        """a * b in the field."""
        return self.field.multiply(a, b)

    def inv(self, a: Polynomial) -> Polynomial:
        """a^-1 in the field."""
        return self.field.inverse(a)

    def order(self) -> int:
        """p^n - 1: every nonzero element of the field."""
        return self.field.size - 1

    def power(self, a: Polynomial, k: int) -> Polynomial:
        """a^k by the field's own square-and-multiply (it squares faster when p = 2)."""
        return self.field.power(a, k)

    # numbering: the element c_0 + c_1 x + ... is the number c_0 + c_1 p + ...

    def _number(self, a: Polynomial) -> int:
        p = self.field.p
        return sum(c * p ** i for i, c in enumerate(a.coeffs))

    def _element(self, number: int) -> Polynomial:
        p, digits = self.field.p, []
        while number:
            number, c = divmod(number, p)
            digits.append(c)
        return Polynomial(digits)

    def embed(self, n: int) -> Polynomial:
        """The block number n as the element numbered n + 1 (0 is not in the group)."""
        return self._element(n + 1)

    def unembed(self, a: Polynomial) -> int:
        """The block number carried by a. Undoes embed."""
        return self._number(a) - 1

    def to_bytes(self, a: Polynomial) -> bytes:
        """a's number as nbytes bytes, high byte first."""
        return self._number(a).to_bytes(self.nbytes, "big")

    def from_bytes(self, data: bytes) -> Polynomial:
        """The element written by to_bytes."""
        return self._element(int.from_bytes(data, "big"))

    def __contains__(self, a) -> bool:
        """a in F^*: a nonzero, reduced polynomial with coefficients mod p."""
        return (isinstance(a, Polynomial) and 0 <= a.deg() < self.field.n
                and all(0 <= c < self.field.p for c in a.coeffs))

    def __iter__(self):
        """for a in F^*: every nonzero element, in order of its number."""
        return (self._element(k) for k in range(1, self.field.size))

    def _key(self) -> tuple:
        return (self.field.p, tuple(self.field.f.coeffs))

    def __repr__(self) -> str:
        return f"FieldStar(p={self.field.p}, f={self.field.f})"
