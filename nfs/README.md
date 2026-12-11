# nfs: a small number field sieve

A working number field sieve in about 800 lines of Python with docstrings (plus numpy), written
to be read and experimented with, not to be fast. It factors by both the
general method (GNFS, polynomial from the digits of n in base m) and the
special method (SNFS, a hand-picked polynomial for numbers like 10^e + k).

This folder is separate from the `cryspy` package: it is reference code for
the number field sieve project.

## Running it

From the repository root (in Colab: `%cd /content/cryspy` first):

```python
from nfs import factor, base_m, power_form

f, m = base_m(45113, 3, m=31)          # f = x^3 + 15x^2 + 29x + 8, f(31) = 45113
factor(45113, f, m, B=100, A=1000, chars=10, show_relations=10)
```

or `python -m nfs.examples briggs` (also `gnfs 30` and `walk`).

## The pieces, in the order they run

| file | step |
|---|---|
| `polynomials.py` | choosing f (`base_m`, `power_form`); arithmetic mod p and in Z[alpha] |
| `factor_bases.py` | rational primes, algebraic pairs (p, r), quadratic characters (q, s) |
| `sieve.py` | line sieve over (a, b): both a - bm and b^d f(a/b) must be smooth |
| `linear_algebra.py` | exponent vectors mod 2, Gaussian elimination for dependencies |
| `square_root.py` | rational root, algebraic root (finite field, then Newton lifting), gcd |
| `nfs.py` | `factor`, which runs them all and prints what happens |

## Parameters of `factor(n, f, m, ...)`

- `f` must be monic with f(m) = 0 mod n. n may be any divisor of f(m), so a
  cofactor of 10^e + k can use the polynomial for 10^e + k itself.
- `B`: factor base bound. `A`: a runs over [-A, A) on each line b.
- `chars`: number of quadratic character columns. `slack`: sieve threshold.

## Measured runs (one laptop core)

| n | method | f, m | B, A | time |
|---|---|---|---|---|
| 45113 | GNFS | x^3 + 15x^2 + 29x + 8, 31 | 100, 1000 | instant |
| 20-digit semiprime | GNFS | base m, degree 3 | 2000, 50000 | 0.2 s |
| 30-digit semiprime | GNFS | base m, degree 3 | 15000, 200000 | 1.7 s |
| 40-digit semiprime | GNFS | base m, degree 3 | 40000, 1000000 | 3.5 min |

## What `factor` does not do yet

These are gaps in the code as written, not bugs to hide:

- **It stops at the first split.** It tries the dependencies in order and
  returns the first g with 1 < g < n. A run usually produces dozens to
  thousands of dependencies, and each one splits the primes of n into a random
  "x = y" group and "x = -y" group. Combining the gcds from many dependencies
  would give the full factorization in one run. As written, the rest are
  thrown away.
- **It never checks whether a piece is prime.** If n has three or more large
  prime factors, g or n // g may still be composite.
- **It keeps no data.** The relations, the matrix and the dependencies are
  printed in summary and then discarded, so there is nothing to look at
  afterwards except the returned factor.
- **It needs a prime where f stays irreducible**, for the square root step.
  A polynomial like x^4 + 1 is reducible mod every prime, so `factor` stops
  with an error on it. Pick another degree (for 10^24 + 1 use degree 5,
  f = x^5 + 10).
- **Known speedups it leaves out:** large prime variations (keep relations
  with one prime just above B), free relations (primes p where f splits
  completely), a lattice sieve instead of the line sieve, sieving only with
  primes above a small cutoff, better polynomial selection than base m, and
  block Lanczos or structured Gaussian elimination for bigger matrices.

## The degree knob

For a number dividing 10^e + k, `power_form(10, e, k, d)` works for every
degree d: it picks m as a power of 10 so that f = x^d + c. `factor` never
chooses d itself; you pass it.

Small m means large d, and large m means small d. At one extreme
(m = 10, d = e) the algebraic values a^d + c b^d are enormous; at the other
(d = 2) the rational values a - bm are. Which d is best for a given number,
and how does the best d change as the numbers get bigger?

## Targets: the Powers of Ten Walk challenges

cryspy PR #48 adds `experiments/powers-of-ten-walk/challenges.json`: the
problems the class's other algorithms left open. Its factoring entries are
numbers n that divide some 10^e + k (the `from` field), still unsplit.

Every one has an SNFS polynomial: `power_form(10, e, k, d)` gives f and m with
f(m) a multiple of 10^e + k, so f(m) = 0 mod n too. There are two ways to call
`factor`:

- **The whole number,** n = 10^e + k. If a small prime factor is at most B,
  `factor` finds it while building the factor base and returns it before
  sieving. Otherwise the first split it returns may well be a factor that
  was already known.
- **The cofactor** listed in `challenges.json`, with the small factors
  already divided out. The polynomial is the same (it is set by 10^e + k);
  only the modulus changes.

The cost of SNFS is set by the size of 10^e + k, not by the size of the
cofactor; the quadratic sieve's cost is set by the cofactor. So the entries
with the fewest digits already divided out are where SNFS has the biggest
edge. Eight entries have no factor found at all.
