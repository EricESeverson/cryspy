# Speed-ups: the quadratic sieve and index calculus

Code: [`cryspy/speedups.py`](../../cryspy/speedups.py). The board versions in
`factoring.py` and `dlog.py` are unchanged. Each change is a keyword
argument, so it can be switched off and timed on its own (issues #44, #45,
#46).

| change | switch | idea from |
|---|---|---|
| square roots mod q by Tonelli-Shanks | `roots="tonelli"` (old: `"wheel"`) | #45 |
| add ln q along a whole stride at once (numpy) | `numpy=True` | profile: the ln q loop |
| also sieve by q^2, q^3, ... | `powers=True` | #45 |
| skip sieving primes below 30 | `small=30` | |
| the cut-off ln(x^2 - n) - slack ln B | `slack=2.0` | #45 |
| B = L(n)^c | `c=0.5` | #46 |
| several processes collect relations | `cores=10` | Work Queue, Dec 11 |
| relations saved, a stopped run resumes | `save="file.jsonl"` | Work Queue, Dec 11 |
| index calculus: quick smoothness test (P mod a, then squarings) | always on in `is_smooth_fast` | #44 |
| index calculus: y, y + 1, ... instead of random y | `step="multiply"` (old: `"random"`) | profile: `pow` was 2/3 of the time |

Always on in `factor_qs_fast`: an x that passes the sieve is only divided by
the primes the sieve says divide it, and the linear algebra mod 2 keeps each
row as one int and runs as relations arrive.

## First timings (Dec 12, Eric's laptop, 10 cores)

| problem | before | now |
|---|---|---|
| 35-digit semiprime | 31 s (board QS) | 1.2 s (1 core) |
| 40-digit semiprime | 33 s (board QS) | 1.8 s (1 core) |
| 50-digit semiprime | 19 min (board QS, overnight run) | 49 s (1 core), 7 s (10 cores) |
| 55-digit semiprime | about 2 h (board QS, one core, Dec 11) | 30 s (10 cores) |
| dlog mod next_prime(10^16) | 40 s (board) | 30 s (1 core), 3.7 s (10 cores), both with random y |
| dlog mod 10^20 + 39 | 2431 s (board, Dec 10) | 42 s (10 cores) |

## Scripts

- [`toggles.py`](toggles.py): each change switched off one at a time, the
  slack and c sweeps, board against fast. Writes `results-toggles.json`.
- [`run_bounty_fast.py`](run_bounty_fast.py): the open `factor` and
  `discrete log` problems of
  [`../powers-of-ten-walk/challenges.json`](../powers-of-ten-walk/challenges.json),
  cheapest first, with a time limit that doubles each round. Writes
  `results-fast.json` (and, with `--patch-dir`, the website's patch files).
  Sieve relations go to `relations/` (not committed: they get large).

## Not tried yet (would be new algorithms, not speed-ups)

- Sieving x below sqrt(n) too (needs -1 in the factor base).
- Many polynomials (MPQS), so the values stay small instead of growing
  with x - sqrt(n). This is the main reason the sieve still slows down.
- The large prime variation: keep x^2 - n = (smooth) * (one prime below
  B^2) and pair them up.
