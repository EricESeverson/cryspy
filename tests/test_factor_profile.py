"""The factoring profiler's answer checking, and one small run."""
import io

from cryspy.profiling.factor_profile import judge, test_factor, CASES, FAMILIES


def test_judge_accepts_a_factor_or_a_factorization():
    assert judge(7, 91)[0] == "ok"
    assert judge(13, 91)[0] == "ok"
    assert judge([7, 13], 91)[0] == "ok"
    assert judge((3, 11, 17), 561)[0] == "ok"
    assert judge({3: 1, 11: 1, 17: 1}, 561)[0] == "ok"
    assert judge({2: 4}, 16)[0] == "ok"


def test_judge_rejects_trivial_and_wrong_answers():
    assert judge(1, 91) == ("wrong", "gave 1")
    assert judge(91, 91) == ("wrong", "gave n")
    assert judge([91], 91)[0] == "wrong"
    assert judge({91: 1}, 91)[0] == "wrong"
    assert judge(5, 91)[0] == "wrong"
    assert judge([7, 7], 91) == ("wrong", "product is not n")
    assert judge(True, 91)[0] == "wrong"
    assert judge("7", 91)[0] == "wrong"


def test_judge_none_means_no_factor():
    assert judge(None, 91)[0] == "none"


def test_cases_are_composite_and_grouped():
    assert all(c["n"] > 3 for c in CASES)
    assert FAMILIES[-1] == "puzzles"
    assert len({c["id"] for c in CASES}) == len(CASES)


def test_small_run():
    def factor_trial(n):
        d = 2
        while d * d <= n:
            if n % d == 0:
                return d
            d += 1
        return None

    out = io.StringIO()
    cols = test_factor(factor_trial, families=["small"], markdown=True,
                       out=out, time_limit=0.5)
    statuses = [s for _, s, *_ in cols[0]]
    assert statuses.count("ok") >= 11
    assert "small and odd shapes" in out.getvalue()
