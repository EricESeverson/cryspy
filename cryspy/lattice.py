"""Lattices and the GGH cipher (HPS Chapter 7).

A lattice is every integer combination of some basis vectors. Here a basis
is a square matrix whose COLUMNS are the basis vectors, so B @ v is the
lattice point with coordinates v. The same lattice has many bases:
B @ U is another basis of it whenever U is an integer matrix with
det U = +1 or -1.

A good basis has short, nearly perpendicular vectors; a bad one has long,
nearly parallel vectors. hadamard_ratio scores this: 1 for perpendicular
vectors, near 0 for a bad basis.

GGH:

    private key    a good basis V
    public key     W = V @ U, the same lattice, scrambled by column operations
    encrypt        c = W @ m + r, with m the message and r a small random error
    decrypt        round c to the nearest lattice point in the good basis:
                   a = round(V^-1 c), so V @ a = W @ m, and m = U^-1 @ a

Rounding with the bad basis W instead usually lands on the wrong lattice
point, which is why the public key does not decrypt.

Everything is exact: matrices hold Python ints (numpy dtype=object), and
babai_round solves with fractions, so nothing breaks when the entries of W
get large.
"""
import secrets
from fractions import Fraction

import numpy as np

from .ciphers import Cipher
from .spaces import IntVectors


def _int_matrix(B) -> np.ndarray:
    """B as a square numpy array of Python ints."""
    B = np.array(B, dtype=object)
    if B.ndim != 2 or B.shape[0] != B.shape[1]:
        raise ValueError("a basis is a square matrix")
    return np.vectorize(int, otypes=[object])(B)


def hadamard_ratio(B) -> float:
    """The Hadamard ratio of the basis whose columns are B (HPS 7.4).

    (|det B| / (|b1| |b2| ... |bn|)) ** (1/n): 1 when the columns are
    perpendicular, close to 0 when they are long and nearly parallel.

    Args:
        B: a square matrix; its columns are the basis vectors.

    Returns:
        A number between 0 and 1.
    """
    B = np.array(B, dtype=float)
    n = B.shape[1]
    sign, log_det = np.linalg.slogdet(B)
    if sign == 0:
        raise ValueError("the columns are not a basis: det = 0")
    log_lengths = np.log(np.linalg.norm(B, axis=0)).sum()
    return float(np.exp((log_det - log_lengths) / n))


def _solve(B, c) -> list:
    """The exact solution x of B @ x = c, as Fractions (Gaussian elimination)."""
    n = len(c)
    rows = [[Fraction(B[i][j]) for j in range(n)] + [Fraction(c[i])] for i in range(n)]
    for col in range(n):
        pivot = next((r for r in range(col, n) if rows[r][col] != 0), None)
        if pivot is None:
            raise ValueError("the columns are not a basis: det = 0")
        rows[col], rows[pivot] = rows[pivot], rows[col]
        for r in range(n):
            if r != col and rows[r][col] != 0:
                f = rows[r][col] / rows[col][col]
                rows[r] = [a - f * b for a, b in zip(rows[r], rows[col])]
    return [rows[i][n] / rows[i][i] for i in range(n)]


def babai_round(B, c) -> tuple:
    """Babai's rounding: the coordinates, in the basis B, of a lattice
    point near c.

    Write c in the basis B (solve B @ x = c) and round every coordinate.
    With a good basis and c close to the lattice, B @ result is the closest
    lattice point; with a bad basis it often is not.

    Args:
        B: a square matrix; its columns are the basis vectors.
        c: a vector (ints, or anything Fraction accepts, such as 42.2).

    Returns:
        The rounded coordinates, a tuple of ints.
    """
    return tuple(round(x) for x in _solve(_int_matrix(B), c))


class GGHCipher(Cipher):
    """The GGH cipher: c = W @ m + r, decrypted by rounding in a good basis.

    Messages are vectors of dim entries, each 0 <= entry < 2**message_bits
    (IntVectors(dim, 0, 2**message_bits)). Ciphertexts are vectors of dim
    integers of either sign that fit in entry_bytes bytes each.

    The key to encrypt is the public basis W; the key to decrypt is the
    pair (V, U_inv): the good basis and the inverse of the scrambling
    matrix. make_keys makes both.

    Key generation:
        good basis   10 * dim * (identity) plus random entries in -2..2
        public basis the good basis scrambled by 10 * dim random column
                     operations, column i += k * column j with k in
                     {-2, -1, 1, 2}. An operation that would let a
                     ciphertext outgrow entry_bytes is skipped.

    Decryption always works when error_bound < 4 * dim. The good basis is
    10 * dim * (I + F), where every row of F adds up to at most 1/5 in
    absolute value, so V^-1 shrinks the error by a factor of at least
    8 * dim, and every coordinate of V^-1 r is below 1/2.

    Args:
        dim: the dimension of the lattice.
        message_bits: bits in each message entry.
        error_bound: each entry of the error r is between -error_bound and
            error_bound.
        entry_bytes: bytes per ciphertext entry when sent.
    """

    def __init__(self, dim: int, message_bits: int = 4, error_bound: int = 2,
                 entry_bytes: int = 8) -> None:
        if not 0 <= error_bound < 4 * dim:
            raise ValueError(f"need 0 <= error_bound < 4 * dim = {4 * dim}, "
                             "or decryption can fail")
        self.dim = dim
        self.message_bits = message_bits
        self.error_bound = error_bound
        self.entry_bytes = entry_bytes
        self.message_space = IntVectors(dim, 0, 2 ** message_bits)
        half = 2 ** (8 * entry_bytes - 1)
        self.ciphertext_space = IntVectors(dim, -half, half)
        self.block_size = self.message_space.bits
        # every ciphertext entry is at most (row sum of |W|) * (largest
        # message entry) + error_bound, so this caps the row sums of |W|
        self.max_row_sum = (half - 1 - error_bound) // (2 ** message_bits - 1)

    # ---- keys ----

    def make_good_basis(self) -> np.ndarray:
        """10 * dim * (identity), plus random entries in -2..2."""
        d = self.dim
        V = np.array([[secrets.randbelow(5) - 2 for _ in range(d)] for _ in range(d)],
                     dtype=object)
        for i in range(d):
            V[i, i] += 10 * d
        return V

    def scramble(self, V) -> tuple:
        """The public basis W = V @ U and U^-1, from 10 * dim random column
        operations on V.

        Each operation is column i += k * column j. It does the same to U
        (which starts as the identity), and the opposite to U^-1 (row
        j -= k * row i), so U @ U^-1 stays the identity.
        """
        d = self.dim
        W = _int_matrix(V)
        U_inv = np.identity(d, dtype=object)
        for _ in range(10 * d):
            i, j = secrets.SystemRandom().sample(range(d), 2)
            k = secrets.choice([-2, -1, 1, 2])
            new_col = W[:, i] + k * W[:, j]
            new_W = W.copy()
            new_W[:, i] = new_col
            if max(sum(abs(x) for x in row) for row in new_W) > self.max_row_sum:
                continue
            W = new_W
            U_inv[j, :] = U_inv[j, :] - k * U_inv[i, :]
        return W, U_inv

    def make_keys(self) -> tuple:
        """A new key pair.

        Returns:
            (W, (V, U_inv)): the public key, then the private key.
        """
        V = self.make_good_basis()
        W, U_inv = self.scramble(V)
        return W, (V, U_inv)

    @staticmethod
    def keys_from_bases(V, W) -> tuple:
        """The key pair for a good basis V and a public basis W of your own
        choosing, such as an example worked by hand. W must be a basis of
        the same lattice: U = V^-1 W must be an integer matrix with
        det U = +1 or -1.

        Returns:
            (W, (V, U_inv)), as from make_keys.
        """
        V, W = _int_matrix(V), _int_matrix(W)
        d = V.shape[0]
        # U^-1 = W^-1 V, one column at a time
        cols = [_solve(W, V[:, j]) for j in range(d)]
        if any(x.denominator != 1 for col in cols for x in col):
            raise ValueError("W is not a basis of the same lattice as V")
        U_inv = np.array([[int(cols[j][i]) for j in range(d)] for i in range(d)],
                         dtype=object)
        return W, (V, U_inv)

    # ---- encrypting and decrypting ----

    def make_error(self) -> tuple:
        """A random error vector, each entry between -error_bound and error_bound."""
        b = self.error_bound
        return tuple(secrets.randbelow(2 * b + 1) - b for _ in range(self.dim))

    def encrypt(self, num, key) -> tuple:
        """Returns W @ num + r for a fresh random error r; the key is W."""
        m = np.array([int(x) for x in num], dtype=object)
        c = _int_matrix(key) @ m + np.array(self.make_error(), dtype=object)
        return tuple(int(x) for x in c)

    def decrypt(self, num, key) -> tuple:
        """Returns U_inv @ babai_round(V, num); the key is (V, U_inv)."""
        V, U_inv = key
        a = np.array(babai_round(V, num), dtype=object)
        return tuple(int(x) for x in _int_matrix(U_inv) @ a)
