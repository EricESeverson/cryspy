"""Unit 2 test figure (Eric, Dec 8): L(x) = exp(sqrt(ln x ln ln x)) near the years, L(2027) ~ 51.
One hole-punch letter page (plot in the top part). Claude Code (Opus 5.5). Label text is a placeholder.
Run: uv run --offline --with matplotlib python make_L_plot.py
"""
import math
from pathlib import Path
import matplotlib; matplotlib.use("pdf")
import matplotlib.pyplot as plt
L = lambda x: math.exp(math.sqrt(math.log(x) * math.log(math.log(x))))
plt.rcParams.update({"font.family": "serif", "mathtext.fontset": "cm", "font.size": 13})
fig = plt.figure(figsize=(8.5, 11))
ax = fig.add_axes([0.9 / 8.5 + 0.06, 0.48, 1 - 0.9 / 8.5 - 0.45 / 8.5 - 0.08, 0.42])
xs = [2.72 + i * 1.0 for i in range(3300)]
ax.plot(xs, [L(x) for x in xs], color="#c0392b", lw=2.4)
ax.set_xlim(0, 3300); ax.set_ylim(0, 65)
ax.set_xticks(range(0, 3301, 500)); ax.set_yticks(range(0, 61, 10))
ax.set_xticks(range(0, 3301, 100), minor=True); ax.set_yticks(range(0, 66, 2), minor=True)
ax.grid(True, which="minor", color="#eeeef4", lw=0.5)
ax.grid(True, color="#dddde8", lw=0.8)
ax.set_xlabel("$x$"); ax.set_ylabel("$L(x)$")
ax.set_title(r"$L(x) = e^{\sqrt{\ln x \,\ln \ln x}}$", fontsize=18, pad=10)
fig.text(0.9 / 8.5 + 0.06, 0.95, "Figure 9 (placeholder). The subexponential L function near the years.", fontsize=13)
out = Path(__file__).with_name("Unit 2 Test Figure 9 (L of x).pdf"); fig.savefig(out); print(out)
