"""EllipticPoint: the group laws, checked on every point of a small curve.

Run from the repo folder with:  python3 tests/test_elliptic.py
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from cryspy import EllipticPoint

A, B, P = 2, 3, 97    # Y^2 = X^3 + 2X + 3 mod 97


def all_points(a, b, p):
    points = [EllipticPoint.infinity(a, b, p)]
    for x in range(p):
        for y in range(p):
            if (y*y - x**3 - a*x - b) % p == 0:
                points.append(EllipticPoint(x, y, a, b, p))
    return points


def test_group_laws():
    points = all_points(A, B, P)
    O = points[0]
    n = len(points)
    assert abs(n - (P + 1)) <= 2 * P**0.5    # Hasse bound
    for Q in points:
        assert Q + O == Q and O + Q == Q
        assert Q + (-Q) == O
        assert Q - Q == O
        assert n * Q == O    # Lagrange: the order of Q divides n
        assert 2 * Q == Q + Q and 3 * Q == Q + Q + Q
        assert -5 * Q == -(5 * Q)
        for R in points[::7]:
            assert Q + R == R + Q
            assert (Q + R) - R == Q
    for Q in points[::11]:
        for R in points[::13]:
            for S in points[::17]:
                assert (Q + R) + S == Q + (R + S)


def test_small_example():
    # Y^2 = X^3 + 2X + 3 mod 97: (3, 6) is on it, and 2 * (3, 6) = (80, 10)
    Q = EllipticPoint(3, 6, A, B, P)
    assert Q + Q == EllipticPoint(80, 10, A, B, P)
    assert sum([Q, Q, Q]) == 3 * Q


def test_not_on_curve():
    try:
        EllipticPoint(1, 1, A, B, P)
    except ValueError:
        return
    assert False, "(1, 1) is not on the curve"


def test_lift_x():
    from cryspy import lift_x, sqrt_mod
    for p in (97, 101, 113, 2**61 - 1, 2**127 - 1):    # 113 has p - 1 = 16 * 7
        for n in range(1, 60):
            y = sqrt_mod(n, p)
            if y is None:
                assert pow(n, (p - 1) // 2, p) == p - 1
            else:
                assert y * y % p == n and y <= p - y
    count = 0
    for x in range(P):
        rhs = (x**3 + A*x + B) % P
        has_point = any((y*y - rhs) % P == 0 for y in range(P))
        try:
            Q = lift_x(x, A, B, P)
        except ValueError:
            assert not has_point
            continue
        assert has_point and Q.X == x and Q == EllipticPoint.from_x(x, A, B, P)
        count += 1
    assert count > 0


if __name__ == "__main__":
    test_group_laws()
    test_small_example()
    test_not_on_curve()
    print("ok")
