"""Lenstra stage one with affine points and ordinary Python integers."""

from functools import lru_cache
from math import gcd
from random import Random

from cryspy.number_theory import primes_under


class NoninvertibleSlope(Exception):
    def __init__(self, divisor):
        self.divisor = divisor


@lru_cache(maxsize=2)
def prime_powers(bound):
    powers = []
    for prime in primes_under(bound):
        power = prime
        while power * prime <= bound:
            power *= prime
        powers.append(power)
    return tuple(powers)


def add_points(P, Q, a, n):
    """Add on y² = x³ + ax + b, exposing any failed modular inverse."""
    if P is None:
        return Q
    if Q is None:
        return P

    x1, y1 = P
    x2, y2 = Q
    if x1 == x2 and (y1 + y2) % n == 0:
        return None
    if P == Q:
        numerator, denominator = 3*x1*x1 + a, 2*y1
    else:
        numerator, denominator = y2-y1, x2-x1
        if denominator == 0:
            # When the x values agree modulo n, different factors can see
            # equal points and opposite points. Check the two y differences.
            raise NoninvertibleSlope(gcd(y1-y2, n))
    try:
        inverse = pow(denominator, -1, n)
    except ValueError:
        raise NoninvertibleSlope(gcd(denominator, n)) from None
    slope = numerator * inverse % n
    x3 = (slope*slope - x1 - x2) % n
    return x3, (slope*(x1-x3) - y1) % n


def multiply_point(multiplier, P, a, n):
    """Double and add, scanning from the most significant bit."""
    result = P
    for bit in bin(multiplier)[3:]:
        result = add_points(result, result, a, n)
        if bit == "1":
            result = add_points(result, P, a, n)
    return result


def find_factor(n, bound, curve_cap, seed):
    """Return a verified candidate divisor, or None after the planned curves."""
    for p in (2, 3):
        if n > p and n % p == 0:
            return p

    rng = Random(seed)
    powers = prime_powers(bound)
    for _ in range(curve_cap):
        x, y, a = (rng.randrange(n) for _ in range(3))
        b = (y*y - x*x*x - a*x) % n
        divisor = gcd(4*a*a*a + 27*b*b, n)
        if 1 < divisor < n:
            return divisor
        if divisor == n:
            continue

        point = x, y
        try:
            for power in powers:
                point = multiply_point(power, point, a, n)
                if point is None:
                    break
        except NoninvertibleSlope as error:
            if 1 < error.divisor < n:
                return error.divisor
    return None
