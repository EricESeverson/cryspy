"""AESCipher against the published test vectors, and in a CryptoStack.

Run from the repo folder with:  python3 tests/test_aes.py
"""

import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from cryspy import CryptoStack, TextEncoder
from cryspy.aes import (AESCipher, FIELD, SBOX, byte_to_poly, expand_key,
                        multiply, poly_to_byte, state_to_bytes)

# FIPS-197 Appendix C: one plaintext, three keys
PLAIN = bytes.fromhex("00112233445566778899aabbccddeeff")
FIPS = {
    128: ("000102030405060708090a0b0c0d0e0f",
          "69c4e0d86a7b0430d8cdb78070b4c55a"),
    192: ("000102030405060708090a0b0c0d0e0f1011121314151617",
          "dda97ca4864cdfe06eaf70a0ec0d7191"),
    256: ("000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f",
          "8ea2b7ca516745bfeafc49904b496089"),
}


def test_fips_vectors():
    for bits, (key, cipher_hex) in FIPS.items():
        aes = AESCipher(bits)
        key = bytes.fromhex(key)
        assert aes.encrypt_block(PLAIN, key).hex() == cipher_hex
        assert aes.decrypt_block(bytes.fromhex(cipher_hex), key) == PLAIN


def test_kung_fu_example():
    """The example in issue #98."""
    aes = AESCipher(128)
    out = aes.encrypt_block(b"Two One Nine Two", "Thats my Kung Fu")
    assert out.hex().upper() == "29C3505F571420F6402299B31A02D73A"
    last_key = state_to_bytes(expand_key(b"Thats my Kung Fu")[10])
    assert last_key.hex().upper() == "28FDDEF86DA4244ACCC0A4FE3B316F26"


def test_sbox_known_values():
    assert SBOX[0x00] == 0x63
    assert SBOX[0x53] == 0xED
    assert sorted(SBOX) == list(range(256))


def test_multiply_matches_finite_field():
    rng = random.Random(1)
    for _ in range(500):
        a, b = rng.randrange(256), rng.randrange(256)
        expected = poly_to_byte(FIELD.multiply(byte_to_poly(a), byte_to_poly(b)))
        assert multiply(a, b) == expected
    assert multiply(0x57, 0x83) == 0xC1   # FIPS-197 section 4.2


def test_numbers_roundtrip():
    rng = random.Random(2)
    for bits in (128, 192, 256):
        aes = AESCipher(bits)
        key = rng.randbytes(bits // 8)
        for _ in range(5):
            m = rng.randrange(2 ** 128)
            assert aes.decrypt(aes.encrypt(m, key), key) == m


def test_stack_send_receive():
    for bits in (128, 192, 256):
        aes = AESCipher(bits)
        key = os.urandom(bits // 8)
        stack = CryptoStack(TextEncoder(), aes.block_size, aes)
        message = "Meet me by the finite field at x^8 + x^4 + x^3 + x + 1."
        assert stack.receive(stack.send(message, key), key) == message


def test_trace_steps():
    aes = AESCipher(128)
    steps = aes.trace(b"Two One Nine Two", "Thats my Kung Fu")
    names = [name for _, name, _ in steps]
    assert names[:2] == ["input", "add_round_key"]
    assert names.count("mix_columns") == 9
    assert len(steps) == 2 + 9 * 4 + 3



def test_simplified_aes():
    """Published example: plaintext 0110 1111 0110 1011, key 1010 0111 0011 1011."""
    from cryspy.aes import SAES_SBOX, SimplifiedAESCipher
    assert SAES_SBOX == [9, 4, 10, 11, 13, 1, 8, 5, 6, 2, 0, 3, 12, 14, 15, 7]
    saes = SimplifiedAESCipher()
    assert saes.round_keys(0xA73B) == [0xA73B, 0x1C27, 0x7651]
    assert saes.encrypt(0x6F6B, 0xA73B) == 0x0738
    assert all(saes.decrypt(saes.encrypt(m, 0x1234), 0x1234) == m for m in range(0, 2 ** 16, 97))
    stack = CryptoStack(TextEncoder(), saes.block_size, saes)
    assert stack.receive(stack.send("Hi there", "ok"), "ok") == "Hi there"


def test_derive_key_lengths():
    from cryspy.aes import derive_key
    secret = 2 ** 300 + 12345
    for bits in (16, 128, 192, 256):
        key = derive_key(secret, bits)
        assert len(key) == bits // 8
    import hashlib
    assert derive_key(5, 128) == hashlib.sha256(bytes([5])).digest()[:16]
    assert derive_key(5, 128) != derive_key(6, 128)


def test_derive_key_from_a_field_element():
    from cryspy import FieldStar, FiniteField, Polynomial, derive_key, group_protocols
    F = FiniteField(2, Polynomial([1, 1, 0, 1, 1, 0, 0, 0, 1]))   # the AES field
    G, g = FieldStar(F), F.element([1, 1])
    a, b = 77, 200
    A, B = group_protocols.dh_public(G, g, a), group_protocols.dh_public(G, g, b)
    shared_a, shared_b = group_protocols.dh_shared(G, B, a), group_protocols.dh_shared(G, A, b)
    assert derive_key(shared_a, 128, G) == derive_key(shared_b, 128, G)
    assert len(derive_key(shared_a, 256, G)) == 32


def test_diffie_hellman_then_aes():
    """Alice and Bob agree on g^ab, derive the same key, and talk with AES."""
    from cryspy import SimplifiedAESCipher, derive_key, next_prime
    rng = random.Random(3)
    p = next_prime(2 ** 300)
    g = 5
    a, b = rng.randrange(2, p - 1), rng.randrange(2, p - 1)
    A, B = pow(g, a, p), pow(g, b, p)
    alice_secret, bob_secret = pow(B, a, p), pow(A, b, p)
    assert alice_secret == bob_secret
    for bits in (128, 192, 256):
        aes = AESCipher(bits)
        stack = CryptoStack(TextEncoder(), aes.block_size, aes)
        sent = stack.send("Attack at dawn", derive_key(alice_secret, bits))
        assert stack.receive(sent, derive_key(bob_secret, bits)) == "Attack at dawn"
    saes = SimplifiedAESCipher()
    stack = CryptoStack(TextEncoder(), saes.block_size, saes)
    sent = stack.send("Hi", derive_key(alice_secret, 16))
    assert stack.receive(sent, derive_key(bob_secret, 16)) == "Hi"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
