# Overnight: recovering GGH messages with LLL and Babai

Written by Claude (Opus 5.5) from the overnight run of Dec 14 to 15, 2026, on one laptop.

For each dimension: make GGH keys, encrypt 12 random messages per key, reduce
the public basis with LLL, then decode each ciphertext with Babai's nearest
plane. "Public basis" counts messages recovered that way. "Private basis"
decodes the same ciphertexts with the private key, as a check that each
message could be recovered at all.

The runner (`run_recovery.py`) carries its own key generation, LLL and
Babai, written by agents; it does not import this branch's code. Two LLLs
were used:

- **fraction**: exact LLL with Python `Fraction`s.
- **integer**: an exact all-integer LLL (`integer_lll.py`), added during the
  night. It reaches the same kind of reduced basis much faster, which is why
  the times drop sharply where the runs switched to it.

| LLL | dimension | keys tried | keys reduced | messages recovered (public basis) | messages recovered (private basis) | median reduction time | timed out |
|---|---:|---:|---:|---:|---:|---|---|
| fraction | 2 | 4 | 4 | 48 / 48 | 48 / 48 | 0.00 s |  |
| fraction | 4 | 4 | 4 | 48 / 48 | 48 / 48 | 0.00 s |  |
| fraction | 8 | 4 | 4 | 48 / 48 | 48 / 48 | 0.04 s |  |
| fraction | 16 | 4 | 4 | 48 / 48 | 48 / 48 | 1.60 s |  |
| fraction | 32 | 4 | 4 | 48 / 48 | 48 / 48 | 57.64 s |  |
| fraction | 40 | 4 | 4 | 48 / 48 | 48 / 48 | 2 min 59 s |  |
| fraction | 48 | 4 | 3 | 36 / 36 | 36 / 36 | 7 min 47 s | 1 (longest 3 min 00 s) |
| fraction | 56 | 1 | 0 | 0 / 0 | 0 / 0 |  | 1 (longest 3 min 00 s) |
| fraction | 64 | 5 | 0 | 0 / 0 | 0 / 0 |  | 5 (longest 3 min 00 s) |
| integer | 32 | 1 | 1 | 12 / 12 | 12 / 12 | 0.43 s |  |
| integer | 48 | 1 | 1 | 12 / 12 | 12 / 12 | 2.93 s |  |
| integer | 56 | 1 | 1 | 12 / 12 | 12 / 12 | 5.65 s |  |
| integer | 64 | 5 | 5 | 60 / 60 | 60 / 60 | 10.26 s |  |
| integer | 72 | 4 | 4 | 48 / 48 | 48 / 48 | 18.26 s |  |
| integer | 80 | 5 | 5 | 60 / 60 | 60 / 60 | 29.80 s |  |
| integer | 88 | 4 | 4 | 48 / 48 | 48 / 48 | 50.98 s |  |
| integer | 96 | 17 | 17 | 192 / 204 | 204 / 204 | 1 min 11 s |  |
| integer | 104 | 20 | 20 | 214 / 240 | 240 / 240 | 1 min 42 s |  |
| integer | 112 | 21 | 21 | 167 / 252 | 252 / 252 | 2 min 19 s |  |
| integer | 120 | 20 | 20 | 72 / 240 | 240 / 240 | 3 min 14 s |  |
| integer | 128 | 21 | 21 | 25 / 252 | 252 / 252 | 4 min 23 s |  |
| integer | 136 | 18 | 18 | 6 / 216 | 216 / 216 | 5 min 43 s |  |
| integer | 144 | 10 | 10 | 0 / 120 | 120 / 120 | 7 min 26 s |  |
| integer | 160 | 2 | 2 | 0 / 24 | 24 / 24 | 11 min 59 s |  |
| integer | 176 | 2 | 2 | 0 / 24 | 24 / 24 | 18 min 02 s |  |
| integer | 192 | 3 | 1 | 0 / 4 | 4 / 4 | 25 min 01 s | 2 (longest 30 min 00 s) |
| integer | 224 | 1 | 1 | 0 / 4 | 4 / 4 | 52 min 06 s |  |
| integer | 256 | 1 | 1 | 0 / 4 | 4 / 4 | 1 h 22 min |  |

Things to look at:

- With the integer LLL, every message is recovered through dimension 88.
  From 96 on, recovery from the public basis falls off (192 of 204 at 96,
  25 of 252 at 128, none from 144 up), while the private key still decodes
  every one.
- The largest reduction: dimension 256 in 1 h 22 min.

## Files

- `run_recovery.py`: the runner. From the repo root:
  `python experiments/overnight-dec14-15/run_recovery.py out.jsonl 2026-12-16T08:00 --dimensions 8 16 --integer-lll`
- `integer_lll.py`: the integer LLL. `check_recovery.py`: a spot check.
- Raw results, one JSON line per key:

- `results/ggh-eliz-breadth.jsonl`
- `results/ggh-eliz-breadth2.jsonl`
- `results/ggh-eliz-breadth3.jsonl`
- `results/ggh-eliz-breadth4.jsonl`
- `results/ggh-eliz-climb.jsonl`
- `results/ggh-eliz-climb2.jsonl`
- `results/ggh-eliz-climb3.jsonl`
- `results/ggh-eliz-grind2.jsonl`
- `results/ggh-eliz-highdim.jsonl`
- `results/ggh-elizabeth-worker0.jsonl`
- `results/ggh-fast.jsonl`
