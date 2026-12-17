"""Shor's algorithm, with the quantum period finder simulated classically.

Written by Claude for issue #63. `factor_shor` follows the pseudocode in
the issue line by line. `_shor(g, n)` plays the part of the quantum
computer: it returns the period r of g^x mod n, found the way Shor's
algorithm finds it (measure, apply the QFT, measure, continued fractions).

The quantum computer here is simulated. A real one holds all 2^t amplitudes
at once; a classical simulation has to store them, which is why it cannot
go far.

Worked example, N = 21 and g = 2 (the visualizer's default):
    the period of 2^x mod 21 is r = 6. This file's counting register has
    2 * bit length = 10 qubits, Q = 1024 >= 21^2 (the visualizer uses the
    smallest such power, Q = 512; both work). A measurement y = 171 is near
    1 * Q/r = 170.67, and continued fractions give 171/1024 ~ 1/6, so
    r = 6. Then 2^3 = 8,
    gcd(7, 21) = 7 and gcd(9, 21) = 3. tests/test_shor_examples.py runs
    this and the visualizer's other examples (N = 91; 2033 and 2047, where
    g = 2 fails and g = 3 works).

Visualizer: visualizers/shor/ ("Shor's algorithm"), live at
https://eric-severson.netlify.app/cryptography/shor/ . It draws each step
for any N up to 4095, with the quantum part and the QFT phases in tabs.
"""
import math
import random

import numpy as np

from .number_theory import gcd

# Largest counting register simulated amplitude by amplitude (2^22 numbers).
MAX_STATEVECTOR_QUBITS = 22


def _register_size(n: int) -> int:
    """Number of qubits t in the counting register: 2^t is at least n^2."""
    return 2 * n.bit_length()


def _powers_table(g: int, n: int, Q: int) -> np.ndarray:
    """The oracle: g^x mod n for every x = 0, 1, ..., Q - 1."""
    f = np.empty(Q, dtype=np.int64)
    f[0] = 1
    size, step = 1, g % n
    while size < Q:
        f[size:2 * size] = f[:size] * step % n
        size, step = 2 * size, step * step % n
    return f


def _measure_statevector(g: int, n: int, t: int, rng) -> int:
    """Simulates the circuit amplitude by amplitude and returns the measured y."""
    Q = 2 ** t
    f = _powers_table(g, n, Q)

    # Measure the second register: we see some value v = g^x0 mod n, and the
    # first register is left in an equal superposition of every x with
    # g^x = v (mod n). Those x are x0, x0 + r, x0 + 2r, ...
    v = f[rng.integers(Q)]
    amplitudes = (f == v).astype(np.complex128)
    amplitudes /= math.sqrt(amplitudes.real.sum())

    # QFT: |x> -> (1 / sqrt(Q)) sum_y e^(2 pi i x y / Q) |y>.
    amplitudes = np.fft.ifft(amplitudes) * math.sqrt(Q)

    # Measure the first register.
    probabilities = np.abs(amplitudes) ** 2
    return int(rng.choice(Q, p=probabilities / probabilities.sum()))


def _measure_from_formula(g: int, n: int, t: int, rng, window: int = 64) -> int:
    """Samples the measured y from its formula, for registers too big to store.

    The formula needs r, so this computes r classically (by multiplying by g
    until it gets back to 1). That is exactly the slow step the quantum
    computer replaces. The rest of Shor's algorithm still has to recover r
    from y on its own.

    After the QFT, the probability of y is proportional to
        sin^2(pi M r y / Q) / sin^2(pi r y / Q),
    where M is the number of x in the comb x0, x0 + r, x0 + 2r, ... below Q.
    It has r tall peaks, at y near jQ/r. This picks a peak j at random, then
    picks y near it with exactly those probabilities. It ignores y more than
    `window` away from every peak (well under 1% of the probability).
    """
    Q = 2 ** t
    r, x = 1, g % n
    while x != 1:
        x = x * g % n
        r += 1

    x0 = int(rng.integers(r))
    M = len(range(x0, Q, r))
    j = int(rng.integers(r))
    centre = (j * Q + r // 2) // r  # nearest integer to jQ/r
    ys = np.arange(centre - window, centre + window + 1) % Q

    theta = np.array([(int(y) * r) % Q for y in ys], dtype=np.float64) / Q
    s = np.sin(np.pi * theta)
    weights = np.full(len(ys), float(M) ** 2)
    nonzero = np.abs(s) > 1e-12
    weights[nonzero] = np.sin(np.pi * M * theta[nonzero]) ** 2 / s[nonzero] ** 2
    return int(rng.choice(ys, p=weights / weights.sum()))


def _period_from_measurement(y: int, Q: int, g: int, n: int) -> int | None:
    """Continued fractions: the first convergent denominator s of y / Q with
    g^s = 1 (mod n), or None if no denominator below n works."""
    a, b = y, Q
    k_prev, k = 1, 0  # denominators of the last two convergents
    while b:
        q = a // b
        a, b = b, a - q * b
        k_prev, k = k, q * k + k_prev
        if k >= n:
            return None
        if pow(g, k, n) == 1:
            return k
    return None


def _shor(g: int, n: int) -> int | None:
    """Quantum period finding, simulated.

    Returns r with g^r = 1 (mod n), the period of g^x mod n, or None when this
    run's measurement does not reveal it (Shor's algorithm then tries again).

    Up to MAX_STATEVECTOR_QUBITS qubits in the counting register (n below
    2^11 = 2048) every amplitude is simulated. Beyond that the measured y is
    sampled from its formula instead; see _measure_from_formula.

    Example: _shor(7, 15) is 4 most of the time, since 7^4 = 2401 = 1 (mod 15).
    """
    t = _register_size(n)
    rng = np.random.default_rng(random.getrandbits(64))
    if t <= MAX_STATEVECTOR_QUBITS:
        y = _measure_statevector(g, n, t, rng)
    else:
        y = _measure_from_formula(g, n, t, rng)
    return _period_from_measurement(y, 2 ** t, g, n)


def factor_shor(n: int, max_attempts: int = 100) -> int | None:
    """Finds a nontrivial factor of n by Shor's algorithm.

    Returns a factor d with 1 < d < n, or None if every attempt failed
    (always the case when n is prime or a prime power).

    Example: factor_shor(15) is 3 or 5.
    """
    if n % 2 == 0:
        return 2
    for _ in range(max_attempts):
        g = random.randint(2, n - 1)
        d = gcd(g, n)
        if d > 1:
            return d
        r = _shor(g, n)
        if r is None:
            continue
        if r % 2 == 1:
            continue
        x = pow(g, r // 2, n)
        if x == 1 or x == n - 1:
            continue
        p = gcd(x - 1, n)
        q = gcd(x + 1, n)
        if 1 < p < n:
            return p
        if 1 < q < n:
            return q
    return None
