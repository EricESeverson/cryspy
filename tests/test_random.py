"""Tests for cryspy's own random numbers (ChaCha20Random in prng.py),
which replace Python's secrets and random everywhere in cryspy."""

import pathlib
from collections import Counter

import pytest

import cryspy
from cryspy import prng
from cryspy.prng import ChaCha20Random, chacha20


def test_stream_is_the_chacha20_keystream():
    r = ChaCha20Random(seed=12345)
    assert [r.randbits(32) for _ in range(40)] == chacha20(12345, 40)


def test_same_seed_same_numbers():
    a, b = ChaCha20Random(7), ChaCha20Random(7)
    assert [a.randbelow(1000) for _ in range(50)] == \
           [b.randbelow(1000) for _ in range(50)]
    first = [a.randbits(64) for _ in range(5)]
    a.seed(7)
    a_again = [a.randbits(64) for _ in range(5)]
    b.seed(7)
    assert a_again == [b.randbits(64) for _ in range(5)]
    assert first != a_again  # first was drawn after 50 others


def test_no_seed_uses_the_os():
    assert ChaCha20Random().randbits(128) != ChaCha20Random().randbits(128)


def test_module_seed_repeats_a_run():
    prng.seed(99)
    run1 = [prng.randrange(10**6) for _ in range(10)]
    prng.seed(99)
    run2 = [prng.randrange(10**6) for _ in range(10)]
    prng.seed()
    assert run1 == run2


def test_randbits_sizes():
    r = ChaCha20Random(1)
    assert r.randbits(0) == 0
    for k in [1, 5, 31, 32, 33, 64, 100, 256, 2048]:
        draws = [r.randbits(k) for _ in range(40)]
        assert all(0 <= x < 2**k for x in draws)
        # the top bit gets used: about half the draws have all k bits
        assert any(x.bit_length() == k for x in draws)


def test_ranges_and_ends():
    r = ChaCha20Random(2)
    assert {r.randint(1, 6) for _ in range(300)} == {1, 2, 3, 4, 5, 6}
    assert {r.randrange(3, 7) for _ in range(300)} == {3, 4, 5, 6}
    assert {r.randbelow(2) for _ in range(100)} == {0, 1}
    assert r.randbelow(1) == 0
    for bad in [lambda: r.randbelow(0), lambda: r.randrange(5, 5),
                lambda: r.randbits(-1), lambda: ChaCha20Random(2**256)]:
        with pytest.raises(ValueError):
            bad()


def test_randbelow_is_even():
    # 6000 dice rolls: each face about 1000 times. Reducing 3 bits mod 6
    # instead would give 0 and 1 about 1500 each.
    r = ChaCha20Random(3)
    counts = Counter(r.randbelow(6) for _ in range(6000))
    assert all(850 < counts[face] < 1150 for face in range(6))


def test_cryspy_never_imports_secrets_or_random():
    # unit1_test keeps random.Random(seed): it rebuilds the Unit 1 test numbers
    folder = pathlib.Path(cryspy.__file__).parent
    for path in folder.rglob("*.py"):
        if "unit1_test" in path.parts:
            continue
        lines = path.read_text().splitlines()
        for line in lines:
            words = line.split()
            assert words[:2] not in (["import", "secrets"], ["import", "random"]), path
            assert words[:2] not in (["from", "secrets"], ["from", "random"]), path


def test_keys_and_padding_use_the_stream():
    # Same seed, same secret exponent and the same padded blocks.
    G = cryspy.ZpStar(1019)
    prng.seed(5)
    a1 = cryspy.group_protocols.private_exponent(G)
    blocks1 = cryspy.Blocker(16, random_bits=4).block_bits("1011")
    prng.seed(5)
    a2 = cryspy.group_protocols.private_exponent(G)
    blocks2 = cryspy.Blocker(16, random_bits=4).block_bits("1011")
    prng.seed()
    assert 1 <= a1 < G.order()
    assert (a1, blocks1) == (a2, blocks2)


def test_token_hex():
    prng.seed(8)
    t = prng.token_hex(16)
    prng.seed()
    assert len(t) == 32 and int(t, 16) < 2**128
    assert prng.token_hex(0) == ""
