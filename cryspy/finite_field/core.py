"""
file with helper classes for finite fields
"""

from itertools import product
from .. import number_theory as nt

class Polynomial:
    """
    polynomial with integer coefficients.
    ith value in coeffs is the coefficient of x^i.
    """

    def __init__(self, coeffs: list[int]):
        self.coeffs = list(coeffs)
        self._trim()

    def __str__(self) -> str:
        return " + ".join(f"{c}x^{i}" for i, c in enumerate(self.coeffs) if c != 0)


    def __eq__(self, other) -> bool:
        """Same coefficients. Reduce both first (field.element) to compare field elements."""
        return isinstance(other, Polynomial) and self.coeffs == other.coeffs

    def __hash__(self) -> int:
        """Equal polynomials hash the same, so they can be dict keys (needed by the group dlogs)."""
        return hash(tuple(self.coeffs))

    def __repr__(self) -> str:
        return f"Polynomial({self.coeffs})"

    def _trim(self):
        """remove unnecessary zero coefficients"""
        while self.coeffs and self.coeffs[-1] == 0:
            self.coeffs.pop()

    def deg(self) -> int:
        return len(self.coeffs) - 1

    def mod_coeffs(self, p: int):
        return Polynomial([c % p for c in self.coeffs])

    def add(self, other, p: int):
        size = max(len(self.coeffs), len(other.coeffs))
        result = []

        for i in range(size):
            a = self.coeffs[i] if i < len(self.coeffs) else 0
            b = other.coeffs[i] if i < len(other.coeffs) else 0
            result.append((a + b) % p)

        return Polynomial(result)

    def multiply(self, other, p: int):
        if self.deg() == -1 or other.deg() == -1:
            return Polynomial([])

        result = [0] * (self.deg() + other.deg() + 1)

        terms = [(j, b) for j, b in enumerate(other.coeffs) if b]
        for i, a in enumerate(self.coeffs):
            if a:
                for j, b in terms:
                    result[i + j] = (result[i + j] + a * b) % p

        return Polynomial(result)

    def square(self, p: int):
        """Return this polynomial squared over F_p."""
        if p != 2:
            return self.multiply(self, p)
        coeffs = [0] * max(0, 2 * self.deg() + 1)
        coeffs[::2] = [c % 2 for c in self.coeffs]
        return Polynomial(coeffs)

    def _divide(self, divisor, p: int, keep_quotient: bool):
        divisor = divisor.mod_coeffs(p)
        if not divisor.coeffs:
            raise ZeroDivisionError("cannot divide by the zero polynomial")

        remainder = self.mod_coeffs(p)
        shift = remainder.deg() - divisor.deg()
        quotient = [0] * (shift + 1) if keep_quotient else None
        if shift < 0:
            return quotient, remainder

        lead = divisor.coeffs[-1]
        lead_inverse = 1 if lead == 1 else pow(lead, -1, p)
        terms = [(i, c) for i, c in enumerate(divisor.coeffs[:-1]) if c]
        while shift >= 0:
            factor = (remainder.coeffs.pop() * lead_inverse) % p
            if quotient is not None:
                quotient[shift] = factor

            for i, c in terms:
                index = i + shift
                remainder.coeffs[index] = (remainder.coeffs[index] - factor * c) % p

            remainder._trim()
            shift = remainder.deg() - divisor.deg()

        return quotient, remainder

    def divmod(self, divisor, p: int):
        """Return the quotient and remainder over F_p."""
        quotient, remainder = self._divide(divisor, p, keep_quotient=True)
        return Polynomial(quotient), remainder

    def mod(self, divisor, p: int):
        """Return the remainder over F_p."""
        return self._divide(divisor, p, keep_quotient=False)[1]

    def pow_mod(self, exponent: int, modulus, p: int):
        """
        return self^exponent mod (modulus, p), by repeated squaring
        """
        result = Polynomial([1]).mod(modulus, p)
        base = self.mod(modulus, p)

        while exponent > 0:
            if exponent % 2 == 1:
                result = result.multiply(base, p).mod(modulus, p)

            base = base.multiply(base, p).mod(modulus, p)
            exponent //= 2

        return result

    def gcd(self, other, p: int):
        """
        greatest common divisor over Fp, by the Euclidean algorithm.
        made monic, so two polynomials are coprime exactly when the gcd is 1.
        """
        a, b = self.mod_coeffs(p), other.mod_coeffs(p)

        while b.deg() != -1:
            a, b = b, a.mod(b, p)

        if a.deg() == -1:
            return a

        leading_inverse = pow(a.coeffs[-1], -1, p)
        return Polynomial([(c * leading_inverse) % p for c in a.coeffs])

    def extended_gcd(self, other, p: int):
        """Return (g, s, t) with g = s*self + t*other over F_p and g monic if nonzero."""
        a, b = self.mod_coeffs(p), other.mod_coeffs(p)
        s, next_s = Polynomial([1]), Polynomial([])
        t, next_t = Polynomial([]), Polynomial([1])
        while b.coeffs:
            quotient, remainder = a.divmod(b, p)
            a, b = b, remainder
            negative_quotient = Polynomial([-c for c in quotient.coeffs])
            s, next_s = next_s, s.add(negative_quotient.multiply(next_s, p), p)
            t, next_t = next_t, t.add(negative_quotient.multiply(next_t, p), p)

        if a.coeffs and a.coeffs[-1] != 1:
            scale = Polynomial([pow(a.coeffs[-1], -1, p)])
            a, s, t = (poly.multiply(scale, p) for poly in (a, s, t))
        return a, s, t

    def is_irreducible(self, p: int) -> bool:
        """
        Check whether this polynomial is irreducible over Fp.

        Rabin's test. for f of degree n:
        f is irreducible exactly when
            x^(p^n) = x  mod f, and
            gcd(x^(p^(n/q)) - x, f) = 1  for every prime q dividing n.
        """
        f = self.mod_coeffs(p)
        n = f.deg()

        if n <= 0:
            return False

        if n == 1:
            return True

        # make f monic.
        leading_inverse = pow(f.coeffs[-1], -1, p)
        f = Polynomial([(c * leading_inverse) % p for c in f.coeffs])

        x = Polynomial([0, 1])
        minus_x = Polynomial([0, p - 1])

        for q in nt.factorize(n):
            # x^(p^(n/q)) mod f, by raising to the p-th power n/q times
            power = x
            for _ in range(n // q):
                power = power.pow_mod(p, f, p)

            if f.gcd(power.add(minus_x, p), p).deg() != 0:
                return False

        power = x
        for _ in range(n):
            power = power.pow_mod(p, f, p)

        return power.add(minus_x, p).mod(f, p).deg() == -1

    def is_irreducible_slow(self, p: int) -> bool:
        """
        Check whether this polynomial is irreducible over Fp.

        slowest implementation, uses trial division by all monic polynomials of degree <= 1/2 * poly degree
        """
        f = self.mod_coeffs(p)
        n = f.deg()

        if n <= 0:
            return False

        if n == 1:
            return True

        # make f monic.
        leading_inverse = pow(f.coeffs[-1], -1, p)
        f = Polynomial([(c * leading_inverse) % p for c in f.coeffs])

        for d in range(1, n // 2 + 1):
            for lower_coeffs in product(range(p), repeat=d):
                candidate = Polynomial(list(lower_coeffs) + [1])
                _, remainder = f.divmod(candidate, p)

                if remainder.deg() == -1:
                    return False

        return True


class FiniteField:
    """
    finite field F_(p^n) constructed using an irreducible polynomial
    """

    def __init__(self, p: int, f: Polynomial):
        if not nt.is_prime(p):
            raise ValueError(f"{p} is not a prime number")

        f = f.mod_coeffs(p)

        if f.coeffs[-1] != 1:
            raise ValueError("f must be monic")

        if not f.is_irreducible(p):
            raise ValueError("f must be irreducible over F_p")

        self.p = p
        self.n = f.deg()
        self.f = f
        self.size = pow(p, self.n)

    def element(self, coeffs: list[int]) -> Polynomial:
        return Polynomial(coeffs).mod(self.f, self.p)

    def add(self, a: Polynomial, b: Polynomial) -> Polynomial:
        return a.add(b, self.p).mod(self.f, self.p)

    def multiply(self, a: Polynomial, b: Polynomial) -> Polynomial:
        return a.multiply(b, self.p).mod(self.f, self.p)

    def power(self, a: Polynomial, exponent: int) -> Polynomial:
        if exponent < 0:
            return self.power(self.inverse(a), -exponent)

        result = self.element([1])
        base = self.element(a.coeffs)

        while exponent > 0:
            if exponent % 2 == 1:
                result = self.multiply(result, base)

            exponent //= 2
            if exponent:
                base = base.square(self.p).mod(self.f, self.p)

        return result

    def inverse(self, a: Polynomial) -> Polynomial:
        a = self.element(a.coeffs)

        if a.deg() == -1:
            raise ZeroDivisionError("zero has no multiplicative inverse")

        # nonzero element has a^(q-1) = 1.
        return self.power(a, self.size - 2)
