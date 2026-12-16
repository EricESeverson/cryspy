<p align="center"><img src="assets/cryspy-logo.svg" alt="cryspy" width="400"></p>

<!-- Eric: your description of the library goes here. -->

## Using it in Colab

Run this cell. Running it again pulls the newest version.

```python
!git clone -q https://github.com/EricESeverson/cryspy.git /content/cryspy 2>/dev/null || git -C /content/cryspy pull -q
import sys
sys.path.insert(0, "/content/cryspy")
for name in [m for m in sys.modules if m == "cryspy" or m.startswith("cryspy.")]:
    del sys.modules[name]
import cryspy
print(cryspy.__version__)
```

### A fixed version

To install one version that will not change, for example in a notebook you want to keep working:

```python
!pip install -q git+https://github.com/EricESeverson/cryspy@v0.7.0
import cryspy as cp
```

## Examples

- [Factoring and discrete logs](examples/factoring-and-discrete-logs.ipynb): `cp.factor`, `cp.factorize`, `cp.dlog`, and index calculus in two steps. [Open in Colab](https://colab.research.google.com/github/EricESeverson/cryspy/blob/main/examples/factoring-and-discrete-logs.ipynb)

## Experiments

The class's longer experiments live on the [`project-8`](https://github.com/EricESeverson/cryspy/tree/project-8/experiments) branch, not in the library. That branch holds the Powers of Ten Walk (scripts, every run's results and the elliptic curve method run), the overnight profiling of every dlog and factoring method, and the speedup timing runs. Installing or importing cryspy does not include them.

