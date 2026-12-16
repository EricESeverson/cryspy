"""Tests for cryspy.lattice: the GGH cipher, Babai rounding, the Hadamard
ratio, and the IntVectors space."""
import numpy as np
import pytest

import cryspy as cp
from cryspy.lattice import GGHCipher, babai_round, hadamard_ratio
from cryspy.spaces import IntVectors

# The 2D example worked by hand: good basis 2I, public basis with columns
# (2, 2) and (20, 22), which is 2I times [[1, 10], [1, 11]] (det 1).
V_HAND = [[2, 0], [0, 2]]
W_HAND = [[2, 20], [2, 22]]


def test_hand_example():
    W, (V, U_inv) = GGHCipher.keys_from_bases(V_HAND, W_HAND)
    c = (42.2, 45.7)                       # W @ (1, 2) + (0.2, -0.3)
    a = babai_round(V, c)
    assert a == (21, 23)                   # 2I @ (21, 23) = (42, 46) = W @ (1, 2)
    assert tuple(U_inv @ np.array(a, dtype=object)) == (1, 2)


def test_hand_example_bad_basis_fails():
    # rounding in the public basis lands on the wrong lattice point
    assert babai_round(W_HAND, (42.2, 45.7)) != (1, 2)


def test_keys_from_bases_rejects_another_lattice():
    with pytest.raises(ValueError):
        GGHCipher.keys_from_bases(V_HAND, [[3, 0], [0, 2]])


@pytest.mark.parametrize("dim", [2, 3, 5, 8, 12, 20])
def test_roundtrip(dim):
    cipher = GGHCipher(dim)
    W, private = cipher.make_keys()
    for _ in range(30):
        m = cipher.message_space.embed(np.random.randint(2 ** 30) % 2 ** cipher.message_space.bits)
        c = cipher.encrypt(m, W)
        assert c in cipher.ciphertext_space
        assert cipher.decrypt(c, private) == m


def test_largest_error_still_decrypts():
    cipher = GGHCipher(4, error_bound=15)  # 4 * dim - 1
    W, private = cipher.make_keys()
    for n in range(0, 2 ** 16, 97):
        m = cipher.message_space.embed(n)
        assert cipher.decrypt(cipher.encrypt(m, W), private) == m


def test_error_bound_checked():
    with pytest.raises(ValueError):
        GGHCipher(4, error_bound=16)


def test_scramble_keeps_the_lattice():
    cipher = GGHCipher(6)
    V = cipher.make_good_basis()
    W, U_inv = cipher.scramble(V)
    # W = V @ U, so W @ U^-1 = V
    assert (W @ U_inv == V).all()
    assert abs(round(np.linalg.det(np.array(U_inv, dtype=float)))) == 1


def test_public_basis_is_worse():
    cipher = GGHCipher(5)
    W, (V, _) = cipher.make_keys()
    assert hadamard_ratio(V) > 0.9
    assert hadamard_ratio(W) < hadamard_ratio(V)


def test_hadamard_ratio_values():
    assert hadamard_ratio([[3, 0], [0, 5]]) == pytest.approx(1)
    # det 4, column lengths sqrt(8) and sqrt(884)
    assert hadamard_ratio(W_HAND) == pytest.approx((4 / (8 ** 0.5 * 884 ** 0.5)) ** 0.5)


def test_stack():
    cipher = GGHCipher(8)
    W, private = cipher.make_keys()
    for fmt in ["hex", "base64"]:
        stack = cp.CryptoStack(cp.TextEncoder(), None, cipher, fmt)
        assert stack.receive(stack.send("Meet at noon.", W), private) == "Meet at noon."


def test_ciphertexts_fit_when_sent():
    # a small entry_bytes caps the public basis, and every ciphertext still fits
    cipher = GGHCipher(6, entry_bytes=3)
    W, private = cipher.make_keys()
    stack = cp.CryptoStack(cp.TextEncoder(), cipher)
    assert stack.receive(stack.send("lattices " * 5, W), private) == "lattices " * 5


def test_intvectors():
    S = IntVectors(3, 0, 16)
    assert S.bits == 12 and S.nbytes == 3
    assert S.embed(0x1A7) == (1, 10, 7)
    assert S.unembed((1, 10, 7)) == 0x1A7
    T = IntVectors(2, -2 ** 15, 2 ** 15)
    assert T.nbytes == 4
    assert T.from_bytes(T.to_bytes((-5, 300))) == (-5, 300)
    assert (-5, 300) in T and (5,) not in T and (2 ** 15, 0) not in T
    assert np.array([1, 2, 3]) in S
