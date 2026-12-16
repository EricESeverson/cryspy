# Unit 2 test: Public-Key Cryptography

| File | What it is |
|---|---|
| [Unit 2 Test Questions.pdf](Unit%202%20Test%20Questions.pdf) | the questions |
| [Unit 2 Test Figures.pdf](Unit%202%20Test%20Figures.pdf) | the figures handout (16 pages) |
| [Unit 2 Test Solutions (Claude).ipynb](Unit%202%20Test%20Solutions%20(Claude).ipynb) | worked solutions, with code ([open in Colab](https://colab.research.google.com/github/EricESeverson/cryspy/blob/main/assessments/unit-2-test/Unit%202%20Test%20Solutions%20(Claude).ipynb)) |
| [figures/](figures/) | the code behind the figures |

The handout given in class printed the four year-diagram pages (Figures 1 to 4) as deep-zoom vector pages, 66 MB in all. Here those four pages are ordinary images, and each links to the interactive version on the course website, which zooms without limit: [year wall](https://eric-severson.netlify.app/cryptography/year-wall/) and [log stacks](https://eric-severson.netlify.app/cryptography/log-stacks/).

The numbers behind every figure are in the library as `cryspy.unit2_test`:

```python
from cryspy import unit2_test as u2
u2.factor_diagrams()[2033]     # {19: 1, 107: 1}
u2.smooth_rows()               # Figure 10
```

## Redrawing the figures

Each script writes its figure as a PDF next to itself. Run from the `figures/` folder with matplotlib installed:

| Script | Figure |
|---|---|
| `make_log_stacks_fig.py` | 5: log stacks, primes up to 50 (also needs pymupdf) |
| `make_power_maps.py` | 7 and 8: $y = x^k$ mod 2033 and mod 2047 |
| `make_L_plot.py` | 9: the $L$ function near the years |
| `make_wheel_fig.py` | 11: the mod 11 Lehmer wheel and the square map mod 11 |

The year diagrams (Figures 1 to 4 and 6), the fast power chains and the smooth rows (Figure 10) were drawn in the course's interactive pages; see [visualizers/](../../visualizers/).
