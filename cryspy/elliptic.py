class EllpticPoint():
	def __init__(self, X, Y, p):
		"""A point on an elliptic curve, mod p.

		Args:
			X: the X coordinate
			Y: the Y coordinate
			p: the modulus of the elliptic curve
		"""
		self.X = X
		self.Y = Y
		self.p = p

	def __add__(self, other):
		return NotImplemented

	def __radd__(self, other):
		return NotImplemented

	def __neg__(self, other):
		return EllpticPoint(X, -Y, p)

	def __repr__(self):
		return f"({self.X},{self.Y}), mod {self.p}"