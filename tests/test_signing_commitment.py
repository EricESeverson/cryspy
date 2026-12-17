"""Signatures and commitments, built on the groups in groups.py and elliptic.py.

Run from the repo folder with:  python3 -m pytest tests/test_signing_commitment.py
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest

from cryspy.commitment import (ECPedersenCommitment, HashCommitment,
                               PedersenCommitment, hash_to_point)
from cryspy.elliptic import EllipticCurve
from cryspy.groups import ZpStar
from cryspy.signing import (SECP256K1, SECP256K1_G, SECP256K1_N,
                            DSASignatureStack, ECDSASignatureStack,
                            ElGamalSignatureStack, RSASignatureStack,
                            sign_DSA_group, verify_DSA_group, x_coordinate)

# The class curve y^2 = x^3 + 2x + 2 over F_17 has 19 points, a prime,
# so (5, 1) has order 19.
CLASS_CURVE = EllipticCurve(2, 2, 17)
CLASS_G = CLASS_CURVE.point(5, 1)

# 1019 = 2 * 509 + 1, and 4 = 2^2 has order 509 mod 1019.
DSA_P, DSA_Q, DSA_G = 1019, 509, 4


def make_stacks():
    rsa_n, rsa_d, rsa_e = RSASignatureStack.generate_keys(bits=512)
    rsa = RSASignatureStack(rsa_n)
    elgamal = ElGamalSignatureStack(*ElGamalSignatureStack.generate_params(64))
    dsa = DSASignatureStack(*DSASignatureStack.generate_params(256, 64))
    ecdsa = ECDSASignatureStack()
    return [(rsa, rsa_d, rsa_e), (elgamal, *elgamal.generate_keys()),
            (dsa, *dsa.generate_keys()), (ecdsa, *ecdsa.generate_keys())]


@pytest.mark.parametrize("stack, secret, public", make_stacks())
def test_signature_stacks(stack, secret, public):
    sig = stack.sign("pay Bob 5 coins", secret)
    assert stack.verify("pay Bob 5 coins", sig, public)
    assert not stack.verify("pay Bob 500 coins", sig, public)
    assert not stack.verify("pay Bob 5 coins", "zz" + sig[2:], public)


def test_dsa_group_matches_dsa_mod_p():
    """The generic DSA in ZpStar is the DSA written out by hand."""
    x = 123
    y = pow(DSA_G, x, DSA_P)
    for msg in ["a", "b", "c"]:
        r, s = sign_DSA_group(msg, x, ZpStar(DSA_P), DSA_G, DSA_Q)
        # verify by hand
        w = pow(s, -1, DSA_Q)
        h = int.from_bytes(__import__("hashlib").sha256(msg.encode()).digest(), "big") % DSA_Q
        u1, u2 = h * w % DSA_Q, r * w % DSA_Q
        assert pow(DSA_G, u1, DSA_P) * pow(y, u2, DSA_P) % DSA_P % DSA_Q == r


def test_ecdsa_on_class_curve():
    d = 7
    Q = CLASS_CURVE.power(CLASS_G, d)
    for msg in ["hi", "there", "Eve"]:
        sig = sign_DSA_group(msg, d, CLASS_CURVE, CLASS_G, 19, x_coordinate)
        assert verify_DSA_group(msg, sig, Q, CLASS_CURVE, CLASS_G, 19, x_coordinate)


def test_ecdsa_rejects_point_off_curve():
    stack = ECDSASignatureStack()
    d, Q = stack.generate_keys()
    sig = stack.sign("hi", d)
    assert stack.verify("hi", sig, Q)
    assert not stack.verify("hi", sig, (Q.X, Q.Y + 1))
    assert not stack.verify("hi", sig, None)


def test_secp256k1_generator_order():
    assert SECP256K1_G in SECP256K1
    assert SECP256K1.power(SECP256K1_G, SECP256K1_N).is_infinity()


def test_pedersen_mod_p_unchanged():
    """The mod p commitments are the same as before the groups rewrite
    (the PROJECT.md challenge depends on this)."""
    c = PedersenCommitment(1045708599520777588006398931313, 3, 5)
    assert [c.commit(str(d), "abc123") for d in range(3)] == [
        "038b36f1c36965599d8a2eca82",
        "0c3e3a36d5ebfbf6c151532835",
        "0bcf284f01f6703dc4bb03ff29",
    ]


@pytest.mark.parametrize("scheme", [
    PedersenCommitment(1045708599520777588006398931313, 3, 5),
    ECPedersenCommitment(),
    HashCommitment(),
])
def test_commit_and_open(scheme):
    salt = scheme.generate_salt()
    c = scheme.commit("1", salt)
    assert scheme.verify(c, "1", salt)
    assert not scheme.verify(c, "0", salt)


def test_ec_pedersen():
    scheme = ECPedersenCommitment()
    assert scheme.h in SECP256K1
    assert scheme.h == hash_to_point(SECP256K1, "cryspy Pedersen H")
    c = scheme.commit("hello", "ab")
    assert len(c) == 66 and c[:2] in ("02", "03")


def test_ec_pedersen_is_homomorphic():
    """Adding commitments adds the messages and the salts."""
    s = ECPedersenCommitment()
    E, G, H = s.group, s.g, s.h

    def C(m, r):
        return E.op(E.power(G, m), E.power(H, r))

    assert E.op(C(3, 5), C(4, 6)) == C(7, 11)
