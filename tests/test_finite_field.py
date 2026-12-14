"""Tests for cryspy.finite_field, written against its current methods.

Polynomials are compared by their coeffs lists (lowest degree first, no
trailing zeros), since Polynomial has no == yet.
"""

import random
from itertools import product

import pytest

from cryspy.finite_field import FiniteField, Polynomial

P = Polynomial


def poly(*exponents):
    """Polynomial over F_2 from the exponents of its terms: poly(2, 0) = x^2 + 1."""
    coeffs = [0] * (max(exponents) + 1)
    for e in exponents:
        coeffs[e] = 1
    return P(coeffs)


# ---------------------------------------------------------------- Polynomial

def test_trim_and_degree():
    assert P([1, 2, 0, 0]).coeffs == [1, 2]
    assert P([0, 0]).deg() == -1
    assert P([5]).deg() == 0


def test_str_shows_the_right_exponents():
    # x (coeffs [0, 1]) has a single term, x^1.
    assert "x^1" in str(P([0, 1]))
    assert "x^0" not in str(P([0, 1]))
    # 3 + 2x^2
    s = str(P([3, 0, 2]))
    assert "3x^0" in s and "2x^2" in s


def test_add_and_multiply_mod_p():
    assert P([1, 1]).add(P([1, 1]), 2).coeffs == []             # (x+1) + (x+1) = 0 over F_2
    assert P([1, 1]).multiply(P([1, 1]), 2).coeffs == [1, 0, 1]  # (x+1)^2 = x^2 + 1 over F_2
    assert P([1, 1]).multiply(P([1, 1]), 3).coeffs == [1, 2, 1]


def test_divmod_reconstructs():
    random.seed(1)
    for p in (2, 3, 5, 7):
        for _ in range(50):
            a = P([random.randrange(p) for _ in range(random.randrange(1, 9))])
            d = P([random.randrange(p) for _ in range(random.randrange(1, 5))] + [random.randrange(1, p)])
            q, r = a.divmod(d, p)
            assert r.deg() < d.deg()
            assert q.multiply(d, p).add(r, p).coeffs == a.mod_coeffs(p).coeffs


def test_divide_by_zero():
    with pytest.raises(ZeroDivisionError):
        P([1, 1]).divmod(P([]), 2)


@pytest.mark.parametrize("f, p, expected", [
    (P([0, 1]), 2, True),            # x
    (P([1, 1]), 2, True),            # x + 1
    (P([3, 2]), 5, True),            # 2x + 3, any degree-1 polynomial
    (poly(2, 1, 0), 2, True),        # x^2 + x + 1
    (poly(2, 0), 2, False),          # x^2 + 1 = (x + 1)^2
    (poly(3, 1, 0), 2, True),        # x^3 + x + 1
    (poly(4, 1, 0), 2, True),
    (poly(4, 2, 0), 2, False),       # (x^2 + x + 1)^2: no roots, still reducible
    (poly(8, 4, 3, 1, 0), 2, True),  # the AES polynomial
    (poly(8, 4, 3, 1), 2, False),    # divisible by x
    (P([1, 0, 1]), 3, True),         # x^2 + 1 over F_3
    (P([1, 0, 1]), 5, False),        # x^2 + 1 = (x - 2)(x + 2) over F_5
    (P([1, 0, 1]), 7, True),         # x^2 + 1 over F_7: -1 is not a square mod 7
    (P([2, 0, 0, 1]), 7, True),      # x^3 + 2 over F_7
    (P([1, 0, 0, 1]), 7, False),     # x^3 + 1 has the root -1
    (P([5]), 7, False),              # constants are not irreducible
])
def test_is_irreducible(f, p, expected):
    assert f.is_irreducible(p) == expected
    assert f.is_irreducible_slow(p) == expected


def test_is_irreducible_counts_over_f2():
    # Over F_2 there are exactly 2, 1, 2, 3, 6, 9 monic irreducible
    # polynomials of degree 1, 2, 3, 4, 5, 6.
    expected = {1: 2, 2: 1, 3: 2, 4: 3, 5: 6, 6: 9}
    for d, count in expected.items():
        found = sum(P(list(low) + [1]).is_irreducible(2)
                    for low in product(range(2), repeat=d))
        assert found == count, d


@pytest.mark.parametrize("p, max_degree", [(2, 8), (3, 5), (5, 4), (7, 3)])
def test_rabin_agrees_with_slow(p, max_degree):
    # every monic polynomial up to max_degree, both tests give the same answer
    for d in range(1, max_degree + 1):
        for low in product(range(p), repeat=d):
            f = P(list(low) + [1])
            assert f.is_irreducible(p) == f.is_irreducible_slow(p), (p, f.coeffs)


def test_rabin_on_big_known_polynomials():
    # far too big for trial division
    assert poly(64, 4, 3, 1, 0).is_irreducible(2)
    assert poly(128, 7, 2, 1, 0).is_irreducible(2)
    assert not poly(128, 7, 2, 1).is_irreducible(2)                # divisible by x
    assert not poly(64, 4, 3, 1, 0).multiply(poly(64, 4, 3, 1, 0), 2).is_irreducible(2)  # a square


def test_gcd():
    a = poly(2, 1, 0).multiply(poly(1, 0), 2)    # (x^2 + x + 1)(x + 1)
    b = poly(2, 1, 0).multiply(poly(1), 2)       # (x^2 + x + 1) x
    assert a.gcd(b, 2).coeffs == poly(2, 1, 0).coeffs
    assert poly(1, 0).gcd(poly(1), 2).coeffs == [1]


# ---------------------------------------------------------------- FiniteField

FIELDS = [
    (2, poly(2, 1, 0)),           # F_4
    (2, poly(3, 1, 0)),           # F_8
    (3, P([1, 0, 1])),            # F_9
    (2, poly(4, 1, 0)),           # F_16
    (5, P([2, 0, 1])),            # F_25
    (7, P([1, 0, 1])),            # F_49
    (2, poly(8, 4, 3, 1, 0)),     # F_256
]
IDS = ["F4", "F8", "F9", "F16", "F25", "F49", "F256"]


def all_elements(F):
    for coeffs in product(range(F.p), repeat=F.n):
        yield F.element(list(coeffs))


def nonzero_elements(F):
    for a in all_elements(F):
        if a.deg() != -1:
            yield a


@pytest.mark.parametrize("p, f", FIELDS, ids=IDS)
def test_size(p, f):
    F = FiniteField(p, f)
    assert F.size == p ** f.deg()
    assert len({tuple(a.coeffs) for a in all_elements(F)}) == F.size


@pytest.mark.parametrize("p, f", FIELDS, ids=IDS)
def test_every_nonzero_element_has_an_inverse(p, f):
    F = FiniteField(p, f)
    one = F.element([1]).coeffs
    for a in nonzero_elements(F):
        assert F.multiply(a, F.inverse(a)).coeffs == one


@pytest.mark.parametrize("p, f", FIELDS, ids=IDS)
def test_fermat(p, f):
    # a^(q-1) = 1 for a != 0, and a^q = a for every a.
    F = FiniteField(p, f)
    one = F.element([1]).coeffs
    for a in all_elements(F):
        assert F.power(a, F.size).coeffs == a.coeffs
        if a.deg() != -1:
            assert F.power(a, F.size - 1).coeffs == one


@pytest.mark.parametrize("p, f", FIELDS, ids=IDS)
def test_field_laws_on_random_elements(p, f):
    F = FiniteField(p, f)
    random.seed(2)
    rand = lambda: F.element([random.randrange(p) for _ in range(F.n)])
    for _ in range(200):
        a, b, c = rand(), rand(), rand()
        assert F.add(a, b).coeffs == F.add(b, a).coeffs
        assert F.multiply(a, b).coeffs == F.multiply(b, a).coeffs
        assert (F.multiply(F.multiply(a, b), c).coeffs
                == F.multiply(a, F.multiply(b, c)).coeffs)
        assert (F.multiply(a, F.add(b, c)).coeffs
                == F.add(F.multiply(a, b), F.multiply(a, c)).coeffs)


@pytest.mark.parametrize("p, f", FIELDS, ids=IDS)
def test_negative_powers(p, f):
    F = FiniteField(p, f)
    random.seed(3)
    a = F.element([random.randrange(1, p)] + [random.randrange(p) for _ in range(F.n - 1)])
    assert F.power(a, -1).coeffs == F.inverse(a).coeffs
    assert F.multiply(F.power(a, 5), F.power(a, -5)).coeffs == F.element([1]).coeffs


def test_inverse_of_zero():
    F = FiniteField(2, poly(3, 1, 0))
    with pytest.raises(ZeroDivisionError):
        F.inverse(F.element([0]))


def test_aes_example():
    # FIPS 197, section 4.2: {57} * {83} = {c1} in the AES field.
    F = FiniteField(2, poly(8, 4, 3, 1, 0))
    byte = lambda v: F.element([(v >> i) & 1 for i in range(8)])
    assert F.multiply(byte(0x57), byte(0x83)).coeffs == byte(0xC1).coeffs


@pytest.mark.parametrize("p, f", [
    (2, poly(2, 0)),        # reducible
    (5, P([1, 0, 1])),      # reducible over F_5
    (4, P([1, 1, 1])),      # 4 is not prime
    (3, P([1, 0, 2])),      # not monic
])
def test_constructor_rejects(p, f):
    with pytest.raises(ValueError):
        FiniteField(p, f)


# ---------------------------------------------------------------- scaling helpers (issue #70)

def test_field_cases_up_to_256():
    from cryspy.finite_field.scaling import field_cases
    cases = field_cases(256)
    assert all(n >= 2 and p ** n <= 256 for p, n in cases)
    assert {(2, 8), (3, 2), (5, 3), (7, 2), (13, 2)} <= set(cases)
    assert (17, 2) not in cases
    assert field_cases(256, {3}) == [(3, 2), (3, 3), (3, 4), (3, 5)]


def test_time_irreducibility_checks_both_methods():
    from cryspy.finite_field.scaling import time_irreducibility
    records = time_irreducibility(["is_irreducible_slow", "is_irreducible"], [(3, 2)], limit=2)
    assert len(records) == 6                     # 2 methods x 3 inputs
    assert all(isinstance(r["seconds"], float) and r["q"] == 9 for r in records)


@pytest.mark.parametrize("p, n", [(2, 2), (2, 3), (2, 8), (2, 32), (3, 4), (5, 3)])
def test_irreducibility_inputs(p, n):
    from cryspy.finite_field.scaling import irreducibility_inputs
    inputs = irreducibility_inputs(p, n)
    assert [label for label, _, _ in inputs] == ["irreducible", "x^n", "product"]
    for label, f, expected in inputs:
        assert f.deg() == n
        assert f.is_irreducible(p) == expected
    product = inputs[2][1]
    assert product.coeffs[0] % p != 0            # no factor x, unlike x^n


def test_degree_cases():
    from cryspy.finite_field.scaling import degree_cases
    assert degree_cases(2, 2, 5) == [(2, 2), (2, 3), (2, 4), (2, 5)]


def test_time_per_call_single_call_timeout():
    import time
    from cryspy.finite_field.scaling import time_per_call
    assert time_per_call(lambda: time.sleep(0.5), limit=0.05) == (None, None, 1)


def test_time_per_call_batch_timeout_retries_smaller():
    import time
    from cryspy.finite_field.scaling import time_per_call
    calls = []

    def call():                                  # first call fast, later calls slower
        calls.append(1)
        if len(calls) > 1:
            time.sleep(0.002)
        return "ok"

    answer, seconds, batch = time_per_call(call, limit=0.05, repeats=3, target=1.0)
    assert answer == "ok"
    assert seconds is not None and seconds >= 0.002
    assert batch * 0.002 < 0.05                  # the batch was cut down to fit the limit
