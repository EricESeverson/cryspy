"""Spaces, and one CryptoStack running every cipher.

Run from the repo folder with:  python3 -m pytest tests/test_spaces_and_stack.py
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import random

import pytest

import cryspy as cp
from cryspy import (AdditionCipher, AffineCipher, Bytes, Cipher, CryptoStack,
                    ElGamalCipher, ExponentiationCipher, MultiplicationCipher,
                    Pair, PowerCipher, RSACipher, TextCompressionEncoder,
                    TextEncoder, Zn, ZpStar)

MESSAGE = "Meet at the Winter Festival, 3:40 PM."


# ---------- the spaces ----------

def test_zn_is_the_old_range():
    space = Zn(5000)
    assert list(space) == list(range(5000))
    assert space.bits == 12 and space.nbytes == 2
    assert all(space.from_bytes(space.to_bytes(a)) == a for a in [0, 1, 4999])


def test_zpstar_embeds_n_plus_1():
    G = ZpStar(257)
    assert G.bits == 8
    assert [G.embed(n) for n in [0, 255]] == [1, 256]
    assert all(G.unembed(G.embed(n)) == n for n in range(256))


def test_bytes_and_pair():
    B = Bytes(4)
    assert B.embed(258) == b"\x00\x00\x01\x02" and B.unembed(b"\x00\x00\x01\x02") == 258
    assert b"abcd" in B and b"abc" not in B
    P = Pair(ZpStar(1019), Zn(70000))
    assert P.nbytes == 2 + 3
    assert P.from_bytes(P.to_bytes((1000, 65537))) == (1000, 65537)
    assert (1000, 65537) in P and (0, 1) not in P


# ---------- every cipher through the same stack ----------

P_RSA, Q_RSA, E_RSA = 1000003, 1000033, 65537
N_RSA = P_RSA * Q_RSA
D_RSA = pow(E_RSA, -1, (P_RSA - 1) * (Q_RSA - 1))
P127 = 2 ** 127 - 1
G_EL = ZpStar(P127)
A_EL = 2024


class XorBytesCipher(Cipher):
    """A cipher on bytes, to check the stack carries Bytes blocks.
    Not secure: the same key every block."""

    def __init__(self) -> None:
        self.message_space = Bytes(16)
        self.ciphertext_space = Bytes(16)

    def encrypt(self, num: bytes, key: bytes) -> bytes:
        return bytes(x ^ y for x, y in zip(num, key))

    def decrypt(self, num: bytes, key: bytes) -> bytes:
        return self.encrypt(num, key)


CASES = [
    # (cipher, block_size or None, encrypt key, decrypt key)
    (AdditionCipher(256), 8, 77, 77),
    (AdditionCipher(5000), None, 1234, 1234),
    (MultiplicationCipher(256), 8, 77, 77),
    (AffineCipher(2 ** 16), 16, (12345, 777), (12345, 777)),
    (PowerCipher(257), 8, 3, 3),
    (PowerCipher(P127), None, 65537, 65537),
    (RSACipher(N_RSA), None, E_RSA, D_RSA),
    (ElGamalCipher(P127, 3), None, G_EL.power(3, A_EL), A_EL),
    (ElGamalCipher(Zn(2 ** 32), 7), None, Zn(2 ** 32).power(7, 99), 99),
    (AdditionCipher(ZpStar(1019)), None, 5, 5),
    (PowerCipher(ZpStar(1019)), None, 5, 5),
    (XorBytesCipher(), None, bytes(range(16)), bytes(range(16))),
]


@pytest.mark.parametrize("cipher, block_size, ekey, dkey", CASES,
                         ids=lambda x: type(x).__name__ if isinstance(x, Cipher) else "")
@pytest.mark.parametrize("text_format", ["hex", "base64"])
def test_every_cipher_in_a_stack(cipher, block_size, ekey, dkey, text_format):
    stack = CryptoStack(TextEncoder(), block_size, cipher, text_format)
    assert stack.receive(stack.send(MESSAGE, ekey), dkey) == MESSAGE


def test_exponentiation_cipher_in_a_stack():
    """Brute force decrypt, so a small modulus."""
    stack = CryptoStack(TextEncoder(), 8, ExponentiationCipher(263))
    assert stack.receive(stack.send("hi", 5), 5) == "hi"


def test_cipher_second_argument():
    stack = CryptoStack(TextEncoder(), RSACipher(N_RSA))
    assert stack.block_size == N_RSA.bit_length() - 1
    assert stack.receive(stack.send(MESSAGE, E_RSA), D_RSA) == MESSAGE


def test_block_size_too_big():
    with pytest.raises(ValueError):
        CryptoStack(TextEncoder(), 9, PowerCipher(257))
    with pytest.raises(ValueError):
        CryptoStack(TextEncoder(), 9, ElGamalCipher(257, 3))   # ZpStar(257) carries 8


def test_compression_encoder_stack():
    corpus = "the quick brown fox jumps over the lazy dog " * 20
    encoder = TextCompressionEncoder(corpus)
    for cipher, ekey, dkey in [(RSACipher(N_RSA), E_RSA, D_RSA),
                               (ElGamalCipher(P127, 3), G_EL.power(3, A_EL), A_EL)]:
        stack = CryptoStack(encoder, cipher, random_bits=4)
        text = "the lazy dog jumps over the quick brown fox"
        assert stack.receive(stack.send(text, ekey), dkey) == text


def test_old_style_cipher():
    """A cipher written before v0.8.0, setting messages and mod, still works."""
    class Caesar(Cipher):
        def __init__(self) -> None:
            self.messages = range(256)
            self.mod = 256

        def encrypt(self, num, key):
            return (num + key) % 256

    cipher = Caesar()
    assert cipher.message_space == Zn(256) and cipher.ciphertext_space == Zn(256)
    assert 255 in cipher.messages
    stack = CryptoStack(TextEncoder(), 8, cipher)
    assert stack.receive(stack.send("hello", 3), 3) == "hello"   # brute force decrypt


def test_old_send_format_unchanged():
    """Ciphers on numbers send exactly the bytes v0.7.0 sent: padding count,
    then every ciphertext, each in ((mod - 1).bit_length() + 7) // 8 bytes."""
    stack = CryptoStack(TextEncoder(), 16, AdditionCipher(2 ** 16))
    ints = stack.encrypt("ab", 1)
    text = stack.send("ab", 1)
    assert len(bytes.fromhex(text)) == 2 * len(ints)


# ---------- Element notation and dlogs ----------

def test_element_notation():
    G = ZpStar(1019)
    g, h = G(2), G(3)
    assert (g * h).value == 6 and (g ** 10).value == 1024 % 1019
    assert (g / g) == G(1) and ~g * g == G(1)
    Z = Zn(26)
    a = Z(5)
    assert (3 * a).value == 15 and (a + a).value == 10 and (-a).value == 21


def test_generic_dlog_agrees_with_int_dlog():
    p = 1000003
    G = ZpStar(p)
    rng = random.Random(3)
    for _ in range(5):
        x = rng.randrange(1, p - 1)
        h = pow(2, x, p)
        mine = cp.group_dlog.dlog_pohlig_hellman(G, 2, h)
        assert mine == cp.dlog(2, h, p) == cp.dlog(2, h, G) == cp.dlog(G(2), G(h), G)
        assert cp.group_dlog.dlog_bsgs(G, 2, h) == mine


def test_dlog_front_door_in_zn():
    Z = Zn(1000)
    assert Z.power(3, cp.dlog(3, 999, Z)) == 999       # 3x = 999 mod 1000: x = 333
