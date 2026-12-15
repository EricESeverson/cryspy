"""Groups, generic dlogs, Diffie-Hellman and ElGamal.

Run from the repo folder with:  python3 -m pytest tests/test_groups.py
"""

import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest

from cryspy.dlog import dlog_window
from cryspy.group_dlog import dlog_bsgs, dlog_pohlig_hellman, dlog_rho
from cryspy.group_protocols import (dh_public, dh_shared, elgamal_decrypt,
                                    elgamal_encrypt, private_exponent)
from cryspy.groups import (EllipticCurve, F2nStar, ZpStar, _roots, count_points,
                           hasse_candidates)

CLASS_CURVE = EllipticCurve(2, 2, 17)            # the class example
AES_FIELD = F2nStar(0b100011011)                 # F_256


def first_point(E):
    """The point with the smallest x."""
    for x in range(E.p):
        found = _roots(x, (x ** 3 + E.a * x + E.b) % E.p, E.p)
        if found:
            return found[0]


def ph_rho(G, g, h):
    return dlog_pohlig_hellman(G, g, h, solve=dlog_rho)


ALL = [dlog_bsgs, dlog_pohlig_hellman, ph_rho]
GROUPS = [(ZpStar(1019), 2), (ZpStar(1000003), 2), (AES_FIELD, 3),
          (CLASS_CURVE, (5, 1)), (EllipticCurve(3, 7, 10007), first_point(EllipticCurve(3, 7, 10007)))]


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


# ---------- the dlogs ----------

@pytest.mark.parametrize("f", ALL, ids=lambda f: f.__name__)
@pytest.mark.parametrize("G, g", GROUPS, ids=lambda x: type(x).__name__)
def test_dlog(f, G, g):
    for x in random.Random(1).sample(range(1, 1000), 10):
        h = G.power(g, x)
        y = f(G, g, h)
        assert G.power(g, y) == h


def test_matches_dlog_py():
    G = ZpStar(1000003)
    for h in [5, 138662, 999999]:
        assert dlog_pohlig_hellman(G, 2, h) == dlog_window(2, h, 1000003)


def test_rho_prime_order():
    G, q = ZpStar(1000667), 500333               # safe prime: 4 has order q
    for x in random.Random(2).sample(range(q), 5):
        assert dlog_rho(G, 4, G.power(4, x), q) == x


def test_no_log():
    assert dlog_bsgs(ZpStar(23), 2, 5) is None   # 5 is not a power of 2 mod 23
    assert dlog_pohlig_hellman(ZpStar(23), 2, 5) is None


# ---------- Diffie-Hellman and ElGamal ----------

@pytest.mark.parametrize("G, g", GROUPS, ids=lambda x: type(x).__name__)
def test_diffie_hellman(G, g):
    a, b = private_exponent(G), private_exponent(G)
    assert dh_shared(G, dh_public(G, g, b), a) == dh_shared(G, dh_public(G, g, a), b)


@pytest.mark.parametrize("G, g", GROUPS, ids=lambda x: type(x).__name__)
def test_elgamal_and_eve(G, g):
    a = private_exponent(G)
    A = dh_public(G, g, a)
    m = G.power(g, 7)                            # some element to send
    c = elgamal_encrypt(G, g, A, m)
    assert elgamal_decrypt(G, a, c) == m
    a_eve = dlog_pohlig_hellman(G, g, A)         # Eve sees only g and A
    assert elgamal_decrypt(G, a_eve, c) == m
