# Powers of Ten Walk

**See it: <https://eric-severson.netlify.app/cryptography/powers-of-ten-walk/>**
(the bounty board and the hardest-solved list are buttons at the top).

For each d, walk from 10^d up to the next prime p:

- factor every number on the way, with a time limit per number;
- take g, the smallest generator mod p, and solve g^x = 67 mod p.

Whatever cryspy could not finish in time is still open. The open problems are
in [`challenges.json`](challenges.json), smallest first.

## The open problems

Each entry in `challenges.json` is one of three kinds:

| kind | what to find | how to check it |
|---|---|---|
| `factor` | a nontrivial factor of `n` | `n % f == 0` and `1 < f < n` |
| `discrete log` | x with g^x = 67 mod p | `pow(g, x, p) == 67` |
| `prove prime` | the factorization of p - 1, then a primality certificate for p | p - 1 is one of the open `factor` entries |

`from` says where each one came up, for example `10^38 + 41` or
`next prime after 10^24`. The numbers came from the runs below; anything
solved since is not reflected here until this file is updated.

## The runs

1. **cryspy v0.6.0** (Dec 10, one laptop): every d from 1 to 61 except 52, 57
   and 58 (those walks did not finish). 30 seconds per number, factoring with
   `factorize` (trial division, then rho). Results:
   [`results-v0.6.0.json`](results-v0.6.0.json).
2. **After PR #47** (Dec 10): only what run 1 left open. Each open composite
   got p - 1, then rho, then the quadratic sieve, 180 seconds in all; each
   prime got Pohlig-Hellman, rho and index calculus, 30 seconds each.
   Results: [`results-after-pr47.json`](results-after-pr47.json).
3. **No time limit** (Dec 10), two problems, every method at once:
   - g^x = 67 mod 10^20 + 39 (g = 3): Pohlig-Hellman, 212 s,
     x = 56253318794669152706.
   - 10^38 + 28 = 2^2 * 2634269730829699873 * 9490296193824427559:
     p - 1 (bound 10^7), 12.9 s; the quadratic sieve took 268 s.

Both results files have one entry per d with a row per number (`k` for
10^d + k): `factors` as `[prime, exponent]` pairs, `unresolved` for parts not
yet split, `seconds` and `method`, `cracked` when run 2 or 3 finished it, and
for the prime, `g`, `x` and `race` (seconds per dlog function, `"gave up"`,
or `null` when skipped at that size).

## Scripts

In [`scripts/`](scripts): `run_local.py` (run 1), `run_bounty.py` (run 2),
`stubborn_dlog.py` and `stubborn_factor.py` (run 3). They were run from the
course's own folders and write the website's data files, so their input and
output paths need changing to run them here.
