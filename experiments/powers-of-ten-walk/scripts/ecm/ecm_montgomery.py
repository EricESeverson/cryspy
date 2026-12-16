"""Stage-one ECM using Montgomery x-coordinates and Suyama curves."""

from math import gcd
from random import Random

from ecm_stage_one import prime_powers


def multiply(k, x, z, a24, n):
    """Return [k]P as X:Z for k >= 1. Adjacent ladder points differ by P."""
    if k == 1:
        return x, z
    # Start with P and 2P. For B*y^2 = x^3 + A*x^2 + x, a24 = (A+2)/4.
    r, s = x, z
    u, v = (x+z)**2 % n, (x-z)**2 % n
    d = u-v
    t, w = u*v % n, d*(v + a24*d % n) % n
    for bit in bin(k)[3:]:
        # Double the selected point and compute the sum using the known difference.
        if bit == '1':
            r, s, t, w = t, w, r, s
        plus, minus = r+s, r-s
        left, right = (t-w)*plus % n, (t+w)*minus % n
        t = z*((left+right)**2 % n) % n
        w = x*((left-right)**2 % n) % n
        u, v = plus*plus % n, minus*minus % n
        d = u-v
        r, s = u*v % n, d*(v + a24*d % n) % n
        if bit == '1':
            r, s, t, w = t, w, r, s
    return r, s


def find_factor(n, bound, curve_cap, seed):
    """Return a proper factor or None. Only curve setup needs an inverse."""
    for p in (2, 3, 5):
        if n % p == 0:
            return p if n > p else None
    rng = Random(seed)
    powers = prime_powers(bound)
    for _ in range(curve_cap):
        sigma = rng.randrange(6, n)
        u, v = (sigma*sigma-5) % n, 4*sigma % n
        x, z = u**3 % n, v**3 % n
        denominator = 16*x*v % n
        g = gcd(denominator, n)
        if g == n:
            continue
        if g > 1:
            return g
        a24 = (v-u)**3 * (3*u+v) * pow(denominator, -1, n) % n
        # A = +/-2 is singular. Also reject a starting point of order two.
        g = gcd(a24*(a24-1)*(x*x+(4*a24-2)*x*z+z*z), n)
        if g == n:
            continue
        if g > 1:
            return g
        for power in powers:
            x, z = multiply(power, x, z, a24, n)
            g = gcd(z, n)
            if g == n:
                break
            if g > 1:
                return g
    return None
