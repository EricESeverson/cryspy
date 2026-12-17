"""Unit 2 test figure (Eric, Dec 8): y = x^k mod 2033 for k = 2, 3, 4, 5, 6, 4!, 5!, 6!, 7!.

Nine square scatter plots on one hole-punch-ready letter page (wide left margin).
Run:  uv run --offline --with matplotlib python make_power_maps.py
Writes "Unit 2 Test Figure 7 (power maps mod 2033).pdf" next to this file.
Claude Code (Opus 5.5), Dec 8 2026. Figure label text is a placeholder for Eric.
"""
from math import factorial
from pathlib import Path

import matplotlib
matplotlib.use("pdf")
import matplotlib.pyplot as plt

import sys
SETS = {   # N: (figure number, exponents); k! entries written as "k!"
    2033: (7, ["2", "3", "4", "5", "6", "4!", "5!", "6!", "7!"]),
    2047: (8, ["2", "3", "4", "5", "6", "8!", "9!", "10!", "11!"]),
}

plt.rcParams.update({"font.family": "serif", "mathtext.fontset": "cm", "font.size": 11})
# letter page: 0.9 in left (hole punch), 0.45 in elsewhere
L, R, T, B = 0.9 / 8.5, 1 - 0.45 / 8.5, 1 - 0.75 / 11, 0.9 / 11
gap_x, gap_y = 0.035, 0.045
w = (R - L - 2 * gap_x) / 3
h = w * 8.5 / 11                     # square panels
top = T - 0.03
for N in [int(a) for a in sys.argv[1:]] or list(SETS):
  FIGN, LABS = SETS[N]
  KS = [(factorial(int(l[:-1])) if l.endswith("!") else int(l), l) for l in LABS]
  OUT = Path(__file__).with_name(f"Unit 2 Test Figure {FIGN} (power maps mod {N}).pdf")
  fig = plt.figure(figsize=(8.5, 11))
  xs = list(range(N))
  for i, (k, lab) in enumerate(KS):
      r, c = divmod(i, 3)
      ax = fig.add_axes([L + c * (w + gap_x), top - (r + 1) * h - r * gap_y, w, h])
      ys = [pow(x, k, N) for x in xs]
      ax.scatter(xs, ys, s=1.1, c="#1f2a80", linewidths=0, rasterized=False)
      ax.set_xlim(0, N); ax.set_ylim(0, N); ax.set_aspect("equal")
      ax.set_xticks([0, 1000, 2000]); ax.set_yticks([0, 1000, 2000])
      ax.tick_params(labelsize=9, length=3)
      title = f"$y = x^{{{lab}}}$" if lab.isdigit() or k > 10**4 else f"$y = x^{{{lab}}} = x^{{{k}}}$"
      ax.set_title(title + f" mod {N}", fontsize=12, pad=4)
  fig.text(L, T + 0.02, f"Figure {FIGN} (placeholder).  $y = x^k$ mod {N} for $x = 0, 1, \\ldots, {N - 1}$.", fontsize=13)
  fig.savefig(OUT)
  print(OUT)
