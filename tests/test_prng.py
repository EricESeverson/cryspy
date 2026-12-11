"""Tests for prng.py, checked against published values where they exist."""

import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from prng import (
    blum_blum_shub,
    chacha20,
    chacha20_block,
    hash_based_generator,
    linear_feedback_shift_register,
    linear_congruential_generator,
    mersenne_twister,
)

from sequence_analysis import find_period



def test_lfsr_maximal_period():
    bits = linear_feedback_shift_register(seed=0xACE1, taps=[16, 14, 13, 11],
                                          width=16, n=2 * 65535)
    assert set(bits) == {0, 1}
    assert find_period(bits) == (0, 65535)


def test_lfsr_packing():
    bits = linear_feedback_shift_register(0xACE1, [16, 14, 13, 11], 16, 80)
    packed = linear_feedback_shift_register(0xACE1, [16, 14, 13, 11], 16, 10,
                                            bits_per_value=8)
    assert packed == [int("".join(map(str, bits[8 * i:8 * i + 8])), 2)
                      for i in range(10)]


def test_mersenne_twister_reference_values():
    # Matsumoto and Nishimura's default seed 5489: first output, and the
    # 10000th output (the value the C++ standard requires of std::mt19937).
    values = mersenne_twister(5489, 10000)
    assert values[0] == 3499211612
    assert values[-1] == 4123659995


def test_chacha20_rfc8439_block():
    # RFC 8439, section 2.3.2.
    key = bytes(range(32))
    nonce = bytes.fromhex("000000090000004a00000000")
    expected = [0xe4e7f110, 0x15593bd1, 0x1fdd0f50, 0xc47120a3,
                0xc7f4d1c7, 0x0368c033, 0x9aaa2204, 0x4e6cd4c3,
                0x466482d2, 0x09aa9f07, 0x05d7c214, 0xa2028bd9,
                0xd19c12b5, 0xb94e16de, 0xe883d0cb, 0x4e3c50a2]
    assert chacha20_block(key, 1, nonce) == expected


def test_chacha20_stream_is_blocks_in_order():
    seed = int.from_bytes(bytes(range(32)), "little")
    values = chacha20(seed, 20)
    key = bytes(range(32))
    assert values == (chacha20_block(key, 0, bytes(12))
                      + chacha20_block(key, 1, bytes(12)))[:20]


def test_blum_blum_shub_by_hand():
    # p = 11, q = 23, M = 253, seed 3: x0 = 9, then 81, 81^2 = 6561 = 236 mod 253, ...
    p, q, seed = 11, 23, 3
    x, expected = seed * seed % (p * q), []
    for _ in range(50):
        x = x * x % (p * q)
        expected.append(x % 2)
    assert blum_blum_shub(seed, p, q, 50) == expected
    assert blum_blum_shub(seed, p, q, 2)[:1] == [81 % 2]


def test_hash_based_first_block():
    seed = 2026
    first = hash_based_generator(seed, 1, bits_per_value=256)[0]
    data = seed.to_bytes(8, "big") + (0).to_bytes(8, "big")
    assert first == int.from_bytes(hashlib.sha256(data).digest(), "big")
    small = hash_based_generator(seed, 8, bits_per_value=32)
    assert small == [(first >> (224 - 32 * i)) & 0xFFFFFFFF for i in range(8)]


def test_find_period_with_tail():
    assert find_period([5, 6, 1, 2, 3, 1, 2, 3, 1, 2, 3]) == (2, 3)
    assert find_period([1, 2, 3, 4]) is None
    assert find_period([7, 7]) == (0, 1)


def test_find_period_on_an_lcg():
    # Brandon's notebook example: a = 5, c = 3, m = 2^10 has full period 1024.
    values = linear_congruential_generator(
        seed=1,
        a=5,
        c=3,
        m=2**10,
        n=3000
    )
    assert find_period(values) == (0, 1024)
