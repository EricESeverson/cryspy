"""AES (the Advanced Encryption Standard, FIPS-197) as a cryspy Cipher.

AES works on a 16-byte block, written as a 4 x 4 grid of bytes called the
state. Every byte is an element of the finite field F_(2^8), built from the
irreducible polynomial x^8 + x^4 + x^3 + x + 1 over F_2: bit i of the byte is
the coefficient of x^i. Each round does four steps:

    sub_bytes       replace every byte by S(byte), a fixed table built from
                    the inverse in F_(2^8)
    shift_rows      slide row r of the grid left by r places
    mix_columns     multiply each column by a fixed 4 x 4 matrix over F_(2^8)
    add_round_key   XOR (add in F_(2^8)) a 16-byte round key

AES-128, AES-192 and AES-256 differ only in the key length (16, 24 or 32
bytes) and the number of rounds (10, 12 or 14).

The state grid is filled column by column: byte k of the block goes to row
k % 4, column k // 4. That is the order FIPS-197 uses.
"""

import hashlib

from .ciphers import Cipher
from .finite_field import FiniteField, Polynomial

# F_(2^8) from x^8 + x^4 + x^3 + x + 1 (coefficients of x^0, ..., x^8)
AES_POLYNOMIAL = Polynomial([1, 1, 0, 1, 1, 0, 0, 0, 1])
FIELD = FiniteField(2, AES_POLYNOMIAL)

ROUNDS = {128: 10, 192: 12, 256: 14}


def byte_to_poly(b: int) -> Polynomial:
    """The field element whose coefficient of x^i is bit i of b."""
    return Polynomial([(b >> i) & 1 for i in range(8)])


def poly_to_byte(poly: Polynomial) -> int:
    """Inverse of byte_to_poly."""
    return sum(c << i for i, c in enumerate(poly.coeffs))


def xtime(b: int) -> int:
    """Multiply the byte b by x in F_(2^8).

    Shift left (multiply by x). If that made an x^8 term, subtract (XOR) the
    polynomial x^8 + x^4 + x^3 + x + 1, which is 0x11b as bits.
    """
    b <<= 1
    if b & 0x100:
        b ^= 0x11B
    return b


def multiply(a: int, b: int) -> int:
    """Multiply two bytes in F_(2^8), the same answer as FIELD.multiply.

    Writes b = sum of bits b_i x^i, so a * b = sum of b_i (a x^i), and
    a x^i comes from applying xtime i times.
    """
    result = 0
    while b:
        if b & 1:
            result ^= a
        a = xtime(a)
        b >>= 1
    return result


def _make_sbox() -> list[int]:
    """The S-box: S(b) = affine(b^(-1)), with 0 sent to 0 before the affine map.

    The inverse comes from FiniteField.inverse. The affine map works on the
    bits of the inverse: new bit i = bit i + bit (i+4) + bit (i+5)
    + bit (i+6) + bit (i+7) + bit i of 0x63, indices mod 8, all mod 2.
    """
    sbox = []
    for b in range(256):
        inv = 0 if b == 0 else poly_to_byte(FIELD.inverse(byte_to_poly(b)))
        out = 0
        for i in range(8):
            bit = 0
            for shift in (0, 4, 5, 6, 7):
                bit ^= (inv >> ((i + shift) % 8)) & 1
            bit ^= (0x63 >> i) & 1
            out |= bit << i
        sbox.append(out)
    return sbox


SBOX = _make_sbox()
INV_SBOX = [0] * 256
for _b, _s in enumerate(SBOX):
    INV_SBOX[_s] = _b

# the matrix mix_columns multiplies by, and its inverse
MIX = [[2, 3, 1, 1],
       [1, 2, 3, 1],
       [1, 1, 2, 3],
       [3, 1, 1, 2]]
INV_MIX = [[14, 11, 13, 9],
           [9, 14, 11, 13],
           [13, 9, 14, 11],
           [11, 13, 9, 14]]


def bytes_to_state(block: bytes) -> list[list[int]]:
    """16 bytes to a 4 x 4 grid, filled column by column."""
    return [[block[r + 4 * c] for c in range(4)] for r in range(4)]


def state_to_bytes(state: list[list[int]]) -> bytes:
    """Inverse of bytes_to_state."""
    return bytes(state[r][c] for c in range(4) for r in range(4))


def sub_bytes(state):
    """Replace every byte b by SBOX[b]."""
    return [[SBOX[b] for b in row] for row in state]


def inv_sub_bytes(state):
    """Undo sub_bytes."""
    return [[INV_SBOX[b] for b in row] for row in state]


def shift_rows(state):
    """Slide row r left by r places (wrapping around)."""
    return [row[r:] + row[:r] for r, row in enumerate(state)]


def inv_shift_rows(state):
    """Undo shift_rows: slide row r right by r places."""
    return [row[-r:] + row[:-r] if r else row[:] for r, row in enumerate(state)]


def _mix(state, matrix):
    new = [[0] * 4 for _ in range(4)]
    for c in range(4):
        column = [state[r][c] for r in range(4)]
        for r in range(4):
            total = 0
            for k in range(4):
                total ^= multiply(matrix[r][k], column[k])
            new[r][c] = total
    return new


def mix_columns(state):
    """Multiply each column by MIX, with arithmetic in F_(2^8)."""
    return _mix(state, MIX)


def inv_mix_columns(state):
    """Undo mix_columns: multiply each column by INV_MIX."""
    return _mix(state, INV_MIX)


def add_round_key(state, round_key):
    """XOR every byte with the matching byte of the round key (also a grid)."""
    return [[state[r][c] ^ round_key[r][c] for c in range(4)] for r in range(4)]


def expand_key(key: bytes) -> list[list[list[int]]]:
    """The round keys: one 4 x 4 grid per round, plus one at the start.

    The key schedule makes 4-byte words w[0], w[1], ... The first Nk words
    are the key itself (Nk = 4, 6 or 8). After that,
    w[i] = w[i - Nk] XOR temp, where temp = w[i - 1], except:
      - when i is a multiple of Nk, temp is rotated one byte left, put
        through the S-box, and its first byte XORed with x^(i/Nk - 1);
      - for AES-256, when i % 8 == 4, temp is put through the S-box.
    Round key j is the words w[4j], ..., w[4j + 3] as the columns of a grid.
    """
    nk = len(key) // 4
    rounds = ROUNDS[8 * len(key)]
    words = [list(key[4 * i:4 * i + 4]) for i in range(nk)]
    rcon = 1
    for i in range(nk, 4 * (rounds + 1)):
        temp = words[i - 1][:]
        if i % nk == 0:
            temp = temp[1:] + temp[:1]
            temp = [SBOX[b] for b in temp]
            temp[0] ^= rcon
            rcon = xtime(rcon)
        elif nk == 8 and i % nk == 4:
            temp = [SBOX[b] for b in temp]
        words.append([a ^ b for a, b in zip(words[i - nk], temp)])
    return [[[words[4 * j + c][r] for c in range(4)] for r in range(4)]
            for j in range(rounds + 1)]


class AESCipher(Cipher):
    """AES encryption of one 16-byte block, as a number.

    Messages are 0, ..., 2^128 - 1: the 16 bytes of the block, read as one
    big-endian number. The key is bytes (or a string, encoded as UTF-8, or
    an int) of exactly key_bits / 8 bytes.

    In a CryptoStack, use block_size 128. The stack encrypts each block
    separately with the same key (the mode called ECB), so equal plaintext
    blocks give equal ciphertext blocks.

    Args:
        key_bits: 128, 192 or 256.
    """
    def __init__(self, key_bits: int = 128) -> None:
        if key_bits not in ROUNDS:
            raise ValueError("key_bits must be 128, 192 or 256")
        self.key_bits = key_bits
        self.rounds = ROUNDS[key_bits]
        self.block_size = 128
        self.mod = 2 ** 128
        self.messages = range(2 ** 128)
        self._round_keys = {}

    def key_bytes(self, key) -> bytes:
        """The key as bytes of the right length."""
        n = self.key_bits // 8
        if isinstance(key, str):
            key = key.encode("utf-8")
        elif isinstance(key, int):
            key = key.to_bytes(n, "big")
        key = bytes(key)
        if len(key) != n:
            raise ValueError(f"AES-{self.key_bits} needs a {n}-byte key, got {len(key)}")
        return key

    def round_keys(self, key):
        """expand_key(key), computed once per key and remembered."""
        key = self.key_bytes(key)
        if key not in self._round_keys:
            self._round_keys[key] = expand_key(key)
        return self._round_keys[key]

    def encrypt_block(self, block: bytes, key) -> bytes:
        """Encrypt 16 bytes."""
        return state_to_bytes(self.trace(block, key)[-1][2])

    def decrypt_block(self, block: bytes, key) -> bytes:
        """Decrypt 16 bytes. Inverse of encrypt_block."""
        keys = self.round_keys(key)
        state = add_round_key(bytes_to_state(block), keys[self.rounds])
        for rnd in range(self.rounds - 1, -1, -1):
            state = inv_shift_rows(state)
            state = inv_sub_bytes(state)
            state = add_round_key(state, keys[rnd])
            if rnd > 0:
                state = inv_mix_columns(state)
        return state_to_bytes(state)

    def encrypt(self, num: int, key) -> int:
        """Encrypt the block whose bytes are num, read big-endian."""
        block = num.to_bytes(16, "big")
        return int.from_bytes(self.encrypt_block(block, key), "big")

    def decrypt(self, num: int, key) -> int:
        """Decrypt the block whose bytes are num. Inverse of encrypt."""
        block = num.to_bytes(16, "big")
        return int.from_bytes(self.decrypt_block(block, key), "big")

    def trace(self, block, key) -> list[tuple[int, str, list[list[int]]]]:
        """Every step of encrypting one block, as (round, step name, state).

        block is 16 bytes (or a 16-character string). The first entry is
        (0, "input", ...) and the last is the ciphertext. Round 0 is only
        add_round_key; the last round has no mix_columns.
        """
        if isinstance(block, str):
            block = block.encode("utf-8")
        if len(block) != 16:
            raise ValueError("a block is 16 bytes")
        keys = self.round_keys(key)
        state = bytes_to_state(block)
        steps = [(0, "input", state)]
        state = add_round_key(state, keys[0])
        steps.append((0, "add_round_key", state))
        for rnd in range(1, self.rounds + 1):
            state = sub_bytes(state)
            steps.append((rnd, "sub_bytes", state))
            state = shift_rows(state)
            steps.append((rnd, "shift_rows", state))
            if rnd < self.rounds:
                state = mix_columns(state)
                steps.append((rnd, "mix_columns", state))
            state = add_round_key(state, keys[rnd])
            steps.append((rnd, "add_round_key", state))
        return steps


def show_state(state) -> str:
    """The grid as four lines of hex, for printing."""
    return "\n".join(" ".join(f"{b:02x}" for b in row) for row in state)


KEY_BITS = (16, 128, 192, 256)


def derive_key(shared_secret, key_bits: int = 128, G=None) -> bytes:
    """Turn a Diffie-Hellman shared secret into an AES key, by SHA-256.

    Returns key_bits / 8 bytes, ready to pass as the key to AESCipher(key_bits)
    (128, 192 or 256) or to SimplifiedAESCipher (16). Both people compute
    the same shared secret, so both get the same key.

    Why hash: g^ab is not a valid AES key as it is. It may have more or fewer
    bits than the key, and its bits are not uniformly random (g^ab mod p is
    below p). SHA-256 reads every bit of the secret and gives 256 bits that
    look random; the key is the first key_bits of them. (Riley's review of
    v0.8.0: this step is AES-specific, so it lives here and not in
    group_protocols. Real protocols use HKDF, which wraps SHA-256 in more
    steps; plain SHA-256 is the idea.)

    Args:
        shared_secret: g^ab, an int (mod p), or an element of the group G.
        key_bits: 16, 128, 192 or 256.
        G: the group the secret lives in, if it is not an int (for example
            FieldStar(F) or an elliptic curve); G.to_bytes writes it as bytes.
    """
    if key_bits not in KEY_BITS:
        raise ValueError(f"key_bits must be one of {KEY_BITS}")
    if G is not None:
        data = G.to_bytes(getattr(shared_secret, "value", shared_secret))
    elif isinstance(shared_secret, int) and shared_secret >= 0:
        data = shared_secret.to_bytes(max(1, (shared_secret.bit_length() + 7) // 8), "big")
    else:
        raise ValueError("shared_secret must be a nonnegative int, or pass its group G")
    return hashlib.sha256(data).digest()[:key_bits // 8]


# ---------------------------------------------------------------------------
# Simplified AES (Musa, Schaefer and Wedig, Cryptologia 2003): a toy with the
# same shape, small enough to do by hand. The block is 16 bits, a 2 x 2 grid
# of nibbles (4 bits each), and each nibble is an element of F_16, built from
# x^4 + x + 1 over F_2. Two rounds; the key is 16 bits.

SAES_POLYNOMIAL = Polynomial([1, 1, 0, 0, 1])
FIELD16 = FiniteField(2, SAES_POLYNOMIAL)


def _make_saes_sbox() -> list[int]:
    """S(n) = affine(n^(-1)) in F_16, with 0 sent to 0 before the affine map.

    Write the inverse's bits as (b3, b2, b1, b0), highest first. The affine
    map multiplies that column by the matrix below and adds 1001, mod 2.
    """
    matrix = [[1, 0, 1, 1], [1, 1, 0, 1], [1, 1, 1, 0], [0, 1, 1, 1]]
    constant = [1, 0, 0, 1]
    sbox = []
    for n in range(16):
        inv = 0 if n == 0 else poly_to_byte(FIELD16.inverse(byte_to_poly(n)))
        bits = [(inv >> (3 - i)) & 1 for i in range(4)]
        out = [(sum(m * b for m, b in zip(row, bits)) + c) % 2
               for row, c in zip(matrix, constant)]
        sbox.append(sum(b << (3 - i) for i, b in enumerate(out)))
    return sbox


SAES_SBOX = _make_saes_sbox()
SAES_INV_SBOX = [SAES_SBOX.index(n) for n in range(16)]


def multiply16(a: int, b: int) -> int:
    """Multiply two nibbles in F_16 (x^4 + x + 1 is 0x13 as bits)."""
    result = 0
    while b:
        if b & 1:
            result ^= a
        a <<= 1
        if a & 0x10:
            a ^= 0x13
        b >>= 1
    return result


class SimplifiedAESCipher(Cipher):
    """Simplified AES: a 16-bit block as a 2 x 2 grid of nibbles, two rounds.

    Messages are 0, ..., 2^16 - 1. The key is a 16-bit int (or 2 bytes, or
    a 2-character string). Nibbles fill the grid column by column:
    the block n0 n1 n2 n3 is the grid [[n0, n2], [n1, n3]].
    Round 1: sub, shift, mix, add key. Round 2: sub, shift, add key.
    shift swaps the two nibbles of the bottom row; mix multiplies each
    column by [[1, 4], [4, 1]] over F_16.
    """
    def __init__(self) -> None:
        self.block_size = 16
        self.mod = 2 ** 16
        self.messages = range(2 ** 16)

    @staticmethod
    def _key_int(key) -> int:
        if isinstance(key, str):
            key = key.encode("utf-8")
        if isinstance(key, (bytes, bytearray)):
            if len(key) != 2:
                raise ValueError("Simplified AES needs a 2-byte key")
            key = int.from_bytes(key, "big")
        if not 0 <= key < 2 ** 16:
            raise ValueError("Simplified AES needs a 16-bit key")
        return key

    @staticmethod
    def _grid(x: int):
        n = [(x >> 12) & 15, (x >> 8) & 15, (x >> 4) & 15, x & 15]
        return [[n[0], n[2]], [n[1], n[3]]]

    @staticmethod
    def _ungrid(g) -> int:
        return (g[0][0] << 12) | (g[1][0] << 8) | (g[0][1] << 4) | g[1][1]

    def round_keys(self, key) -> list[int]:
        """K0, K1, K2 as 16-bit numbers."""
        k = self._key_int(key)
        sub = lambda w: (SAES_SBOX[w >> 4] << 4) | SAES_SBOX[w & 15]
        rot = lambda w: ((w & 15) << 4) | (w >> 4)
        w0, w1 = k >> 8, k & 255
        w2 = w0 ^ 0x80 ^ sub(rot(w1))
        w3 = w2 ^ w1
        w4 = w2 ^ 0x30 ^ sub(rot(w3))
        w5 = w4 ^ w3
        return [(w0 << 8) | w1, (w2 << 8) | w3, (w4 << 8) | w5]

    def _mix(self, g, m):
        return [[multiply16(m[r][0], g[0][c]) ^ multiply16(m[r][1], g[1][c])
                 for c in range(2)] for r in range(2)]

    def encrypt(self, num: int, key) -> int:
        k0, k1, k2 = self.round_keys(key)
        g = self._grid(num ^ k0)
        for rnd, k in ((1, k1), (2, k2)):
            g = [[SAES_SBOX[n] for n in row] for row in g]
            g = [g[0], [g[1][1], g[1][0]]]
            if rnd == 1:
                g = self._mix(g, [[1, 4], [4, 1]])
            g = self._grid(self._ungrid(g) ^ k)
        return self._ungrid(g)

    def decrypt(self, num: int, key) -> int:
        k0, k1, k2 = self.round_keys(key)
        g = self._grid(num ^ k2)
        for rnd, k in ((1, k1), (0, k0)):
            g = [g[0], [g[1][1], g[1][0]]]
            g = [[SAES_INV_SBOX[n] for n in row] for row in g]
            g = self._grid(self._ungrid(g) ^ k)
            if rnd == 1:
                g = self._mix(g, [[9, 2], [2, 9]])
        return self._ungrid(g)
