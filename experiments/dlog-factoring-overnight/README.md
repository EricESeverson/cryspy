# Dlog and factoring: how far do the class algorithms get?

One overnight run (Dec 9 to 10, 2026, about 7 hours on one laptop) of every
discrete log and factoring algorithm from Unit 2, as written in class. Every
size is in bits.

**Start with [biggest.md](biggest.md)** (the biggest input each algorithm
solved, and how long it took) and [line_profiles.md](line_profiles.md).

Also here:

- [results.ipynb](results.ipynb): reads the saved results and draws the
  charts in `charts/`.
- [line_profiles.md](line_profiles.md): every line profile. Each algorithm on
  a big input it solves and on one where it gives out, then the mid-size
  overnight ones.
- `overnight.py`: the overnight experiment. Phases: A every profiler case
  with a 60 s cap, B time against $c$ with $B = L(n)^c$, C mid-size line
  profiles, D 10 runs of the random algorithms, E biggest sizes with a
  20 minute cap.
- `big_profiles.py`: the big-input line profiles (Dec 10).
- `overnight/`: raw results, one JSON line per measurement, plus every line
  profile and the run log.
- `sizes.py`: the size in bits of every input in the runs.
- `make_pages.py`: writes `line_profiles.md` and `biggest.md`.
- `charts/`: the notebook's charts as images, for the pull request.
