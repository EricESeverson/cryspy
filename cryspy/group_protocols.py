"""Diffie-Hellman and ElGamal in any Group (see groups.py), written once.

Messages and ciphertexts here are group elements. ElGamalCipher in
ciphers.py wraps these for a CryptoStack: the message space is the group,
and the ciphertext space is pairs of group elements.
"""

from . import prng


def private_exponent(G) -> int:
    """A random secret 1 <= a < |G|.

    From cryspy's own ChaCha20 stream (prng.py), not Python's random:
    random (the Mersenne twister) is predictable from its past outputs, and a
    secret exponent must not be.
    """
    return prng.randbelow(G.order() - 1) + 1


def dh_public(G, g, a: int):
    """What you send in Diffie-Hellman: g^a."""
    return G.power(g, a)


def dh_shared(G, B, a: int):
    """The shared secret from the other side's g^b and your a: (g^b)^a = g^(ab)."""
    return G.power(B, a)


def elgamal_encrypt(G, g, A, m) -> tuple:
    """Encrypt the element m to the public key A = g^a: (g^k, m A^k), fresh k.

    A fresh k every time, so the same m encrypts differently each time.
    """
    k = private_exponent(G)
    return G.power(g, k), G.op(m, G.power(A, k))


def elgamal_decrypt(G, a: int, c: tuple):
    """Undo elgamal_encrypt with the secret a: c2 / c1^a.

    c1^a = g^(ka) = A^k, the mask that was multiplied onto m.
    """
    c1, c2 = c
    return G.op(c2, G.inv(G.power(c1, a)))
