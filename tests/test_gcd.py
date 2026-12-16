import random

from cryspy import gcd, gcd_recursive, mult_inverse, vgcd, vgcd_recursive


def test_loop_and_recursive_versions_agree():
    rng = random.Random(0)
    for _ in range(500):
        a, b = rng.randrange(10**30), rng.randrange(10**30)
        assert gcd(a, b) == gcd_recursive(a, b)
        assert vgcd((0, a), (1, b)) == vgcd_recursive((0, a), (1, b))


def test_small_cases():
    assert gcd(12, 18) == 6
    assert gcd(7, 0) == 7
    assert gcd() == 0
    assert gcd_recursive(12, 18) == 6


def test_2048_bit_inputs():
    rng = random.Random(1)
    n = rng.getrandbits(2048) | 1 | (1 << 2047)
    a = rng.getrandbits(2047) | 1
    while gcd(a, n) != 1:
        a += 2
    assert a * mult_inverse(a, n) % n == 1
    p = rng.getrandbits(1024) | 1
    assert gcd(p * n, p * a) == p
