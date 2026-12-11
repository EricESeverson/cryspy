"""Pseudorandom number generators: the rest of Brandon's shortlist.

Each generator has the same shape as Brandon's
``linear_congruential_generator(seed, a, c, m, n)``: a seed, the generator's
own parameters, and ``n``, the number of outputs. Each returns a list of
``n`` nonnegative integers.

Generators whose natural output is one bit at a time (the LFSR and Blum Blum
Shub) take ``bits_per_value``: that many output bits are packed into each
returned integer, most significant bit first. With the default
``bits_per_value=1`` they return a list of 0s and 1s.

This file is standalone: it does not import cryspy, and only uses the
standard library (``hashlib`` for the hash-based generator).
"""

import hashlib

MASK32 = 0xFFFFFFFF


def _pack_bits(bits, bits_per_value):
    """Group a list of bits into integers of ``bits_per_value`` bits each."""
    values = []
    for i in range(0, len(bits), bits_per_value):
        value = 0
        for bit in bits[i:i + bits_per_value]:
            value = 2 * value + bit
        values.append(value)
    return values





# ------------------------------------------------------------
# Linear congruential generator
# ------------------------------------------------------------

def linear_congruential_generator(
    seed: int,
    a: int,
    c: int,
    m: int,
    n: int
) -> list[int]:
    """Generate n pseudorandom integers using an LCG.

    Args:
        seed: Initial state, satisfying 0 <= seed < m.
        a: Multiplier.
        c: Increment.
        m: Positive modulus.
        n: Number of outputs to generate.

    Returns:
        List of n generated integers, each in range(m).
    """
    if m <= 0:
        raise ValueError("m must be positive")
    if not 0 <= seed < m:
        raise ValueError("seed must satisfy 0 <= seed < m")
    if n < 0:
        raise ValueError("n must be nonnegative")

    values = []
    x = seed

    for _ in range(n):
        x = (a * x + c) % m
        values.append(x)

    return values



# ------------------------------------------------------------
# Linear feedback shift register
# ------------------------------------------------------------

def linear_feedback_shift_register(
    seed: int,
    taps: list[int],
    width: int,
    n: int,
    bits_per_value: int = 1,
) -> list[int]:
    """Generate n pseudorandom values using a Fibonacci LFSR.

    The register holds ``width`` bits. Each step outputs the lowest bit,
    computes the XOR of the tapped bits, shifts the register right by one,
    and puts the new bit in at the top.

    Taps are numbered 1 to ``width`` in the usual polynomial convention: taps
    ``[16, 14, 13, 11]`` mean the feedback polynomial
    x^16 + x^14 + x^13 + x^11 + 1, which gives the maximal period
    2^16 - 1 = 65535 for any nonzero seed. Tap ``t`` reads register bit
    ``width - t`` (so tap ``width`` is always the output bit).

    Args:
        seed: Initial register contents, satisfying 0 < seed < 2**width.
        taps: Tap positions, each in range 1 to width; must include width.
        width: Number of bits in the register.
        n: Number of outputs to generate.
        bits_per_value: Output bits packed into each returned integer.

    Returns:
        List of n integers, each in range(2**bits_per_value).
    """
    if width <= 0:
        raise ValueError("width must be positive")
    if not 0 < seed < 2**width:
        raise ValueError("seed must satisfy 0 < seed < 2**width")
    if width not in taps or any(not 1 <= t <= width for t in taps):
        raise ValueError("taps must lie in 1..width and include width")
    if n < 0:
        raise ValueError("n must be nonnegative")

    state = seed
    bits = []
    for _ in range(n * bits_per_value):
        bits.append(state & 1)
        feedback = 0
        for t in taps:
            feedback ^= (state >> (width - t)) & 1
        state = (state >> 1) | (feedback << (width - 1))

    return _pack_bits(bits, bits_per_value)


# ------------------------------------------------------------
# Mersenne twister (MT19937)
# ------------------------------------------------------------

def mersenne_twister(seed: int, n: int) -> list[int]:
    """Generate n pseudorandom 32-bit integers using MT19937.

    This is the standard 32-bit Mersenne twister of Matsumoto and Nishimura
    (1998), seeded with their ``init_genrand``. Its period is 2^19937 - 1.
    Python's ``random`` module uses the same generator, but seeds it
    differently, so the outputs do not match ``random.seed(seed)``.

    Args:
        seed: Any integer in range(2**32).
        n: Number of outputs to generate.

    Returns:
        List of n integers, each in range(2**32).
    """
    if not 0 <= seed < 2**32:
        raise ValueError("seed must satisfy 0 <= seed < 2**32")
    if n < 0:
        raise ValueError("n must be nonnegative")

    # Seeding: fill the 624-word state from the seed.
    mt = [0] * 624
    mt[0] = seed
    for i in range(1, 624):
        mt[i] = (1812433253 * (mt[i - 1] ^ (mt[i - 1] >> 30)) + i) & MASK32

    values = []
    index = 624
    for _ in range(n):
        if index == 624:
            # Twist: regenerate all 624 words at once.
            for i in range(624):
                y = (mt[i] & 0x80000000) | (mt[(i + 1) % 624] & 0x7FFFFFFF)
                mt[i] = mt[(i + 397) % 624] ^ (y >> 1)
                if y & 1:
                    mt[i] ^= 0x9908B0DF
            index = 0

        # Tempering: scramble the state word before outputting it.
        y = mt[index]
        y ^= y >> 11
        y ^= (y << 7) & 0x9D2C5680
        y ^= (y << 15) & 0xEFC60000
        y ^= y >> 18
        values.append(y)
        index += 1

    return values


# ------------------------------------------------------------
# Blum Blum Shub
# ------------------------------------------------------------

def blum_blum_shub(
    seed: int,
    p: int,
    q: int,
    n: int,
    bits_per_value: int = 1,
) -> list[int]:
    """Generate n pseudorandom values using Blum Blum Shub.

    With M = p * q, the state starts at x = seed^2 mod M and each step
    squares it: x -> x^2 mod M. Each step outputs the lowest bit of x.

    p and q should be distinct primes, both congruent to 3 mod 4. This
    function checks the congruences but does not test primality.

    Args:
        seed: Initial value, with 1 < seed < p*q and gcd(seed, p*q) = 1.
        p: A prime with p % 4 == 3.
        q: A prime with q % 4 == 3, different from p.
        n: Number of outputs to generate.
        bits_per_value: Output bits packed into each returned integer.

    Returns:
        List of n integers, each in range(2**bits_per_value).
    """
    if p % 4 != 3 or q % 4 != 3:
        raise ValueError("p and q must both be 3 mod 4")
    if p == q:
        raise ValueError("p and q must be different")
    M = p * q
    if not 1 < seed < M or seed % p == 0 or seed % q == 0:
        raise ValueError("seed must satisfy 1 < seed < p*q, coprime to p*q")
    if n < 0:
        raise ValueError("n must be nonnegative")

    x = seed * seed % M
    bits = []
    for _ in range(n * bits_per_value):
        x = x * x % M
        bits.append(x & 1)

    return _pack_bits(bits, bits_per_value)


# ------------------------------------------------------------
# Hash-based generator (SHA-256 in counter mode)
# ------------------------------------------------------------

def hash_based_generator(
    seed: int,
    n: int,
    bits_per_value: int = 32,
) -> list[int]:
    """Generate n pseudorandom values by hashing seed and a counter.

    Block i is SHA-256(seed || i), where seed and i are each written as 8
    bytes, big-endian. The 256-bit blocks are joined into one long bit string,
    which is cut into values of ``bits_per_value`` bits.

    Args:
        seed: Any integer in range(2**64).
        n: Number of outputs to generate.
        bits_per_value: Bits in each returned integer.

    Returns:
        List of n integers, each in range(2**bits_per_value).
    """
    if not 0 <= seed < 2**64:
        raise ValueError("seed must satisfy 0 <= seed < 2**64")
    if bits_per_value <= 0:
        raise ValueError("bits_per_value must be positive")
    if n < 0:
        raise ValueError("n must be nonnegative")

    total_bits = n * bits_per_value
    blocks = []
    counter = 0
    while 256 * len(blocks) < total_bits:
        data = seed.to_bytes(8, "big") + counter.to_bytes(8, "big")
        blocks.append(hashlib.sha256(data).digest())
        counter += 1

    bit_string = "".join(format(byte, "08b") for block in blocks
                         for byte in block)
    return [int(bit_string[i:i + bits_per_value], 2)
            for i in range(0, total_bits, bits_per_value)]


# ------------------------------------------------------------
# ChaCha20
# ------------------------------------------------------------

def _rotl32(x, k):
    return ((x << k) | (x >> (32 - k))) & MASK32


def _quarter_round(s, a, b, c, d):
    s[a] = (s[a] + s[b]) & MASK32
    s[d] = _rotl32(s[d] ^ s[a], 16)
    s[c] = (s[c] + s[d]) & MASK32
    s[b] = _rotl32(s[b] ^ s[c], 12)
    s[a] = (s[a] + s[b]) & MASK32
    s[d] = _rotl32(s[d] ^ s[a], 8)
    s[c] = (s[c] + s[d]) & MASK32
    s[b] = _rotl32(s[b] ^ s[c], 7)


def chacha20_block(key: bytes, counter: int, nonce: bytes) -> list[int]:
    """One ChaCha20 block (RFC 8439, section 2.3) as sixteen 32-bit words.

    The state is four constant words, eight key words, the block counter and
    three nonce words. Twenty rounds of quarter-round mixing follow, and the
    original state is added back in.
    """
    if len(key) != 32 or len(nonce) != 12:
        raise ValueError("key must be 32 bytes and nonce 12 bytes")
    constants = [0x61707865, 0x3320646E, 0x79622D32, 0x6B206574]
    words = lambda b: [int.from_bytes(b[i:i + 4], "little")
                       for i in range(0, len(b), 4)]
    initial = constants + words(key) + [counter & MASK32] + words(nonce)

    s = list(initial)
    for _ in range(10):
        # Column rounds.
        _quarter_round(s, 0, 4, 8, 12)
        _quarter_round(s, 1, 5, 9, 13)
        _quarter_round(s, 2, 6, 10, 14)
        _quarter_round(s, 3, 7, 11, 15)
        # Diagonal rounds.
        _quarter_round(s, 0, 5, 10, 15)
        _quarter_round(s, 1, 6, 11, 12)
        _quarter_round(s, 2, 7, 8, 13)
        _quarter_round(s, 3, 4, 9, 14)

    return [(x + y) & MASK32 for x, y in zip(s, initial)]


def chacha20(seed: int, n: int, nonce: int = 0) -> list[int]:
    """Generate n pseudorandom 32-bit integers from the ChaCha20 keystream.

    The seed is the 256-bit key (written as 32 bytes, little-endian). Blocks
    0, 1, 2, ... are generated with the given nonce, and their words are
    output in order.

    Args:
        seed: Any integer in range(2**256).
        n: Number of outputs to generate.
        nonce: Any integer in range(2**96).

    Returns:
        List of n integers, each in range(2**32).
    """
    if not 0 <= seed < 2**256:
        raise ValueError("seed must satisfy 0 <= seed < 2**256")
    if not 0 <= nonce < 2**96:
        raise ValueError("nonce must satisfy 0 <= nonce < 2**96")
    if n < 0:
        raise ValueError("n must be nonnegative")

    key = seed.to_bytes(32, "little")
    nonce_bytes = nonce.to_bytes(12, "little")
    values = []
    counter = 0
    while len(values) < n:
        values.extend(chacha20_block(key, counter, nonce_bytes))
        counter += 1
    return values[:n]


# ------------------------------------------------------------
# Period finding
# ------------------------------------------------------------

def find_period(values: list[int]) -> tuple[int, int] | None:
    """Find where a sequence starts repeating, and its period.

    Returns (start, period): from index ``start`` on, ``values[i] ==
    values[i + period]`` all the way to the end, and at least one full
    period is seen repeated after ``start`` (so the list needs at least
    start + 2 * period values). Among all such answers it returns the one
    with the earliest start, and then the smallest period. A sequence can
    have a tail before its cycle (start > 0), like the rho shape in
    Pollard's rho.

    Note: this looks only at the outputs. Two equal outputs do not always
    mean the generator's hidden state repeated, so a long enough list is
    needed to trust the answer.

    Args:
        values: The sequence to examine.

    Returns:
        (start, period), or None if no period is seen.
    """
    length = len(values)
    best = None
    for period in range(1, length // 2 + 1):
        # Walk back from the end while the sequence matches itself
        # shifted by period.
        start = length - period
        while start > 0 and values[start - 1] == values[start - 1 + period]:
            start -= 1
        if length - start >= 2 * period:
            if best is None or start < best[0]:
                best = (start, period)
            if start == 0:
                break
    return best
