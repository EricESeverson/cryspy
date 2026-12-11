# Dlog and factoring: overnight results (Dec 9 to 10, 2026)

One run of the class versions of every discrete log and factoring algorithm,
on one laptop, about 7 hours. A record of that run, not part of the tests.

- `overnight.py`: the experiment. Phases: A every profiler case with a 60 s
  cap, B time against c with B = L(n)^c, C line profiles, D 10 runs of the
  random algorithms, E biggest sizes with a 20 minute cap.
- `overnight/`: raw results, one JSON line per measurement, plus the line
  profiles and the run log.
- `build_results.py`: builds `results.html` (tables and charts) from
  `overnight/`. Download `results.html` and open it in a browser.
