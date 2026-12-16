import math

import cryspy as cp


def product(factors):
    return math.prod(p ** e for p, e in factors.items())


def test_every_method_is_flat():
    for name in ["factor", "factorize", "factor_trial", "factor_rho", "factor_p_minus_1",
                 "factor_quadratic_sieve", "factor_qs_fast", "dlog", "dlog_window",
                 "dlog_rho", "dlog_pohlig_hellman_iterative", "dlog_index_calculus",
                 "index_calculus_table", "index_calculus_descent", "dlog_index_calculus_fast"]:
        assert callable(getattr(cp, name)), name
    assert cp.discrete_log.dlog_window is cp.dlog_window
    assert cp.factoring.factor_quadratic_sieve is cp.factor_quadratic_sieve


def test_factor_trial_is_the_board_version():
    assert cp.factor_trial(2047) == 23
    assert cp.factor_trial(97) == 97


def test_factor():
    assert cp.factor(97) == 97
    assert cp.factor(4) == 2
    for n in [2033, 2047, 100000000003 * 200000000041,     # rho
              100000000000031 * 200000000000027,          # above 10^20
              1000000000039 ** 3]:                        # a perfect power
        d = cp.factor(n)
        assert 1 < d < n and n % d == 0, n


def test_factorize():
    for n in [2, 360, 2033, 2047, 7 * 1000000000039 * 10000000000037, 1000000000039 ** 3]:
        f = cp.factorize(n)
        assert product(f) == n
        assert all(cp.is_prime(p) for p in f)


def test_dlog_pohlig_hellman_path():
    p = cp.next_prime(10 ** 12)                  # p - 1 has no prime above 10^10
    g = cp.find_gen(p)
    assert pow(g, cp.dlog(g, 67, p), p) == 67


def test_dlog_index_calculus_path():
    p = 20000000687                              # p = 2q + 1, q prime and above 10^10
    g = cp.find_gen(p)
    assert pow(g, cp.dlog(g, 67, p), p) == 67


def test_dlog_no_answer():
    p = 23
    g = 2                                        # 2 has order 11 mod 23
    assert cp.dlog(g, 5, p) is None              # 5 is not a power of 2 mod 23
    assert cp.dlog(g, 4, p) == 2
