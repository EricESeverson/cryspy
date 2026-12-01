"""crt tests: every answer is checked against a brute-force search.

Run from the repo folder with:  python3 tests/test_crt.py
"""

import itertools
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from cryspy import crt, lcm


def brute(*pairs):
    m = lcm(*(n for _, n in pairs))
    xs = [x for x in range(m) if all(x % n == a % n for a, n in pairs)]
    return (xs[0], m) if xs else None


def test_examples():
    assert crt((1, 4), (1, 3), (4, 5)) == (49, 60)
    assert crt((1, 4), (3, 6)) == (9, 12)
    assert crt((3, 4), (1, 6)) == (7, 12)
    assert crt((1, 8), (5, 12)) == (17, 24)
    assert crt((2, 3)) == (2, 3)


def test_no_solution():
    try:
        crt((1, 4), (2, 6))
    except ValueError:
        return
    assert False, "crt((1, 4), (2, 6)) should raise ValueError"


def test_against_brute_force():
    for m1, m2, m3 in itertools.product(range(1, 13), repeat=3):
        for a1, a2, a3 in [(0, 0, 0), (1, 2, 3), (m1 - 1, 5, 7)]:
            pairs = ((a1, m1), (a2, m2), (a3, m3))
            want = brute(*pairs)
            if want is None:
                try:
                    crt(*pairs)
                except ValueError:
                    continue
                assert False, pairs
            assert crt(*pairs) == want, (pairs, crt(*pairs), want)


if __name__ == "__main__":
    test_examples()
    test_no_solution()
    test_against_brute_force()
    print("all crt tests pass")
