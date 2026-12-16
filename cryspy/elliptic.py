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
