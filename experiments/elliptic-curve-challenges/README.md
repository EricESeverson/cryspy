# Elliptic curve challenges

Request 7 in `claude-requests.md`: curves that each fail one check on the
list below, and one that passes them all. Every challenge in
`challenges.json` gives a curve Y^2 = X^3 + aX + b mod p, a point P and a
point Q = kP. Find k.

`answers.json` has k, #E, the order of P, and why each curve is weak. Don't
open it if you want to solve them.

| # | Check it fails | Size |
|---|---|---|
| 1 | Nonsingularity: Y^2 = X^3 has a cusp, so it is not an elliptic curve | p 128 bits |
| 2 | Pohlig–Hellman: #E has only prime factors below 2^20 | p 96 bits |
| 3 | Base point order: #E has a large prime factor, but P has small order | p 96 bits |
| 4 | Pollard rho: #E is prime, but only 44 bits | p 44 bits |
| 5 | MOV attack: supersingular, embedding degree 2 | p 49 bits |
| 6 | Special curves: anomalous, #E = p (Smart's attack) | p 128 bits |
| 7 | none: secp256k1, the Bitcoin curve, prime order of 256 bits | p 256 bits |

The "Group order" row of the list is not a separate challenge: #E is not
given anywhere in `challenges.json`, so computing it is the first step of
challenges 2 to 6.

Challenge 5 is small enough that Pollard rho on the curve also works (about
2^23 steps). The point of it is the move into F_(p^2).

Rebuild with `python3 experiments/elliptic-curve-challenges/make_challenges.py`
(about 5 seconds, same seed, same challenges). Check with
`python3 tests/test_ec_challenges.py`.

How the orders are found without a point-counting algorithm: curves 2 to 7
are Y^2 = X^3 + b. For p = 1 mod 3, write 4p = t^2 + 3v^2 (Cornacchia);
then #E = p + 1 - T for one of six traces T = ±t, ±(t ± 3v)/2, and checking
N * R = O for random points R picks out which. For p = 2 mod 3 the curve is
supersingular and #E = p + 1.
