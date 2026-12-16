"""ElGamalCipher in a CryptoStack: what is sent comes back with the right a.

Since v0.8.0 a ciphertext is a real pair (c1, c2), and ElGamalCipher works
in any group: ElGamalCipher(p, g) is ElGamalCipher(ZpStar(p), g).

Run from the repo folder with:  python3 -m pytest tests/test_elgamal.py
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import random

from cryspy import CryptoStack, ElGamalCipher, TextEncoder, Zn, ZpStar

P, G = 1000003, 2
A_SECRET = 123456
A_PUBLIC = pow(G, A_SECRET, P)


def test_elgamal_stack():
    cipher = ElGamalCipher(P, G)
    c1, c2 = cipher.encrypt(5, A_PUBLIC)
    assert c2 == 5 * pow(c1, A_SECRET, P) % P
    stack = CryptoStack(TextEncoder(), cipher.block_size, cipher)
    text = stack.send("Hello, ElGamal!", A_PUBLIC)
    # decrypt is the receiver's to write: c2 / c1^a
    def decrypt(pair, key):
        c1, c2 = pair
        return c2 * pow(c1, P - 1 - key, P) % P
    cipher.decrypt = decrypt
    assert stack.receive(text, A_SECRET) == "Hello, ElGamal!"


def test_elgamal_decrypt():
    """ElGamalCipher decrypts by itself, and gives the same answer as the
    decrypt above."""
    cipher = ElGamalCipher(P, G)
    for m in [1, 5, P - 1]:
        c = cipher.encrypt(m, A_PUBLIC)
        assert c in cipher.ciphertext_space
        assert cipher.decrypt(c, A_SECRET) == m


def test_elgamal_in_zpstar_and_zn():
    """The same cipher class in two groups. In Zn the operation is +, so
    the ciphertext is (k g, m + k A): easy to break, but still ElGamal."""
    for group, g in [(ZpStar(2 ** 127 - 1), 3), (Zn(2 ** 64), 12345)]:
        cipher = ElGamalCipher(group, g)
        a = random.randrange(1, group.order())
        A = group.power(g, a)
        stack = CryptoStack(TextEncoder(), cipher)
        message = "Hello, ElGamal in any group!"
        assert stack.receive(stack.send(message, A), a) == message
