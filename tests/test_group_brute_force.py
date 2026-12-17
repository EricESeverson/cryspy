"""Riley's review of v0.8.0: brute-force group dlogs, and Zn / ZpStar in their own file."""

import random

from cryspy import discrete_log
from cryspy.group_dlog import dlog_bsgs, dlog_slow, dlog_slowest
from cryspy.groups import Zn, ZpStar
import cryspy.integer_groups as integer_groups


def test_old_import_path_still_works():
    assert Zn is integer_groups.Zn and ZpStar is integer_groups.ZpStar


def test_brute_force_matches_mod_p():
    p, G = 1019, ZpStar(1019)
    random.seed(1)
    for _ in range(20):
        h = random.randrange(1, p)
        expected = discrete_log.dlog_slow(2, h, p)
        assert dlog_slow(G, 2, h) == expected == dlog_slowest(G, 2, h)


def test_brute_force_agrees_with_bsgs_in_Zn():
    G = Zn(1000)
    for h in [0, 7, 861, 999]:
        x = dlog_slow(G, 7, h)
        assert x == dlog_slowest(G, 7, h) == dlog_bsgs(G, 7, h)
        assert G.power(7, x) == h


def test_none_when_h_is_not_a_power():
    G = ZpStar(13)
    # 3 has order 3: its powers are 1, 3, 9
    assert dlog_slow(G, 3, 2) is None and dlog_slowest(G, 3, 2) is None
    assert dlog_slow(G, 3, 9, n=3) == 2
