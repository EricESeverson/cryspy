"""Elliptic curves and F_(2^n) (curves.py) as groups and message spaces:
the dlogs, Diffie-Hellman and ElGamal written once for every group run on
them, and so do ElGamalCipher and a CryptoStack.

Run from the repo folder with:  python3 -m pytest tests/test_curves.py
"""

import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest

from cryspy import CryptoStack, ElGamalCipher, TextEncoder, dlog
from cryspy.curves import (SECP256K1, SECP256K1_G, ECElGamalCipher, EllipticCurve,
                           F2nElGamalCipher, F2nStar, _roots, count_points,
                           hasse_candidates)
from cryspy.group_dlog import dlog_bsgs, dlog_pohlig_hellman, dlog_rho
from cryspy.group_protocols import (dh_public, dh_shared, elgamal_decrypt,
                                    elgamal_encrypt, private_exponent)
from cryspy.groups import Element, Zn, ZpStar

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
GROUPS = [(AES_FIELD, 3), (CLASS_CURVE, (5, 1)),
          (EllipticCurve(3, 7, 10007), first_point(EllipticCurve(3, 7, 10007)))]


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


def test_secp256k1_generator_order():
    assert SECP256K1.is_point(SECP256K1_G)
    assert SECP256K1.power(SECP256K1_G, SECP256K1.order()) is None


# ---------- the dlogs ----------

@pytest.mark.parametrize("f", ALL, ids=lambda f: f.__name__)
@pytest.mark.parametrize("G, g", GROUPS, ids=lambda x: type(x).__name__)
def test_dlog(f, G, g):
    for x in random.Random(1).sample(range(1, 1000), 10):
        h = G.power(g, x)
        y = f(G, g, h)
        assert G.power(g, y) == h


@pytest.mark.parametrize("G, g", GROUPS, ids=lambda x: type(x).__name__)
def test_front_door_dlog(G, g):
    """cryspy.dlog(g, h, G) takes these groups with no curve-specific code."""
    h = G.power(g, 200)
    assert G.power(g, dlog(g, h, G)) == h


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
    assert (5, 1) in CLASS_CURVE and None in CLASS_CURVE
    assert (5, 2) not in CLASS_CURVE
    assert (22, 1) not in CLASS_CURVE            # 22 = 5 mod 17, but not reduced
    assert "hi" not in CLASS_CURVE
    assert 255 in AES_FIELD and 256 not in AES_FIELD and 0 not in AES_FIELD


def test_equal_groups():
    assert EllipticCurve(2, 2, 17) == EllipticCurve(19, -15, 17)   # same a, b mod 17
    assert ZpStar(17) != EllipticCurve(2, 2, 17)
    assert repr(CLASS_CURVE) == "EllipticCurve(a=2, b=2, p=17)"
    assert F2nStar(0b100011011) == AES_FIELD and F2nStar(0b10011) != AES_FIELD


def test_call_checks_membership():
    assert isinstance(CLASS_CURVE((5, 1)), Element)
    with pytest.raises(ValueError):
        CLASS_CURVE((5, 2))


def test_curve_notation():
    E = CLASS_CURVE
    P = E((5, 1))
    assert (P + P).value == (6, 3) == (2 * P).value == (P * 2).value == (P ** 2).value
    assert 19 * P == E(None) and not (19 * P)    # the identity is falsy
    assert P - P == E(None) and P + -P == E(None)
    assert 3 * P + 4 * P == 7 * P


def test_curves_and_zn_do_not_mix():
    with pytest.raises(ValueError):
        CLASS_CURVE((5, 1)) + Zn(19)(1)


def test_elements_hash():
    E = CLASS_CURVE
    assert len({E((5, 1)), 20 * E((5, 1)), E((6, 3))}) == 2


# ---------- the message spaces ----------

SMALL_CURVE = EllipticCurve(3, 7, 10007, tries_bits=4)   # 10007 = 3 mod 4
SMALL_G = (1, 7439)


def test_koblitz_embedding():
    E = SMALL_CURVE
    for m in random.Random(1).sample(range(2 ** E.bits), 50):
        P = E.embed(m)
        assert P in E and E.unembed(P) == m
        assert E.from_bytes(E.to_bytes(P)) == P
        assert len(E.to_bytes(P)) == E.nbytes
    assert E.from_bytes(E.to_bytes(None)) is None


def test_f2n_embedding():
    G = AES_FIELD
    assert G.bits == 7 and G.nbytes == 1
    for m in range(2 ** G.bits):
        assert G.embed(m) in G and G.unembed(G.embed(m)) == m
        assert G.from_bytes(G.to_bytes(G.embed(m))) == G.embed(m)


# ---------- ElGamal in a CryptoStack ----------

def ciphers():
    return [
        (F2nElGamalCipher(0b100011011, 3), 3),  # 3 generates F_256*
        (ElGamalCipher(AES_FIELD, 3), 3),       # the same cipher
        (ECElGamalCipher(), SECP256K1_G),
        (ECElGamalCipher(SMALL_CURVE, SMALL_G, tries_bits=4), SMALL_G),
        (ElGamalCipher(SMALL_CURVE, SMALL_G), SMALL_G),
    ]


@pytest.mark.parametrize("cipher, g", ciphers(), ids=lambda x: type(x).__name__)
def test_stack_in_every_group(cipher, g):
    G_ = cipher.group
    a = random.randrange(1, G_.order())
    A = G_.power(g, a)
    stack = CryptoStack(TextEncoder(), cipher.block_size, cipher)
    text = stack.send("Hello, ElGamal in any group!", A)
    assert stack.receive(text, a) == "Hello, ElGamal in any group!"
    # the wrong secret gets the wrong blocks back
    ints = stack.encrypt("Hello, ElGamal in any group!", A)
    right = [cipher.decrypt(c, a) for c in ints[1:]]
    wrong = [cipher.decrypt(c, a + 1) for c in ints[1:]]
    assert right != wrong


def test_ec_cipher_tries_bits():
    """tries_bits on the cipher sets the curve's embedding; the curve is
    the same group."""
    cipher = ECElGamalCipher(EllipticCurve(3, 7, 10007), SMALL_G, tries_bits=4)
    assert cipher.group.K == 16 and cipher.group == SMALL_CURVE
    assert cipher.block_size == (10007 // 16).bit_length() - 1


def test_class_curve_cipher():
    """p = 1 mod 4, so y is found by search, and with K = 4 some blocks
    have no point: those raise."""
    cipher = ECElGamalCipher(CLASS_CURVE, (5, 1), tries_bits=2)
    E = cipher.group
    a = 7
    A = E.power((5, 1), a)
    worked = 0
    for m in range(E.p // E.K):
        try:
            P = E.embed(m)
        except ValueError:
            continue
        c = cipher.encrypt(P, A)
        assert E.unembed(cipher.decrypt(c, a)) == m
        worked += 1
    assert worked > 0


def test_not_on_curve():
    with pytest.raises(ValueError):
        ECElGamalCipher(CLASS_CURVE, (5, 2))
