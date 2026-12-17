from .groups import Group
from .number_theory import mult_inverse


def sqrt_mod(n, p):
	"""A square root of n mod an odd prime p, or None if n is not a square.

	Returns y with y^2 = n mod p and y <= p - y (the smaller of the two roots;
	the other one is p - y). Uses Tonelli-Shanks.
	"""
	n %= p
	if n == 0:
		return 0
	if pow(n, (p - 1) // 2, p) != 1:    # Euler's criterion: n is not a square
		return None
	# write p - 1 = q * 2^s with q odd
	q, s = p - 1, 0
	while q % 2 == 0:
		q //= 2
		s += 1
	z = 2    # any non-square
	while pow(z, (p - 1) // 2, p) != p - 1:
		z += 1
	m, c, t, y = s, pow(z, q, p), pow(n, q, p), pow(n, (q + 1) // 2, p)
	while t != 1:
		i, t2 = 0, t    # find the least i with t^(2^i) = 1
		while t2 != 1:
			t2 = t2 * t2 % p
			i += 1
		b = pow(c, 2 ** (m - i - 1), p)
		m, c, t, y = i, b * b % p, t * b * b % p, y * b % p
	return min(y, p - y)


def lift_x(X, a, b, p):
	"""A point on Y^2 = X^3 + aX + b mod p with the given X coordinate.

	Of the two possible Y values (Y and p - Y), this returns the point with
	the smaller one; its negative -P is the other.

	Raises:
		ValueError: if X^3 + aX + b is not a square mod p, so no point has
			this X coordinate.
	"""
	Y = sqrt_mod(X**3 + a*X + b, p)
	if Y is None:
		raise ValueError(f"no point with X = {X} on Y^2 = X^3 + {a}X + {b} mod {p}")
	return EllipticPoint(X, Y, a, b, p)


class EllipticPoint():
	def __init__(self, X, Y, a, b, p):
		"""A point on the elliptic curve Y^2 = X^3 + aX + b, mod p.

		The point at infinity O (the identity) has X = Y = None.
		EllipticPoint.infinity(a, b, p) makes it.

		Args:
			X: the X coordinate, or None for O
			Y: the Y coordinate, or None for O
			a, b: the coefficients of the curve
			p: the modulus of the curve, a prime other than 2 or 3

		Raises:
			ValueError: if (X, Y) is not on the curve.
		"""
		self.a = a % p
		self.b = b % p
		self.p = p
		if X is None or Y is None:
			self.X = self.Y = None
			return
		self.X = X % p
		self.Y = Y % p
		if (self.Y**2 - self.X**3 - self.a*self.X - self.b) % p != 0:
			raise ValueError(f"({X},{Y}) is not on Y^2 = X^3 + {a}X + {b} mod {p}")

	@classmethod
	def infinity(cls, a, b, p):
		"""The point at infinity O on Y^2 = X^3 + aX + b, mod p."""
		return cls(None, None, a, b, p)

	@classmethod
	def from_x(cls, X, a, b, p):
		"""The point with this X coordinate and the smaller of its two Y
		values: the same as lift_x(X, a, b, p)."""
		return lift_x(X, a, b, p)

	def is_infinity(self):
		"""True for the point at infinity O."""
		return self.X is None

	def curve(self):
		"""The curve this point lies on, as (a, b, p)."""
		return (self.a, self.b, self.p)

	def __eq__(self, other):
		if not isinstance(other, EllipticPoint):
			return NotImplemented
		return (self.X, self.Y, self.curve()) == (other.X, other.Y, other.curve())

	def __hash__(self):
		return hash((self.X, self.Y, self.curve()))

	def __add__(self, other):
		"""P + Q: draw the line through P and Q (the tangent if P = Q),
		find its third point -(P+Q) on the curve, and reflect it."""
		if not isinstance(other, EllipticPoint):
			return NotImplemented
		if self.curve() != other.curve():
			raise ValueError("the points are on different curves")
		if self.is_infinity():
			return other
		if other.is_infinity():
			return self
		p = self.p
		if self.X == other.X and (self.Y + other.Y) % p == 0:
			return EllipticPoint.infinity(self.a, self.b, p)    # P + (-P) = O, a vertical line
		if self == other:
			slope = (3*self.X**2 + self.a) * mult_inverse(2*self.Y % p, p) % p    # tangent line
		else:
			slope = (other.Y - self.Y) * mult_inverse((other.X - self.X) % p, p) % p
		X = (slope**2 - self.X - other.X) % p
		Y = (slope * (self.X - X) - self.Y) % p
		return EllipticPoint(X, Y, self.a, self.b, p)

	def __radd__(self, other):
		# so that sum(points) works: sum starts from the integer 0
		if other == 0:
			return self
		return NotImplemented

	def __neg__(self):
		"""-P: the reflection of P across the X axis. -O = O."""
		if self.is_infinity():
			return self
		return EllipticPoint(self.X, -self.Y, self.a, self.b, self.p)

	def __sub__(self, other):
		"""P - Q = P + (-Q)."""
		if not isinstance(other, EllipticPoint):
			return NotImplemented
		return self + (-other)

	def __mul__(self, n):
		"""n * P = P + P + ... + P (n times), by double and add.

		0 * P = O, and a negative n gives -(|n| * P).
		"""
		if not isinstance(n, int):
			return NotImplemented
		if n < 0:
			return (-n) * (-self)
		result = EllipticPoint.infinity(self.a, self.b, self.p)
		power = self    # power = 2^i * P on step i
		while n > 0:
			if n % 2 == 1:
				result = result + power
			power = power + power
			n //= 2
		return result

	def __rmul__(self, n):
		return self.__mul__(n)

	def __repr__(self):
		if self.is_infinity():
			return f"O, mod {self.p}"
		return f"({self.X},{self.Y}), mod {self.p}"


class EllipticCurve(Group):
	"""The points of Y^2 = X^3 + aX + b mod p, as a Group (see groups.py).

	The elements are EllipticPoint objects: op is P + Q, inv is -P, power is
	k * P (EllipticPoint's double and add), and the identity is O. So
	everything written once for groups runs on a curve:

		from cryspy import EllipticCurve, ElGamalCipher, dlog, lift_x
		E = EllipticCurve(2, 3, 97)
		P = lift_x(0, 2, 3, 97)                 # (0, 10), a point of order 50
		dlog(P, 20 * P, E)                      # 20, by Pohlig-Hellman in the group
		ElGamalCipher(E, P)                     # ElGamal on the curve

	The operation is written +, as for Zn: in the group code, power(P, k) is
	the multiple kP, and E(P) wraps a point as an Element with + and *.

	As a message space (Koblitz's embedding): the block number n is carried
	by a point whose X coordinate is n * K + j, for the first j = 0, 1, ...
	that puts a point there; unembed is X // K. About half of all X have a
	point, so K = 32 tries fail with chance about 2^-32. This needs p > K.

	Args:
		a, b: the curve's coefficients.
		p: the prime, other than 2 or 3.
		order: the number of points #E, O included, if known. If not,
			order() counts them, one square test per X: fine for p up to
			about 10^6.
	"""
	additive = True
	# the X coordinates tried for one block number
	K = 32

	def __init__(self, a: int, b: int, p: int, order: int | None = None) -> None:
		self.a, self.b, self.p = a % p, b % p, p
		self._order = order
		self.identity = EllipticPoint.infinity(a, b, p)
		# the blocks 0, ..., 2**bits - 1 use X below 2**bits * K <= p
		self.bits = max((p // self.K).bit_length() - 1, 0)
		# X + 1 and Y, each in this many bytes (X + 1 = 0 marks O)
		self._half = (p.bit_length() + 7) // 8
		self.nbytes = 2 * self._half

	def op(self, P: "EllipticPoint", Q: "EllipticPoint") -> "EllipticPoint":
		"""P + Q on the curve."""
		return P + Q

	def inv(self, P: "EllipticPoint") -> "EllipticPoint":
		"""-P: P reflected across the X axis."""
		return -P

	def power(self, P: "EllipticPoint", k: int) -> "EllipticPoint":
		"""kP, by EllipticPoint's double and add."""
		return k * P

	def order(self) -> int:
		"""#E, the number of points with O: 1, plus 1 + (X^3 + aX + b | p) for each X."""
		if self._order is None:
			a, b, p = self.a, self.b, self.p
			count = 1
			for x in range(p):
				r = (x**3 + a*x + b) % p
				if r == 0:
					count += 1                                  # one point, Y = 0
				elif pow(r, (p - 1) // 2, p) == 1:
					count += 2                                  # Y and p - Y
			self._order = count
		return self._order

	def point(self, X: int, Y: int) -> "EllipticPoint":
		"""The point (X, Y) on this curve. Raises ValueError if it is not on it."""
		return EllipticPoint(X, Y, self.a, self.b, self.p)

	def embed(self, n: int) -> "EllipticPoint":
		"""A point carrying the block number n: X = n * K + j for the first j that works."""
		for j in range(self.K):
			try:
				return lift_x(n * self.K + j, self.a, self.b, self.p)
			except ValueError:
				pass
		raise ValueError(f"no point with X in [{n * self.K}, {(n + 1) * self.K}): try another curve")

	def unembed(self, P: "EllipticPoint") -> int:
		"""The block number carried by P: X // K. Undoes embed."""
		return P.X // self.K

	def to_bytes(self, P: "EllipticPoint") -> bytes:
		"""X + 1 then Y, each in nbytes / 2 bytes, high byte first; O is all zeros."""
		if P.is_infinity():
			return bytes(self.nbytes)
		return (P.X + 1).to_bytes(self._half, "big") + P.Y.to_bytes(self._half, "big")

	def from_bytes(self, data: bytes) -> "EllipticPoint":
		"""The point written by to_bytes."""
		X1 = int.from_bytes(data[:self._half], "big")
		if X1 == 0:
			return self.identity
		return self.point(X1 - 1, int.from_bytes(data[self._half:], "big"))

	def __contains__(self, P) -> bool:
		"""P in E: an EllipticPoint on this curve (EllipticPoint checks it is on it)."""
		return isinstance(P, EllipticPoint) and P.curve() == (self.a, self.b, self.p)

	def __iter__(self):
		"""for P in E: O, then every point by X (small p only)."""
		yield self.identity
		for x in range(self.p):
			try:
				P = lift_x(x, self.a, self.b, self.p)
			except ValueError:
				continue
			yield P
			if P.Y != 0:
				yield -P

	def _key(self) -> tuple:
		return (self.a, self.b, self.p)

	def __repr__(self) -> str:
		return f"EllipticCurve(a={self.a}, b={self.b}, p={self.p})"


# secp256k1, the curve Bitcoin uses: Y^2 = X^3 + 7 mod a 256-bit prime.
SECP256K1_P = 2**256 - 2**32 - 977
SECP256K1_A = 0
SECP256K1_B = 7
SECP256K1_N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
# The order is given so the curve never tries to count its 2^256 points.
SECP256K1 = EllipticCurve(SECP256K1_A, SECP256K1_B, SECP256K1_P, order=SECP256K1_N)
# the base point, of prime order SECP256K1_N
SECP256K1_G = SECP256K1.point(
	0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
	0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)
