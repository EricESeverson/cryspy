import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest

from cryspy.discrete_log import (dlog_index_calculus, dlog_pohlig_hellman_iterative,
                         dlog_pohlig_hellman_recursive, dlog_rho, dlog_slow,
                         dlog_split, dlog_window, index_calculus_descent,
                         index_calculus_table, order_of, prime_list)

ALL = [dlog_slow, dlog_window, dlog_split, dlog_pohlig_hellman_recursive,
       dlog_pohlig_hellman_iterative, dlog_rho, dlog_index_calculus]

PROBLEMS = [(2, 67, 101), (3, 67, 401), (2, 7, 61), (2, 1000, 1979),
            (2, 1000, 2069), (3, 64675, 65537), (2, 138662, 1000003),
            (4, 596, 1019), (100, 100, 101), (3, 1, 17)]


@pytest.mark.parametrize("f", ALL, ids=lambda f: f.__name__)
@pytest.mark.parametrize("g, h, p", PROBLEMS)
def test_dlog(f, g, h, p):
    x = f(g, h, p)
    assert pow(g, x, p) == h % p


@pytest.mark.parametrize("f", ALL, ids=lambda f: f.__name__)
def test_no_log(f):
    assert f(2, 5, 23) is None          # 5 is not a power of 2 mod 23


def test_board_examples():
    assert dlog_pohlig_hellman_recursive(2, 67, 101) == 81
    assert dlog_pohlig_hellman_iterative(2, 67, 101) == 81


def test_order_of():
    assert order_of(2, 101) == 100
    assert order_of(4, 1019) == 509
    assert order_of(100, 101) == 2
    assert prime_list(40) == [2, 2, 2, 5]


def test_window_with_order():
    # 4 has order 509 mod 1019, so a window of about sqrt(509) is enough
    assert pow(4, dlog_window(4, 596, 1019, order=509), 1019) == 596


def test_index_calculus_table():
    p, g = 1000003, 2
    table = index_calculus_table(g, p)
    for q, log_q in table.items():
        assert pow(g, log_q, p) == q
    x = index_calculus_descent(g, 777, p, table)
    assert pow(g, x, p) == 777
