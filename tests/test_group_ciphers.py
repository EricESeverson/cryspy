"""GroupCipher and GroupPowerCipher, and the addition, multiplication and
power ciphers they turn into in Zp and ZpStar.

Run from the repo folder with:  python3 -m pytest tests/test_group_ciphers.py
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest

from cryspy import (AdditionCipher, CryptoStack, GroupCipher, GroupPowerCipher,
                    MultiplicationCipher, PowerCipher, TextEncoder)
from cryspy.groups import Zp, ZpStar


def test_addition_cipher_is_num_plus_key():
    c = AdditionCipher(26)
    for key in range(26):
        for m in range(26):
            assert c.encrypt(m, key) == (m + key) % 26
            assert c.decrypt(c.encrypt(m, key), key) == m


def test_multiplication_cipher_is_num_times_key():
    c = MultiplicationCipher(26)
    for key in [1, 3, 5, 7, 25]:                 # relatively prime to 26
        assert c.is_valid(key)
        for m in range(26):
            assert c.encrypt(m, key) == m * key % 26
            assert c.decrypt(c.encrypt(m, key), key) == m
    with pytest.raises(ValueError):
        c.decrypt(0, 2)                          # 2 has no inverse mod 26


def test_power_cipher_is_num_to_the_key():
    c = PowerCipher(257)
    for key in [3, 5, 7, 255]:                   # relatively prime to 256
        for m in range(257):
            assert c.encrypt(m, key) == pow(m, key, 257)
            assert c.decrypt(c.encrypt(m, key), key) == m


def test_group_cipher_in_zpstar_multiplies():
    c = GroupCipher(ZpStar(257), range(1, 257), 257)
    for key in [2, 100, 256]:
        for m in range(1, 257):
            assert c.encrypt(m, key) == m * key % 257
            assert c.decrypt(c.encrypt(m, key), key) == m


def test_the_classes_are_the_group_ciphers():
    assert AdditionCipher(26).group == Zp(26)
    assert MultiplicationCipher(26).group == Zp(26)
    assert PowerCipher(257).group == ZpStar(257)
    assert isinstance(AdditionCipher(26), GroupCipher)
    assert isinstance(MultiplicationCipher(26), GroupPowerCipher)
    assert isinstance(PowerCipher(257), GroupPowerCipher)


@pytest.mark.parametrize("cipher, key", [
    (AdditionCipher(256), 77),
    (MultiplicationCipher(256), 77),
    (PowerCipher(257), 77),
])
def test_in_a_stack(cipher, key):
    stack = CryptoStack(TextEncoder(), 8, cipher)
    assert stack.receive(stack.send("Hello, groups!", key), key) == "Hello, groups!"
