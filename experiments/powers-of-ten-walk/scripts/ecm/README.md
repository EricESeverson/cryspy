# Elliptic curve method (run 10)

The code behind run 10 in the walk's README (night of Dec 14-15).

- `ecm_stage_one.py`: Lenstra's method, stage one, with ordinary points (x, y) on y^2 = x^3 + ax + b. A failed inverse while adding points is the factor.
- `ecm_montgomery.py`: the same stage one with only the x-coordinate (Montgomery curves, Suyama's parametrization). This version did the run.
- `test_ecm_montgomery.py`: checks the x-only steps against ordinary point addition, and that small factors come out. Run it from this folder: `python test_ecm_montgomery.py`.
- `run_ecm_trial.py`: the time-boxed driver. It read the open composites from Eric's local copy of the walk page, so it is here as the record of how the run went, not as something to rerun from the repo.

ECM was not taught in class. It is an experiment, not part of the library.
