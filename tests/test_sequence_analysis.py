"""Tests for sequence_analysis.py: the counting functions on small
sequences worked out by hand, then the generators run through them."""

import pytest

from cryspy.prng import chacha20, linear_congruential_generator
from cryspy.sequence_analysis import (bigram_counts, find_period,
                                      integers_to_bits, run_lengths,
                                      shannon_entropy)


def test_entropy_by_hand():
    assert shannon_entropy([]) == 0.0
    assert shannon_entropy([7, 7, 7, 7]) == 0.0
    assert shannon_entropy([0, 1, 0, 1]) == 1.0
    assert shannon_entropy([0, 1, 2, 3]) == 2.0
    # 1/2, 1/4, 1/4: 1/2 * 1 + 1/4 * 2 + 1/4 * 2
    assert shannon_entropy("aabc") == 1.5


def test_find_period_by_hand():
    assert find_period([1, 2, 3, 1, 2, 3]) == (0, 3)
    assert find_period([5, 5, 5, 5]) == (0, 1)
    # a tail of two values, then the cycle 1, 2 (the rho shape)
    assert find_period([9, 8, 1, 2, 1, 2, 1, 2]) == (2, 2)
    # one full period has to be seen repeated
    assert find_period([1, 2, 3, 1, 2]) is None
    assert find_period([1, 2, 3, 4]) is None


def test_find_period_of_a_small_lcg():
    # x -> 5x + 3 mod 16 has full period 16 (Hull-Dobell)
    values = linear_congruential_generator(seed=1, a=5, c=3, m=16, n=40)
    assert find_period(values) == (0, 16)


def test_bigram_counts_by_hand():
    counts = bigram_counts([0, 1, 1, 0, 1])
    assert counts == {(0, 1): 2, (1, 1): 1, (1, 0): 1}
    assert sum(counts.values()) == 4


def test_run_lengths_by_hand():
    assert run_lengths([]) == []
    assert run_lengths([1]) == [1]
    assert run_lengths([0, 0, 1, 1, 1, 0]) == [2, 3, 1]


def test_integers_to_bits():
    assert integers_to_bits([5, 0, 3], 3) == [1, 0, 1, 0, 0, 0, 0, 1, 1]
    with pytest.raises(ValueError):
        integers_to_bits([8], 3)


def test_chacha20_looks_random():
    # 20000 bits: entropy close to 1 bit, no real cycle, runs about half 1s
    bits = integers_to_bits(chacha20(seed=2026, n=625), 32)
    assert shannon_entropy(bits) > 0.999
    # find_period still answers: the last few bits repeat by chance (here
    # the final two bits are equal, so it reports start 19998, period 1).
    # A real cycle would start near the beginning.
    start, period = find_period(bits)
    assert start > len(bits) - 50
    runs = run_lengths(bits)
    assert 0.45 < runs.count(1) / len(runs) < 0.55


def test_plot_everything_runs():
    pytest.importorskip("matplotlib")
    import matplotlib
    matplotlib.use("Agg")
    from cryspy.sequence_analysis import plot_everything
    values = linear_congruential_generator(seed=1, a=5, c=3, m=2**6, n=200)
    plot_everything(values, title="LCG", possible_values=range(2**6),
                    bits_per_value=6, max_lag=10)
