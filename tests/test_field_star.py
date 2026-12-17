"""FieldStar: a finite field's nonzero elements as a Group, so the group code runs on it."""

import random

import pytest

from cryspy import (CryptoStack, ElGamalCipher, TextEncoder, ZpStar, dlog,
                    group_dlog, group_protocols)
from cryspy.finite_field import FieldStar, FiniteField, Polynomial as P

AES = FiniteField(2, P([1, 1, 0, 1, 1, 0, 0, 0, 1]))     # x^8 + x^4 + x^3 + x + 1
F9 = FiniteField(3, P([1, 0, 1]))                        # x^2 + 1 over F_3
G = FieldStar(AES)
GEN = AES.element([1, 1])                                # x + 1 generates F_256^*


def test_group_basics_in_F9():
    H = FieldStar(F9)
    elements = list(H)
    assert H.order() == len(elements) == 8
    assert len(set(elements)) == 8                       # Polynomial is hashable now
    assert all(a in H for a in elements) and P([]) not in H
    for a in elements:
        assert H.op(a, H.inv(a)) == H.identity
        assert H.power(a, 8) == H.identity
    a, b = F9.element([1, 2]), F9.element([2, 1])
    assert H.op(a, b) == F9.multiply(a, b)


def test_element_syntax():
    g, h = G(GEN), G(AES.element([0, 1]))
    assert (g ** 3 * h).value == G.op(G.power(GEN, 3), AES.element([0, 1]))
    assert g ** 255 == G(G.identity)


def test_generic_dlogs_on_the_AES_field():
    random.seed(4)
    for _ in range(20):
        x = random.randrange(255)
        h = G.power(GEN, x)
        assert dlog(GEN, h, G) == x                       # cryspy.dlog picks the group methods
        assert group_dlog.dlog_bsgs(G, GEN, h) == x
        assert group_dlog.dlog_pohlig_hellman(G, GEN, h, solve=group_dlog.dlog_rho) == x


def test_degree_one_field_is_ZpStar():
    p = 1019
    H, Z = FieldStar(FiniteField(p, P([0, 1]))), ZpStar(p)
    assert H.order() == Z.order()
    for g, h in [(2, 500), (3, 77), (7, 1018)]:
        assert dlog(P([g]), P([h]), H) == dlog(g, h, Z)


def test_diffie_hellman_in_F256():
    a, b = group_protocols.private_exponent(G), group_protocols.private_exponent(G)
    A, B = group_protocols.dh_public(G, GEN, a), group_protocols.dh_public(G, GEN, b)
    assert group_protocols.dh_shared(G, B, a) == group_protocols.dh_shared(G, A, b)


def test_elgamal_stack_over_a_bigger_binary_field():
    F = FiniteField(2, P([1, 0, 0, 1] + [0] * 16 + [1]))  # x^20 + x^3 + 1
    H = FieldStar(F)
    g = F.element([0, 1])
    a = 12345
    cipher = ElGamalCipher(H, g)
    stack = CryptoStack(TextEncoder(), cipher.block_size, cipher)
    text = stack.send("Attack at dawn", H.power(g, a))
    assert stack.receive(text, a) == "Attack at dawn"


def test_embed_and_bytes_round_trip():
    for n in [0, 1, 2 ** G.bits - 1]:
        a = G.embed(n)
        assert a in G and G.unembed(a) == n
        assert G.from_bytes(G.to_bytes(a)) == a
    with pytest.raises(ValueError):
        G(P([1, 1, 1, 1, 1, 1, 1, 1, 1]))                 # degree 8: not reduced
