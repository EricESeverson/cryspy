# Overnight: elliptic curve discrete logs and point orders

Written by Claude (Opus 5.5) from the overnight run of Dec 14 to 15, 2026, on one laptop.

Each step d uses a prime p near 10^d, a curve over F_p, a base point built
with this branch's `EllipticPoint`, and a known secret multiple. Every answer
was checked by multiplying the base point by it.

## Discrete log

Baby-step giant-step uses this branch's point arithmetic directly.
Pohlig-Hellman first needs the order of the base point (next section); the
times here are the log search alone, after the order was known. The
Pohlig-Hellman runner (`run_curve_ph.py`, `curve_batches.py`) was written by
agents during the night, using this branch's `factorize`.

| d | baby-step giant-step | Pohlig-Hellman (log search only) |
|---:|---|---|
| 3 | 0.00 s |  |
| 4 | 0.00 s |  |
| 5 | 0.00 s |  |
| 6 | 0.01 s |  |
| 7 | 0.02 s |  |
| 8 | 0.06 s | 0.00 s |
| 9 | 0.19 s |  |
| 10 | 1.42 s |  |
| 11 | 2.04 s |  |
| 12 | 23.65 s |  |
| 13 | 3 min 16 s | 0.02 s |
| 14 | no answer in 10 min 00 s | 0.05 s |
| 15 | no answer in 10 min 00 s | 0.04 s |
| 16 | no answer in 1 min 00 s | 3.02 s |
| 17 | no answer in 1 min 00 s | 0.08 s |
| 18 | no answer in 1 min 00 s | 0.13 s |
| 19 |  | 0.05 s |
| 20 |  | 0.81 s |
| 21 |  | 0.42 s |
| 22 |  | 0.61 s |
| 23 |  | no answer in 15 min 00 s |
| 24 |  | 3.96 s |
| 25 |  | 3 min 08 s |
| 26 |  | 2.77 s |
| 27 |  | no answer in 5 h 45 min |
| 28 |  | no answer in 40 min 00 s |
| 29 |  | no answer in 40 min 00 s |

- d = 25: the log took 3 min 08 s after a 19 s order calculation.
- d = 27: no answer. The longest attempt ran 5 h 45 min. One 40-minute
  attempt spent 11 min 51 s of it finding the order.

## Point order

How long it took to find the order of the base point.

| d | point order found in |
|---:|---|
| 8 | 0.01 s |
| 12 | 0.03 s |
| 13 | 0.04 s |
| 16 | 0.35 s |
| 18 | 1.40 s |
| 20 | 4.16 s |
| 22 | 37.32 s |
| 24 | 2 min 29 s |
| 25 | 19.14 s |
| 26 | 3 min 27 s |
| 27 | 12 min 51 s |
| 28 | 15 min 54 s |
| 29 | not found in 40 min 00 s |
| 30 | not found in 40 min 00 s |
| 31 | not found in 40 min 00 s |
| 32 | not found in 40 min 00 s |
| 34 | not found in 40 min 00 s |
| 36 | not found in 40 min 00 s |
| 38 | not found in 40 min 00 s |

## Same prime, different curves

All with p = 10^27 + 103 and the same secret exponent, on six curves picked
(not at random) so their point orders factor differently. Every point order
is within 0.00000000001% of 10^27. Times are the log search after the order
was known.

| largest prime factor of the point order | log search |
|---:|---|
| 2,332,739,587 | 0.17 s |
| 153,247,765,717 | 0.95 s |
| 342,720,276,991 | 2.80 s |
| 1,956,412,718,831 | 6.84 s |
| 5,177,082,327,719 | 20.37 s |
| 162,635,354,840,503 | 8 min 34 s |

The original walk curve at this prime, whose point order has largest prime
factor 105,719,420,657,580,550,614,659, was not solved overnight.

## Files

- `run_walk.py` (`curve` family): baby-step giant-step ladder. From the repo
  root: `python experiments/overnight-dec14-15/run_walk.py curve . out.jsonl 2026-12-16T08:00 --parameters 6 8 10`
- `run_curve_orders.py`: the point-order ladder.
- `run_curve_ph.py`, `curve_batches.py`, `same_prime_curves.py`: the
  Pohlig-Hellman runs and the same-prime comparison.
- Raw results, one JSON line per attempt:

- `results/curve-batch.jsonl`
- `results/curve-ph.jsonl`
- `results/dlog-jayden-cont.jsonl`
- `results/dlog-jayden-dec14-course.jsonl`
- `results/dlog-jayden-grind.jsonl`
- `results/dlog-jayden-grind27.jsonl`
- `results/dlog-jayden-ph.jsonl`
- `results/dlog-jayden-ph2.jsonl`
- `results/dlog-jayden-ph3.jsonl`
- `results/dlog-jayden-ph4.jsonl`
- `results/ec-orders-jayden-batch.jsonl`
- `results/ec-orders-jayden-batch2.jsonl`
- `results/ec-orders-jayden-cont.jsonl`
- `results/ec-orders-jayden-grind.jsonl`
- `results/ec-orders-jayden-worker0.jsonl`
- `results/jayden-same-prime-long.jsonl`
- `results/jayden-same-prime.jsonl`
