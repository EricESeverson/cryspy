# Overnight: six pseudorandom generators, side by side

Written by Claude (Opus 5.5) from the overnight run of Dec 14 to 15, 2026, on one laptop.

The six generators in this branch's `cryspy/prng.py` (LCG, SHA-256 counter,
MT19937, LFSR, ChaCha20, Blum Blum Shub), each run from the same list of
seeds. For every seed and size the runner times generating the bits, then
counts ones, runs and adjacent pairs, for all bits and for the lowest bit of
each output.

**Start with [results.html](results.html)**: open it in a browser for pictures of everything below (speed, balance of 0s and 1s, neighbouring pairs, streaks, byte counts), with switches for the run size and for every bit versus the lowest bit of each output.

## Time to generate the bits

Median over the seeds where all six generators finished that size
(277 seeds at 2^28 bits, 278 at the smaller sizes).
Generation only, not the counting.

| generator | 2^18 bits | 2^22 bits | 2^26 bits | 2^28 bits |
|---|---:|---:|---:|---:|
| LCG | 0.00 s | 0.02 s | 0.33 s | 1.31 s |
| SHA-256 | 0.00 s | 0.04 s | 0.57 s | 2.28 s |
| MT19937 | 0.01 s | 0.10 s | 1.56 s | 6.23 s |
| LFSR (byte steps) | 0.01 s | 0.16 s | 2.66 s | 10.67 s |
| ChaCha20 | 0.06 s | 0.90 s | 14.54 s | 58.32 s |
| BBS | 0.06 s | 1.00 s | 16.13 s | 1 min 05 s |

The LFSR row uses a byte-at-a-time version of the same LFSR, added during
the night (`--fast-lfsr`); it gives identical bits. The bit-at-a-time
original took about 2.1 min for 2^28 bits.

## One thing the counts show

LCG, first seed, lowest bit of each of 8,192 outputs: exactly
4,096 ones, a perfect 50/50 split. Adjacent pairs
(00, 01, 10, 11): 0, 4,096, 4,095, 0. The lowest bit
flips every single time.

## Files

- `run_comparison.py`: the runner. From the repo root:
  `python experiments/prng-overnight-experiments/run_comparison.py . out.jsonl 2026-12-16T08:00 --seeds 2 --bit-powers 18 22`
- `results/prng-brandon-A2.jsonl.gz`, `results/prng-brandon-B2.jsonl.gz`:
  the overnight runs (gzip; `gzip.open(path, "rt")` reads them line by line).
- `results/prng-brandon-A.jsonl`, `results/prng-brandon-B.jsonl`: the
  first evening runs. `results/brandon-byte.jsonl`: the check that the byte
  LFSR matches the original.
