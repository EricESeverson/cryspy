# Powers of Ten Walk

**See it: <https://eric-severson.netlify.app/cryptography/powers-of-ten-walk/>**
(the bounty board and the hardest-solved list are buttons at the top).

For each d, walk from 10^d up to the next prime p:

- factor every number on the way, with a time limit per number;
- take g, the smallest generator mod p, and solve g^x = 67 mod p.

Whatever cryspy could not finish is still open. The open problems are in
[`challenges.json`](challenges.json), smallest first: only what cryspy really
tried and could not finish, after every run below (as of Dec 15, rebuilt
through run 10: 19 factor, 29 discrete log, 7 prove prime).

## The open problems

Each entry in `challenges.json` is one of three kinds:

| kind | what to find | how to check it |
|---|---|---|
| `factor` | a nontrivial factor of `n` | `n % f == 0` and `1 < f < n` |
| `discrete log` | x with g^x = 67 mod p | `pow(g, x, p) == 67` |
| `prove prime` | the factorization of p - 1, then a primality certificate for p | p - 1 is one of the open `factor` entries |

`from` says where each one came up, for example `10^38 + 41` or
`next prime after 10^24`. Anything solved after the last run below is not
reflected until the file is rebuilt with `scripts/build_challenges.py`.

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
4. **No time limit, overnight** (Dec 10-11, stopped 7:22 AM): every composite
   still open after run 2, one core each, p - 1 and then the quadratic sieve.
   All but 15 of the walk numbers are now fully factored (biggest: 55 digits, about 2 hours of
   quadratic sieve on one core). Six sieves were stopped partway; their entry
   says how long they ran. Results: [`results-stubborn.json`](results-stubborn.json),
   one entry per attack (runs 3 and 4).
5. **Next prime to 10^100** (Dec 10-11): for d = 1 to 100, the next prime p
   after 10^d (Miller-Rabin), then p - 1 attacked with p - 1, rho and the
   quadratic sieve, 600 seconds each. p - 1 is fully factored for 77 of the
   100. Walk numbers past 10^61 got only trial division (`"untried": true`)
   and are not counted as open problems. Results:
   [`results-next-prime.json`](results-next-prime.json).

6. **Index calculus, night of Dec 12** (10 cores, 20-30 min cap per prime,
   d = 24 to 49): only d = 24 finished, g^x = 67 mod 10^24 + 7 (g = 5),
   x = 216709615742816391351427, 529 s.
7. **Factor-base tables** (Dec 12-14, index calculus with a sieve, up to 10
   cores): for every d from 2 to 50, the next prime p, its generator g, the
   bound, and the discrete log of every prime in the factor base. d = 50 has
   4200 primes up to 39971 and took 52 minutes. One file per d in
   [`results-index-calculus-tables/`](results-index-calculus-tables).
8. **Trial division and rho on every untried number** (Dec 13): all 8649 walk
   numbers that run 5 marked `"untried"`. 3502 are now fully factored; for
   the other 5147 the leftover composite (`remaining`) is still open, and
   `bound` says what is known about it. One JSON object per line:
   [`results-untried.jsonl`](results-untried.jsonl).
9. **p - 1 climb and SNFS overnight** (Dec 13-14): the special number field
   sieve on p - 1 for next primes from d = 72 to 100. 14 split (3 of them
   finished by the quadratic sieve), 8 starved (d = 87, 91, 92, 95, 96, 98,
   99, 100). Plus one p - 1 split at d = 64. Factors are Miller-Rabin
   probable primes, not certified.
   [`results-snfs-overnight.jsonl`](results-snfs-overnight.jsonl),
   [`results-p-minus-1.jsonl`](results-p-minus-1.jsonl).
10. **Elliptic curve method, overnight** (Dec 14-15, two cores, about 8.7
    hours): our own stage-one Montgomery ECM on the composite cofactors run 8
    left open, the large-d walk numbers from d = 52 to 100, with the bound B1
    escalated 40000, 80000, 160000, 320000. It split 1891 distinct cofactors;
    1151 walk positions came out fully factored and 907 kept a smaller
    composite (`rest`), still open. In `challenges.json` this closed four
    tracked problems, among them the p - 1 of the next prime after 10^96,
    which the SNFS run (run 9) had starved on. Factors are Miller-Rabin
    probable primes, not certified. Results:
    [`results-ecm.json`](results-ecm.json). Code: [`scripts/ecm/`](scripts/ecm/).

`challenges.json` was rebuilt on Dec 15 with runs 6-10 folded in, so it
reflects every run above.

The walk results files (runs 1, 2 and 5) have one entry per d with a row per number (`k` for
10^d + k): `factors` as `[prime, exponent]` pairs, `unresolved` for parts not
yet split, `seconds` and `method`, `cracked` when run 2 or 3 finished it, and
for the prime, `g`, `x` and `race` (seconds per dlog function, `"gave up"`,
or `null` when skipped at that size).

## Scripts

In [`scripts/`](scripts): `run_local.py` (run 1), `run_bounty.py` (run 2),
`stubborn_dlog.py` and `stubborn_factor.py` (runs 3 and 4),
`run_next_prime.py` (run 5), and `build_challenges.py`, which rebuilds
`challenges.json` from all of them. They were run from the
course's own folders and write the website's data files, so their input and
output paths need changing to run them here.
