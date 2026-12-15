"""The groups in groups.py, and the dunder methods that make them read like math.

From Eric's PR #102, cut down to the parts that test groups.py (that PR's
dlog and Diffie-Hellman/ElGamal tests went with its other modules).

Run from the repo folder with:  python3 -m pytest tests/test_groups.py
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest

from cryspy.groups import (Element, EllipticCurve, F2nStar, ZpStar, _roots,
                           count_points, hasse_candidates)

CLASS_CURVE = EllipticCurve(2, 2, 17)            # the class example
AES_FIELD = F2nStar(0b100011011)                 # F_256


def first_point(E):
    """The point with the smallest x."""
    for x in range(E.p):
        found = _roots(x, (x ** 3 + E.a * x + E.b) % E.p, E.p)
        if found:
            return found[0]


# ---------- the groups ----------

def test_class_curve():
    assert CLASS_CURVE.order() == 19
    assert CLASS_CURVE.power((5, 1), 2) == (6, 3)
    assert CLASS_CURVE.power((5, 1), 19) is None
    assert len(CLASS_CURVE.points()) == 19
    assert all(CLASS_CURVE.is_point(P) for P in CLASS_CURVE.points())


def test_aes_field():
    assert AES_FIELD.op(0x57, 0x83) == 0xc1      # the example in FIPS 197
    assert all(AES_FIELD.op(a, AES_FIELD.inv(a)) == 1 for a in range(1, 256))


@pytest.mark.parametrize("a, b, p", [(2, 2, 17), (2, 2, 1000003), (3, 7, 10007), (1, 1, 101)])
def test_curve_order(a, b, p):
    E = EllipticCurve(a, b, p)
    N = count_points(a, b, p)
    P = first_point(E)
    assert E.is_point(P)
    assert E.power(P, N) is None
    assert N in hasse_candidates(E, P)


# ---------- the dunder methods ----------

def test_membership():
    assert (5, 1) in CLASS_CURVE and None in CLASS_CURVE
    assert (5, 2) not in CLASS_CURVE
    assert (22, 1) not in CLASS_CURVE            # 22 = 5 mod 17, but not reduced
    assert "hi" not in CLASS_CURVE
    assert 3 in ZpStar(17) and 0 not in ZpStar(17) and 17 not in ZpStar(17)
    assert 255 in AES_FIELD and 256 not in AES_FIELD


def test_equal_groups():
    assert ZpStar(17) == ZpStar(17) and ZpStar(17) != ZpStar(19)
    assert EllipticCurve(2, 2, 17) == EllipticCurve(19, -15, 17)   # same a, b mod 17
    assert ZpStar(17) != EllipticCurve(2, 2, 17)
    assert len({ZpStar(17), ZpStar(17), ZpStar(19)}) == 2
    assert repr(ZpStar(17)) == "ZpStar(p=17)"
    assert repr(CLASS_CURVE) == "EllipticCurve(a=2, b=2, p=17)"


def test_call_checks_membership():
    assert isinstance(CLASS_CURVE((5, 1)), Element)
    with pytest.raises(ValueError):
        CLASS_CURVE((5, 2))
    with pytest.raises(ValueError):
        ZpStar(17)(0)


def test_curve_notation():
    E = CLASS_CURVE
    P = E((5, 1))
    assert (P + P).value == (6, 3) == (2 * P).value == (P * 2).value == (P ** 2).value
    assert 19 * P == E(None) and not (19 * P)    # the identity is falsy
    assert P - P == E(None) and P + -P == E(None)
    assert 3 * P + 4 * P == 7 * P


def test_mod_p_notation():
    G = ZpStar(17)
    g, h = G(3), G(5)
    assert (g * h).value == 15 and (g ** 2).value == 9
    assert (g / g).value == 1 and (g * ~g).value == 1 and (g ** -1 * g).value == 1
    with pytest.raises(TypeError):
        g * 3                                    # would be 3^3, not 9: not allowed
    with pytest.raises(TypeError):
        g + h
    with pytest.raises(TypeError):
        -g


def test_mixing_groups_raises():
    with pytest.raises(ValueError):
        ZpStar(17)(3) * ZpStar(19)(3)


def test_elements_hash():
    E = CLASS_CURVE
    assert len({E((5, 1)), 20 * E((5, 1)), E((6, 3))}) == 2
