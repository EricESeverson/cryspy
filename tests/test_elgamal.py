"""ElGamalCipher in a CryptoStack: what is sent comes back with the right a.

Run from the repo folder with:  python3 tests/test_elgamal.py
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from cryspy import CryptoStack, ElGamalCipher, TextEncoder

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


if __name__ == "__main__":
    test_elgamal_stack()
    print("ok")
