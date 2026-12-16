"""ElGamal ciphers in a CryptoStack: what is sent comes back with the right a.
ElGamalCipher is mod p; GroupElGamalCipher runs the same ElGamal in F_(2^n)
and on elliptic curves.

Run from the repo folder with:  python3 -m pytest tests/test_elgamal.py
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import random

import pytest

from cryspy import (CryptoStack, ECElGamalCipher, ElGamalCipher,
                    F2nElGamalCipher, TextEncoder)
from cryspy.groups import SECP256K1_G, EllipticCurve

P, G = 1000003, 2
A_SECRET = 123456
A_PUBLIC = pow(G, A_SECRET, P)


def test_elgamal_stack():
    cipher = ElGamalCipher(P, G)
    c1, c2 = divmod(cipher.encrypt(5, A_PUBLIC), P)
    assert c2 == 5 * pow(c1, A_SECRET, P) % P
    stack = CryptoStack(TextEncoder(), cipher.block_size, cipher)
    text = stack.send("Hello, ElGamal!", A_PUBLIC)
    # decrypt is the receiver's to write: c2 / c1^a
    def decrypt(num, key):
        c1, c2 = divmod(num, P)
        return c2 * pow(c1, P - 1 - key, P) % P
    cipher.decrypt = decrypt
    assert stack.receive(text, A_SECRET) == "Hello, ElGamal!"


def test_elgamal_decrypt():
    """ElGamalCipher now decrypts by itself, and gives the same answer as
    the decrypt above."""
    cipher = ElGamalCipher(P, G)
    for m in [0, 1, 5, P - 1]:
        c = cipher.encrypt(m, A_PUBLIC)
        assert c < cipher.mod
        assert cipher.decrypt(c, A_SECRET) == m


SMALL_CURVE = EllipticCurve(3, 7, 10007)        # 10007 = 3 mod 4
SMALL_G = (1, 7439)
CLASS_CURVE = EllipticCurve(2, 2, 17)           # 17 = 1 mod 4, |E| = 19


def ciphers():
    return [
        (ElGamalCipher(P, G), G),
        (F2nElGamalCipher(0b100011011, 3), 3),  # 3 generates F_256*
        (ECElGamalCipher(), SECP256K1_G),
        (ECElGamalCipher(SMALL_CURVE, SMALL_G, tries_bits=4), SMALL_G),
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


def test_koblitz_embedding():
    cipher = ECElGamalCipher(SMALL_CURVE, SMALL_G, tries_bits=4)
    for m in random.Random(1).sample(cipher.messages, 50):
        P = cipher.embed(m)
        assert P in SMALL_CURVE and cipher.unembed(P) == m
        assert cipher.from_int(cipher.to_int(P)) == P
    assert cipher.from_int(cipher.to_int(None)) is None


def test_class_curve():
    """p = 1 mod 4, so y is found by search, and with K = 4 some blocks
    have no point: those raise."""
    cipher = ECElGamalCipher(CLASS_CURVE, (5, 1), tries_bits=2)
    a = 7
    A = CLASS_CURVE.power((5, 1), a)
    worked = 0
    for m in cipher.messages:
        try:
            c = cipher.encrypt(m, A)
        except ValueError:
            continue
        assert cipher.decrypt(c, a) == m
        worked += 1
    assert worked > 0


def test_not_on_curve():
    with pytest.raises(ValueError):
        ECElGamalCipher(CLASS_CURVE, (5, 2))


if __name__ == "__main__":
    test_elgamal_stack()
    print("ok")
