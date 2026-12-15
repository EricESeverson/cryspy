# Overnight: discrete log in GF(2^d)

Written by Claude (Opus 5.5) from the overnight run of Dec 14 to 15, 2026, on one laptop.

Each row is one field GF(2^d) built with this branch's `FiniteField`, a known
secret exponent, and two searches for it: baby-step giant-step and this
branch's `dlog_pohlig_hellman_iterative`. Every answer was checked by raising
the base to it. Times are the fastest verified solve; "no answer" gives the
longest attempt that ran out of time.

| d | baby-step giant-step | Pohlig-Hellman |
|---:|---|---|
| 8 | 0.00 s | 0.00 s |
| 12 | 0.00 s | 0.00 s |
| 16 | 0.00 s | 0.01 s |
| 17 | 0.00 s | 0.01 s |
| 19 | 0.01 s | 0.01 s |
| 20 | 0.02 s | 0.01 s |
| 24 | 0.10 s | 0.01 s |
| 28 | 0.65 s | 0.02 s |
| 31 | 0.97 s | 1.98 s |
| 32 | 4.28 s | 0.05 s |
| 34 | 7.82 s | 0.06 s |
| 36 | 16.90 s | 0.08 s |
| 38 | 1 min 27 s | 0.14 s |
| 40 | 3 min 13 s | 0.09 s |
| 44 | 1 h 03 min | 0.08 s |
| 48 | no answer in 10 min 00 s | 0.13 s |
| 56 | no answer in 10 min 00 s | 0.89 s |
| 64 | no answer in 10 min 00 s | 0.53 s |
| 80 | no answer in 10 min 00 s | 19.92 s |
| 96 | no answer in 8 h 10 min | 3.03 s |
| 100 | no answer in 10 min 00 s | 1.45 s |
| 104 | no answer in 10 min 00 s | 5.41 s |
| 108 | no answer in 10 min 00 s | 2.33 s |
| 112 | no answer in 10 min 00 s |  |
| 120 | no answer in 10 min 00 s | 23.56 s |
| 128 | no answer in 6 h 16 min |  |

Things to look at:

- **d = 44:** both methods solved the same target. Baby-step giant-step took
  63 min 24 s; Pohlig-Hellman took 0.08 s.
- **Bigger d is not always slower** for Pohlig-Hellman (compare 80 with 96
  and 100). `order_factors` in the result files is worth a look next to the
  times.
- Baby-step giant-step at d = 96 and d = 128 ran for hours with no answer.

## Agent-written versions (not this branch's code)

The rows below used code written by agents during the night: a
Pohlig-Hellman with field elements packed into Python integers
(`run_packed_ph.py`, `binary_index.py`), and a polynomial index calculus
(`run_binary_index.py`). They are here for comparison and are kept apart from
the table above.

| d | Pohlig-Hellman, packed rewrite | index calculus |
|---:|---|---|
| 31 | 0.03 s | 0.00 s |
| 61 |  | 0.01 s |
| 112 | 0.89 s |  |
| 128 | 1 min 17 s |  |

At d = 61, index calculus built its table in 18.13 s; after that each target
took about 0.1 s or less.

## Files

- `run_walk.py`: the overnight runner (`field` family). From the repo root:
  `python experiments/overnight-dec14-15/run_walk.py field . out.jsonl 2026-12-16T08:00 --parameters 8 12 16 20`
  (the date is when to stop).
- `run_packed_ph.py`, `binary_index.py`, `run_binary_index.py`: the
  agent-written versions.
- Raw results, one JSON line per attempt:

- `results/dlog-riley-A.jsonl`
- `results/dlog-riley-A2.jsonl`
- `results/dlog-riley-B.jsonl`
- `results/dlog-riley-B2.jsonl`
- `results/dlog-riley-C.jsonl`
- `results/dlog-riley-packed-check.jsonl`
- `results/riley-index.jsonl`
- `results/riley-packed.jsonl`
