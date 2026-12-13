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

## Index calculus relation modes

Use the same solver with `relations="random"` for full-size powers,
`relations="halves"` for Euclidean fractions with half-size terms, or
`relations="sieve"` for the NumPy linear sieve. All three accept `cores=`.
The sieve eliminates auxiliary logarithms using a signed spanning forest.
Odd cycles are combined without dividing by two, so the same equations
apply to the power-of-two part of the group order. The prime columns alone
go to `EquationsMod`.

```python
from cryspy.speedups import dlog_index_calculus_fast

x = dlog_index_calculus_fast(
    3, 67, 10**20 + 39, relations="sieve", cores=10,
    save="walk-relations.sqlite", log=print, time_limit=1800,
)
```

Repeat the call with the same checkpoint to resume. Change `cores` freely.
For a different factor base or sieve range, use a separate checkpoint.
The completed table goes beside the checkpoint as
`walk-relations.sqlite.table.json` and can be passed to `dlog_from_table`
after loading it with `json.load`.

Run the tuning sweep and comparison from the repository root:

```sh
python -B experiments/speedups/benchmark_index_calculus.py --sweep
```

The benchmark runs one trial at a time and reports the median and range of
verified timings. It saves trial logs under `trials/` and every completed
log table under `tables/`. Repeating the same command reuses completed
trials. Use `--output` for an independent run.

Try the modes on open Walk dlogs through the existing bounty runner:

```sh
PYTHONPATH=. python -B experiments/speedups/run_bounty_fast.py --only dlog \
    --dlog-relations sieve --dlog-sieve-size 16384 \
    --min-digits 30 --max-digits 32 --cores 1 --rounds 1 --limit 180
```

The bounty runner keeps a separate checkpoint for each collector and bound.

## Index calculus timings (Dec 13)

Median seconds for verified answers across three trials per configuration on the same 10-core Mac. The full ranges and parameter sweeps are in [the results notebook](index-calculus-results.ipynb) and [the JSON results](results-index-calculus.json).

| Exponent | Cores | Random | Halves | Linear sieve |
|---:|---:|---:|---:|---:|
| 16 | 1 | 11.24 | 0.44 | 0.11 |
| 16 | 10 | 2.21 | 0.35 | 0.18 |
| 18 | 1 | 47.78 | 1.63 | 0.24 |
| 18 | 10 | 9.27 | 0.74 | 0.24 |
| 20 | 1 | 148.79 | 3.36 | 0.46 |
| 20 | 10 | 30.12 | 1.23 | 0.42 |

The sieve also solved the two previously open moduli at exponents 25 and 28 in 3.37 s and 11.97 s on one core. The command above starts at the next open exponents, 29 and 31. A finite sieve can exhaust its rows; try a larger width for a target that is still gaining pivots. Screen the size of the dense solver before trying the largest moduli in the manifest. The saved runs and tables record the two newly verified answers.
