"""Cross-check the x-only ladder against independent affine additions."""
import unittest
from math import gcd

from ecm_montgomery import multiply, find_factor


class TestMontgomery(unittest.TestCase):
    def test_ladder(self):
        for p in (101, 503, 1009):
            for a in (0, 1, 9, 37):
                a24 = (a+2)*pow(4, -1, p) % p
                for x in (3, 8, 21):
                    # Choose B so that P=(x,1) lies on B*y^2=x^3+A*x^2+x.
                    b = (x**3+a*x*x+x) % p
                    if not b:
                        continue
                    point = None
                    for k in range(1, 130):
                        if point is None:
                            point = x, 1
                        else:
                            u, v = point
                            if u == x and v == p-1:
                                point = None
                            else:
                                slope = ((3*x*x+2*a*x+1)*pow(2*b, -1, p)
                                         if u == x else (v-1)*pow(u-x, -1, p))
                                xx = (b*slope*slope-a-u-x) % p
                                point = xx, (slope*(x-xx)-1) % p
                        X, Z = multiply(k, 7*x % p, 7, a24, p)
                        self.assertTrue(X or Z)
                        self.assertEqual(Z == 0, point is None)
                        if point:
                            self.assertEqual(X, point[0]*Z % p)

    def test_factors(self):
        for p in (2, 3, 5, 101, 1009, 65537):
            n = p*1000000007
            g = find_factor(n, 500, 16, 42)
            self.assertTrue(g and 1 < g < n and gcd(g, n) == g)
        self.assertIsNone(find_factor(1000000007, 500, 8, 42))


if __name__ == '__main__':
    unittest.main()
