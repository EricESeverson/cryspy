"""RSACipher in a CryptoStack: what is sent comes back with the right d.

Run from the repo folder with:  python3 tests/test_rsa.py
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from cryspy import CryptoStack, RSACipher, TextEncoder

P, Q, E = 1000003, 1000033, 65537
N = P * Q
D = pow(E, -1, (P - 1) * (Q - 1))


def test_rsa_stack():
    cipher = RSACipher(N)
    assert cipher.encrypt(2, E) == pow(2, E, N)
    stack = CryptoStack(TextEncoder(), cipher.block_size, cipher)
    text = stack.send("Hello, RSA!", E)
    assert stack.receive(text, D) == "Hello, RSA!"


if __name__ == "__main__":
    test_rsa_stack()
    print("ok")


def test_find_key():
    from cryspy import find_key, find_key_from_factors
    assert find_key_from_factors(E, N, [P, Q]) == D
    assert find_key(E, N) == D
