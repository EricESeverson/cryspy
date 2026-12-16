"""The Unit 2 test numbers match what the test and its solutions say."""
from math import log

from cryspy import unit2_test as u2


def test_years():
    f = u2.factor_diagrams()
    assert len(f) == 60
    assert f[2033] == {19: 1, 107: 1}
    assert f[2047] == {23: 1, 89: 1}
    assert f[2027] == {2027: 1}
    assert f[2025] == {3: 4, 5: 2}


def test_power_maps():
    assert u2.POWER_MAPS[2033][-1] == 5040
    ys = u2.power_map(2033, 2)
    assert len(ys) == 2033 and ys[3] == 9 and ys[100] == 10000 % 2033


def test_log_stacks_and_L():
    stacks = u2.log_stacks()
    assert [p for p, _ in stacks] == [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47]
    assert abs(stacks[0][1] - log(2)) < 1e-12
    assert 50 < u2.L(2027) < 52


def test_smooth_rows():
    rows = {x: (v, f, smooth) for x, v, f, smooth in u2.smooth_rows()}
    assert min(rows) == 46 and max(rows) == 63
    assert rows[56] == (1089, {3: 2, 11: 2}, True)
    assert rows[54][0] == 869 and rows[54][1] == {11: 1, 79: 1} and not rows[54][2]


def test_mod_11():
    assert u2.square_map(11) == [0, 1, 4, 9, 5, 3, 3, 5, 9, 4, 1]
    holes = u2.lehmer_wheel(2047, 11)
    assert len(holes) == 6
    assert [x for x in range(46, 64) if (x * x - 2047) % 11 == 0] == [54, 56]
