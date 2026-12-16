"""The elliptic curve challenges: each one is what answers.json says it is.

Run from the repo folder with:  python3 tests/test_ec_challenges.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from cryspy import EllipticPoint, is_prime_miller_rabin

FOLDER = os.path.join(os.path.dirname(__file__), "..", "experiments", "elliptic-curve-challenges")
CHALLENGES = json.load(open(os.path.join(FOLDER, "challenges.json")))
ANSWERS = json.load(open(os.path.join(FOLDER, "answers.json")))


def points(c):
    P = EllipticPoint(*c["P"], c["a"], c["b"], c["p"])
    Q = EllipticPoint(*c["Q"], c["a"], c["b"], c["p"])
    return P, Q


def test_answers_are_right():
    for c, ans in zip(CHALLENGES, ANSWERS):
        P, Q = points(c)
        assert ans["k"] * P == Q
        assert (ans["order_of_P"] * P).is_infinity()
        assert (ans["curve_order"] * P).is_infinity()
        n = 1
        for q, e in ans["order_of_P_factored"].items():
            assert is_prime_miller_rabin(int(q))
            n *= int(q) ** e
            assert not (ans["order_of_P"] // int(q) * P).is_infinity()   # order is exactly this
        assert n == ans["order_of_P"]


def test_only_the_first_is_singular():
    for c in CHALLENGES:
        disc = (4 * c["a"] ** 3 + 27 * c["b"] ** 2) % c["p"]
        assert (disc == 0) == c["name"].startswith("1 ")


def test_solve_the_singular_one():
    c, ans = CHALLENGES[0], ANSWERS[0]
    P, Q = points(c)
    p = c["p"]
    t_P = P.X * pow(P.Y, -1, p) % p     # (X, Y) -> X / Y turns the group into (F_p, +)
    t_Q = Q.X * pow(Q.Y, -1, p) % p
    assert t_Q * pow(t_P, -1, p) % p == ans["k"]


def test_weaknesses():
    by_name = {a["name"][0]: (c, a) for c, a in zip(CHALLENGES, ANSWERS)}
    assert max(map(int, by_name["2"][1]["order_of_P_factored"])) < 2 ** 20      # smooth
    assert by_name["3"][1]["order_of_P"] < 2 ** 30 < by_name["3"][1]["curve_order"]
    assert by_name["4"][1]["order_of_P"] < 2 ** 45                               # rho-sized
    assert by_name["5"][1]["embedding_degree"] == 2                              # MOV
    c6, a6 = by_name["6"]
    assert a6["curve_order"] == c6["p"]                                          # anomalous
    assert by_name["7"][1]["order_of_P"].bit_length() == 256
    for name in "2346":
        assert by_name[name][1]["embedding_degree"] is None                      # no MOV shortcut


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
