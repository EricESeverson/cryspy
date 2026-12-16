"""The groups in groups.py, the dlogs and protocols written once for every
group, and the dunder methods that make groups read like math.

Run from the repo folder with:  python3 -m pytest tests/test_groups.py
"""

import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest

from cryspy.discrete_log import dlog_window
from cryspy.group_dlog import dlog_bsgs, dlog_pohlig_hellman, dlog_rho
from cryspy.group_protocols import (dh_public, dh_shared, elgamal_decrypt,
                                    elgamal_encrypt, private_exponent)
from cryspy.groups import Element, Zn, ZpStar


def ph_rho(G, g, h):
    return dlog_pohlig_hellman(G, g, h, solve=dlog_rho)


ALL = [dlog_bsgs, dlog_pohlig_hellman, ph_rho]
GROUPS = [(ZpStar(1019), 2), (ZpStar(1000003), 2), (Zn(1000), 3), (Zn(2 ** 20), 5)]


# ---------- the groups ----------

def test_power_is_native():
    """ZpStar and Zn do power their own way; it agrees with square-and-multiply."""
    from cryspy.groups import Group
    for G, g in GROUPS:
        for k in [0, 1, 2, 7, 1000, -3]:
            assert G.power(g, k) == Group.power(G, g, k)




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


# ---------- the dunder methods ----------

def test_membership():
    assert "hi" not in ZpStar(17)
    assert 3 in ZpStar(17) and 0 not in ZpStar(17) and 17 not in ZpStar(17)
    assert 0 in Zn(17) and 16 in Zn(17) and 17 not in Zn(17)


def test_equal_groups():
    assert ZpStar(17) == ZpStar(17) and ZpStar(17) != ZpStar(19)
    assert ZpStar(17) != Zn(17)
    assert len({ZpStar(17), ZpStar(17), ZpStar(19)}) == 2
    assert repr(ZpStar(17)) == "ZpStar(p=17)"
    assert repr(Zn(17)) == "Zn(n=17)"


def test_call_checks_membership():
    assert isinstance(ZpStar(17)(5), Element)
    with pytest.raises(ValueError):
        Zn(17)(17)
    with pytest.raises(ValueError):
        ZpStar(17)(0)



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


def test_zn_notation():
    """Zn is written +, so k * a is a power."""
    G = Zn(26)
    a, b = G(5), G(23)
    assert (a + b).value == 2 and (3 * a).value == 15 and (-a).value == 21
    assert (a - b).value == 8 and 26 * a == G(0) and not G(0)
    assert G.power(5, 3) == 15 == G.op(G.op(5, 5), 5)
    assert 0 in G and 26 not in G and Zn(26) != ZpStar(26)


def test_mixing_groups_raises():
    with pytest.raises(ValueError):
        ZpStar(17)(3) * ZpStar(19)(3)


def test_elements_hash():
    G = ZpStar(17)
    assert len({G(3), G(3) ** 17, G(9)}) == 2       # 3^17 = 3 mod 17
