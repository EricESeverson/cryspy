"""EllipticCurve: a curve's points as a Group, so the v0.8.0 group code runs on Jayden's EllipticPoint."""

import random

import pytest

from cryspy import (CryptoStack, ElGamalCipher, EllipticCurve, EllipticPoint, TextEncoder,
                    ZpStar, dlog, group_dlog, group_protocols, lift_x)

A, B, P = 2, 3, 97                     # Y^2 = X^3 + 2X + 3 mod 97, 100 points
E = EllipticCurve(A, B, P)

# secp256k1 (Bitcoin's curve): Y^2 = X^3 + 7 over a 256-bit prime, with a prime number of points
SECP_P = 2**256 - 2**32 - 977
SECP_N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
SECP = EllipticCurve(0, 7, SECP_P, order=SECP_N)
SECP_G = SECP.point(0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
                    0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)


def order_of(Q):
    return next(k for k in range(1, E.order() + 1) if (k * Q).is_infinity())


def test_group_basics():
    points = list(E)
    assert E.order() == len(points) == len(set(points)) == 100
    assert points[0] == E.identity and E.identity.is_infinity()
    assert all(Q in E for Q in points)
    assert EllipticPoint.infinity(2, 4, 97) not in E            # O of another curve
    for Q in points:
        assert E.op(Q, E.inv(Q)) == E.identity
        assert E.power(Q, 100) == E.identity
        assert E.power(Q, 7) == 7 * Q and E.power(Q, -3) == -(3 * Q)


def test_order_counts_points():
    for a, b, p in [(2, 3, 97), (0, 7, 101), (1, 1, 103), (5, 0, 89)]:
        brute = 1 + sum((y * y - x**3 - a * x - b) % p == 0 for x in range(p) for y in range(p))
        assert EllipticCurve(a, b, p).order() == brute


def test_element_syntax():
    Q, R = E(lift_x(0, A, B, P)), E(lift_x(4, A, B, P))
    assert (3 * Q + R).value == 3 * lift_x(0, A, B, P) + lift_x(4, A, B, P)
    assert 50 * Q == E(E.identity)
    with pytest.raises(ValueError):
        E((0, 10))                                   # a tuple is not an EllipticPoint


def test_every_dlog_on_the_small_curve():
    points = list(E)
    for g in points[1::9]:
        for x in range(order_of(g)):
            h = x * g
            assert dlog(g, h, E) == x                # cryspy.dlog picks the group methods
            assert group_dlog.dlog_bsgs(E, g, h) == x


def test_dlog_when_g_is_not_a_generator():
    # (3, 6) has order 5 in a group of 100 points: Pohlig-Hellman must not look for 25
    g = lift_x(3, A, B, P)
    assert order_of(g) == 5
    assert dlog(g, 13 * g, E) == 3
    assert dlog(g, lift_x(0, A, B, P), E) is None     # not a multiple of g


def test_rho_on_a_bigger_curve():
    # about 10^6 points, so Pohlig-Hellman runs rho on each prime of the order
    a, b, p = 1, 1, 1000003
    H = EllipticCurve(a, b, p)
    g = H.embed(5)
    x = 123456
    y = dlog(g, x * g, H)
    assert y * g == x * g


def test_diffie_hellman_on_secp256k1():
    a, b = group_protocols.private_exponent(SECP), group_protocols.private_exponent(SECP)
    A_pub = group_protocols.dh_public(SECP, SECP_G, a)
    B_pub = group_protocols.dh_public(SECP, SECP_G, b)
    assert A_pub in SECP
    assert group_protocols.dh_shared(SECP, B_pub, a) == group_protocols.dh_shared(SECP, A_pub, b)


def test_elgamal_stack_on_secp256k1():
    a = random.Random(7).randrange(1, SECP_N)
    cipher = ElGamalCipher(SECP, SECP_G)
    stack = CryptoStack(TextEncoder(), cipher.block_size, cipher)
    text = stack.send("Attack at dawn, on a curve", a * SECP_G)
    assert stack.receive(text, a) == "Attack at dawn, on a curve"


def test_elgamal_on_the_small_curve():
    g = lift_x(0, A, B, P)
    cipher = ElGamalCipher(E, g)
    m = lift_x(4, A, B, P)
    assert cipher.decrypt(cipher.encrypt(m, 17 * g), 17) == m


def test_embed_and_bytes_round_trip():
    for G in (E, SECP):
        for n in [0, 1, 2, 2 ** G.bits - 1]:
            Q = G.embed(n)
            assert Q in G and G.unembed(Q) == n
            assert G.from_bytes(G.to_bytes(Q)) == Q
            assert len(G.to_bytes(Q)) == G.nbytes
        assert G.from_bytes(G.to_bytes(G.identity)) == G.identity


def test_equality_and_repr():
    assert EllipticCurve(2, 3, 97) == EllipticCurve(2 + 97, 3, 97)
    assert EllipticCurve(2, 3, 97) != EllipticCurve(2, 4, 97)
    assert EllipticCurve(2, 3, 97) != ZpStar(97)
    assert repr(E) == "EllipticCurve(a=2, b=3, p=97)"
