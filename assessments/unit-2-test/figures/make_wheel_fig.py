"""Unit 2 test Figure 11 (Eric, Dec 8): a blank mod 11 Lehmer wheel (holes not yet filled in, for students),
and the square map y = x^2 mod 11 drawn in the style of the power-map figures (box, dots, count, value labels).
Run: uv run --offline --with matplotlib --with pymupdf python make_wheel_fig.py   Claude Code (Opus 5.5).
"""
import math
from collections import Counter
from pathlib import Path
import matplotlib; matplotlib.use("pdf")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle

M = 11
INK, DIM, LINE, DOT = "#1C1B2E", "#55546E", "#A6A4C0", "#2f3e9e"
plt.rcParams.update({"font.family": "serif", "mathtext.fontset": "cm", "font.size": 14})
fig = plt.figure(figsize=(8.5, 11))
L = 0.9 / 8.5
fig.text(L + 0.02, 0.955, "Figure 11. A blank Lehmer sieve wheel mod 11, and the square map mod 11.", fontsize=14, color=INK)

# wheel: tan disc, 11 hole positions as empty circles, residues labelled
ax = fig.add_axes([L + 0.12, 0.5, 0.62, 0.44]); ax.set_aspect("equal"); ax.axis("off")
ax.add_patch(Circle((0, 0), 1.0, facecolor="#d9b07a", edgecolor="#a07a48", lw=2))
for r in range(M):
    a = math.pi / 2 - 2 * math.pi * r / M
    x, y = 0.82 * math.cos(a), 0.82 * math.sin(a)
    ax.add_patch(Circle((x, y), 0.075, facecolor="white", edgecolor="#5a4026", lw=1.8))
    ax.text(1.12 * math.cos(a), 1.12 * math.sin(a), str(r), ha="center", va="center", fontsize=20, color=INK, fontweight="bold")
ax.plot([0], [0], "o", color="#5a4026", ms=4)
ax.text(0, -1.32, r"$x$ mod 11", ha="center", fontsize=17, color=INK)
ax.set_xlim(-1.3, 1.3); ax.set_ylim(-1.42, 1.3)

# square map y = x^2 mod 11, power-map style
ys = [x * x % M for x in range(M)]
cnt = Counter(ys)
bx = fig.add_axes([L + 0.13, 0.07, 0.46, 0.46 * 8.5 / 11])
bx.scatter(range(M), ys, s=60, color=DOT, zorder=3)
bx.set_xlim(-0.6, M - 0.4); bx.set_ylim(-0.6, M - 0.4)
bx.set_xticks(range(M)); bx.set_yticks(range(M)); bx.tick_params(labelsize=13, colors=DIM)
for s in bx.spines.values(): s.set_color(LINE); s.set_linewidth(2)
bx.grid(True, color="#ececf4", lw=0.8, zorder=0)
bx.set_title(r"$y = x^{2}$ mod 11", loc="left", fontsize=18, color=INK)
bx.text(1.0, 1.02, f"{len(cnt)} of 11 hit", transform=bx.transAxes, ha="right", va="bottom", fontsize=15, color=DIM)
for v, m in sorted(cnt.items()):   # value labels on the right side, as in the power maps
    bx.text(M - 0.4 + 0.25, v, f"{v}", va="center", fontsize=13, color=INK, clip_on=False)
    bx.text(M - 0.4 + 0.95, v, f"×{m}", va="center", fontsize=11, color=DIM, clip_on=False)
bx.set_xlabel("$x$", fontsize=15); bx.set_ylabel("$y$", fontsize=15)

out = Path(__file__).with_name("Unit 2 Test Figure 11 (mod 11 wheel and square map).pdf")
fig.savefig(out); print(out)
