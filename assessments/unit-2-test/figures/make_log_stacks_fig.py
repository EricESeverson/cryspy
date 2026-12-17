"""Unit 2 test Figure 5 (Eric, Dec 8): log stacks, primes only up to 31, as a static print figure.

Bars of height ln p (log-stacks colours), each labelled with ln p to 3 figures; the dashed ln x curve passes through the
centre of each bar top (a dot marks the touch point); every prime labelled under its bar in its colour; horizontal lines
at heights 1, 2, 3 meet the curve and drop to the x axis at e, e^2, e^3 (left unlabelled, Eric: implicit).
Landscape plot placed turned on a hole-punch letter page. Claude Code (Opus 5.5). Label text is a placeholder.
Run: uv run --offline --with matplotlib --with pymupdf python make_log_stacks_fig.py
"""
import math
from pathlib import Path
import matplotlib; matplotlib.use("pdf")
import matplotlib.pyplot as plt
import pymupdf

HERE = Path(__file__).parent
COL = {2: '#2b62d9', 3: '#1f9a55', 5: '#e0353a', 7: '#7b3fbf', 11: '#f08a24', 13: '#00897b', 17: '#c2185b',
       19: '#6d4c41', 23: '#5fae8f', 29: '#a678b8', 31: '#9ea463',
       37: '#5f87b5', 41: '#c47a5a', 43: '#7a9a4a', 47: '#9a6a9a'}
P = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47]   # up to 50 (Eric, Dec 8)
GREEN = '#2e6b3a'
plt.rcParams.update({"font.family": "serif", "mathtext.fontset": "cm", "font.size": 13})
fig = plt.figure(figsize=(11, 8.5))
ax = fig.add_axes([0.07, 0.12, 0.9, 0.78])
for p in P:
    ax.bar(p, math.log(p), width=0.8, color=COL[p], zorder=2)
    ax.text(p, math.log(p) + 0.06, f"{math.log(p):#.3g}", ha="center", va="bottom", fontsize=12)
xs = [1 + i * 0.01 for i in range(5000)]
ax.plot(xs, [math.log(x) for x in xs], "--", color="#33324a", lw=1.2, zorder=3)
ax.plot(P, [math.log(p) for p in P], "o", color="#33324a", ms=3.5, zorder=4)
for k in (1, 2, 3):   # y = k meets ln x at e^k, then down to the axis
    ek = math.exp(k)
    ax.plot([0.5, ek], [k, k], color=GREEN, lw=1.4, zorder=1)
    ax.plot([ek, ek], [0, k], color=GREEN, lw=1.4, ls=(0, (4, 3)), zorder=1)
    ax.plot([ek], [k], "o", color=GREEN, ms=5, zorder=4)
    lab = '$e$' if k == 1 else f'$e^{{{k}}}$'   # e, e^2, e^3 marked on the axis, below the prime labels
    ax.annotate(lab, (ek, 0), xytext=(0, -38), textcoords='offset points', ha='center', va='top', color=GREEN, fontsize=17,
                annotation_clip=False, arrowprops=dict(arrowstyle='-', color=GREEN, lw=1, ls=(0, (2, 2))))
ax.set_xlim(0.5, 50.5); ax.set_ylim(0, 4.1)
ax.set_xticks(P); ax.set_xticklabels([str(p) for p in P])
for t, p in zip(ax.get_xticklabels(), P):
    t.set_color(COL[p]); t.set_fontweight("bold"); t.set_fontsize(15)
ax.set_yticks([0, 1, 2, 3, 4]); ax.tick_params(axis="y", labelsize=14)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.set_xlabel("$p$", fontsize=15, labelpad=34); ax.set_ylabel(r"$\ln p$", fontsize=15)
fig.text(0.07, 0.94, "Figure 5 (placeholder). Log stacks, primes only, up to 50, with the curve $y = \\ln x$.", fontsize=14)
tmp = HERE / "_fig5_landscape.pdf"; fig.savefig(tmp)
src = pymupdf.open(tmp); K = 8; W, H = 612 * K, 792 * K
out = pymupdf.open(); q = out.new_page(width=W, height=H)
q.show_pdf_page(pymupdf.Rect(0.9 * 72 * K, 0.35 * 72 * K, W - 0.35 * 72 * K, H - 0.35 * 72 * K), src, 0, rotate=90)
dst = HERE / "Unit 2 Test Figure 5 (log stacks primes to 50).pdf"; out.save(dst, garbage=3, deflate=True)
src.close(); tmp.unlink(); print(dst)
