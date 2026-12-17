# Unit 1 test: Cipher Functions

| File | What it is |
|---|---|
| [Unit 1 Test Questions.pdf](Unit%201%20Test%20Questions.pdf) | the questions |
| [Unit 1 Test Figures.pdf](Unit%201%20Test%20Figures.pdf) | the figures handout the questions refer to |
| [Unit 1 Test Solutions (Claude).ipynb](Unit%201%20Test%20Solutions%20(Claude).ipynb) | worked solutions, with code ([open in Colab](https://colab.research.google.com/github/EricESeverson/cryspy/blob/main/assessments/unit-1-test/Unit%201%20Test%20Solutions%20(Claude).ipynb)) |
| [figures/](figures/) | the code behind the figures |

The test's data (the toy English source and the three ciphertexts) ships with the library as `cryspy.unit1_test`:

```python
from cryspy import unit1_test as u1
text = u1.toy_source()
```

## Redrawing the figures

- [`figures/Unit 1 Test Figures.ipynb`](figures/) runs every code figure (the ones that show code and its output) from `cryspy.unit1_test`.
- `figures/make_figures.py` redraws the plotted figures (histograms, vectors, the key-length sweep, the lattice, the known points, the schoolbook squarings) into `figures/out/`: `python make_figures.py` from that folder, with cryspy and matplotlib installed. `test_data.py` holds every number the figures use; `fig_lib.py` draws them.
- The LZ77 sheets, the primitive root clock, and the conversion and times tables were drawn in the course's interactive pages and are not redrawn here.
