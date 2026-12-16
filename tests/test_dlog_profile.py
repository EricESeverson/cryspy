"""The discrete log profiler's answer checking, and one small run."""
import io

from cryspy.profiling.dlog_profile import judge, test_dlog, CASES, FAMILIES


def test_judge_accepts_any_x_that_works():
    assert judge(4, 2, 16, 101)[0] == "ok"
    assert judge(104, 2, 16, 101)[0] == "ok"      # 4 + 100 works too
    assert judge(-96, 2, 16, 101)[0] == "ok"      # so does 4 - 100
    assert judge(0, 5, 1, 101)[0] == "ok"
    assert judge(1, 1, 1, 7)[0] == "ok"


def test_judge_rejects_wrong_answers():
    assert judge(5, 2, 16, 101) == ("wrong", "gave 5")
    assert judge(True, 2, 2, 101)[0] == "wrong"
    assert judge("4", 2, 16, 101)[0] == "wrong"
    assert judge([4], 2, 16, 101)[0] == "wrong"


def test_judge_none_means_no_log():
    assert judge(None, 2, 16, 101)[0] == "none"
    assert judge(None, 2, 5, 23, no_log=True)[0] == "ok"
    assert judge(3, 2, 5, 23, no_log=True)[0] == "wrong"


def test_cases_check_out():
    assert len({c["id"] for c in CASES}) == len(CASES)
    assert "safe primes" in FAMILIES
    for c in CASES:
        assert 0 <= c["g"] < c["p"] and 0 <= c["h"] < c["p"]
        assert pow(c["h"], c["p"] - 1, c["p"]) == 1


def test_small_run():
    def dlog_brute(g, h, p):
        e = 1
        for x in range(p):
            if e == h:
                return x
            e = e * g % p
        return None

    out = io.StringIO()
    cols = test_dlog(dlog_brute, families=["small"], markdown=True,
                     out=out, time_limit=0.5)
    statuses = [s for _, s, *_ in cols[0]]
    assert statuses.count("ok") == len(statuses)
    assert "small and odd shapes" in out.getvalue()
