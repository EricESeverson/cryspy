"""Plot helpers shared by the Unit 1 test figures and solutions (Nov 16)."""
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import test_data as T
plt.rcParams.update({"font.family": "serif", "mathtext.fontset": "cm", "font.size": 10,
                     "axes.spines.top": False, "axes.spines.right": False})
INK, DIM, FAINT, LINE = "#1C1B2E", "#55546E", "#8E8DA6", "#A9A7C9"
ROLE = dict(p="#c0392b", q="#6a2c91", b="#2f5fb3", r="#2e8b3e")
TT = FontProperties(fname=str(Path(matplotlib.get_data_path()) / "fonts/ttf/cmtt10.ttf"))
lab = lambda t: "_" if t == " " else t

def histograms(path):
    from fractions import Fraction
    ticks = [1 / 64, 1 / 32, 1 / 16, 1 / 8, 1 / 4]
    fig, axs = plt.subplots(4, 2, figsize=(5.2, 7.6))
    for r, n in enumerate(T.NS):
        p = dict(zip(T.ALPHABET, T.freqs(T.TEXT[:n])))
        for c, order in enumerate((T.ALPHABET, sorted(T.ALPHABET, key=lambda t: (-p[t], T.ALPHABET.index(t))))):
            ax = axs[r, c]
            for t in ticks: ax.axhline(t, color="#bbbbbb", lw=.6, zorder=0)
            ax.bar(range(16), [max(p[t], 1e-4) for t in order], width=.8, color="#1f77b4", zorder=2, bottom=0)
            ax.set_yscale("log", base=2); ax.set_ylim(1 / 100, .36); ax.minorticks_off()
            ax.set_yticks(ticks); ax.set_yticklabels(["1/64", "1/32", "1/16", "1/8", "1/4"], fontsize=7.5)
            ax.set_xticks(range(16)); ax.set_xticklabels([lab(t) for t in order], fontproperties=TT, fontsize=8.5)
            ax.set_title(f"first {n} symbols" + (", sorted" if c else ""), fontsize=9)
    fig.tight_layout(h_pad=1.0, w_pad=.6); fig.savefig(path, bbox_inches="tight"); plt.close(fig)

def vectors(path):
    cols = plt.get_cmap("tab10")
    fig = plt.figure(figsize=(6.2, 4.4)); gs = fig.add_gridspec(3, 6, hspace=.8, wspace=.5)
    spans = {1: [(1, 5)], 2: [(0, 3), (3, 6)], 3: [(0, 2), (2, 4), (4, 6)]}
    for r, n in enumerate((1, 2, 3)):
        for j, (a, b) in enumerate(spans[n]):
            ax = fig.add_subplot(gs[r, a:b]); s = T.CT[j::n]
            ax.bar(range(16), T.freqs(s), width=.85, color=cols(j)); ax.set_ylim(0, .2)
            ax.set_xticks(range(16)); ax.set_xticklabels([lab(t) for t in T.ALPHABET], fontproperties=TT, fontsize=7 if n == 3 else 8)
            ax.set_title("all positions" if n == 1 else f"positions = {j} mod {n}", fontsize=8.5); ax.tick_params(axis="y", labelsize=7)
    fig.savefig(path, bbox_inches="tight"); plt.close(fig)

def sweep(path):
    NS = [n for n, *_ in T.SWEEP]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.2, 6.2), sharex=True)
    a1.plot(NS, [h for _, h, _ in T.SWEEP], color="#b5651d", marker="o", ms=3.2); a1.set_ylabel("average entropy (bits)")
    a2.plot(NS, [v for *_, v in T.SWEEP], color="#888888", marker="o", ms=3.2); a2.set_ylabel(r"average $\|\vec q\|^2$")
    a1.axhline(4, color="#bbbbbb", lw=.8); a2.axhline(1 / 16, color="#bbbbbb", lw=.8)
    a2.set_xlabel("guessed key repetition period n"); a2.set_xticks(range(0, 33, 4))
    fig.tight_layout(); fig.savefig(path, bbox_inches="tight"); plt.close(fig)

def lattice(path, n, a, shown=99):
    R = T.vrows(n, a)[:-1]; xs = [x for _, x, _ in R]; x0, x1 = min(xs) - 1, max(xs) + 1
    fig, ax = plt.subplots(figsize=(6.6, 7.4))
    for x in range(x0, x1 + 1):
        for k in range(-1, 3):
            y = (a * x) % n + k * n
            if -0.06 * n <= y <= 1.06 * n: ax.plot(x, y, "o", ms=5, color=FAINT, zorder=2)
    ax.axvline(0, color=LINE, ls=(0, (4, 4)), lw=.9); [ax.axhline(h, color=LINE, ls=(0, (4, 4)), lw=.9) for h in (0, n)]
    for _, x, r in R[:shown]:
        ax.annotate("", (x, r), (0, 0), arrowprops=dict(arrowstyle="-|>", lw=2.2, color=DIM, mutation_scale=16), zorder=4)
        ax.text(x + .2 * (1 if x >= 0 else -1), r + .02 * n, f"({x}, {r})", ha="left" if x >= 0 else "right", fontsize=12, fontweight="bold", color=DIM)
    ax.plot(0, 0, "o", ms=6, color=INK, zorder=6)
    ax.set_xlim(x0 - .5, x1 + .5); ax.set_ylim(-.08 * n, 1.1 * n); ax.set_xticks(range(x0, x1 + 1))
    ax.set_yticks(range(0, n + 1, 32)); ax.grid(axis="y", color="#eeeeee", lw=.6); ax.tick_params(labelsize=9, colors=DIM)
    for s in ax.spines.values(): s.set_visible(False)
    fig.savefig(path, bbox_inches="tight"); plt.close(fig)

def known_points(path, pts):
    fig, ax = plt.subplots(figsize=(4.6, 4.6)); ax.set_xlim(0, 256); ax.set_ylim(0, 256); ax.set_aspect("equal")
    for v in range(0, 257, 32): ax.axvline(v, color="#eeeeee", lw=.6); ax.axhline(v, color="#eeeeee", lw=.6)
    for (x, y), c in zip(pts, (ROLE["p"], ROLE["b"])):
        ax.plot(x, y, "o", ms=9, color=c); ax.annotate(f"({x}, {y})", (x, y), (-72, 8) if x > 180 else (8, 8), textcoords="offset points", fontsize=12, fontweight="bold", color=c)
    ax.set_xticks(range(0, 257, 64)); ax.set_yticks(range(0, 257, 64)); ax.set_xlabel("plaintext byte $x$"); ax.set_ylabel("ciphertext byte $y$")
    fig.savefig(path, bbox_inches="tight"); plt.close(fig)

def schoolbook(path, a, base):
    D = lambda v: [int(c, 16) for c in (format(v, "X") if base == 16 else str(v))][::-1]   # little-endian digits
    ch = lambda d: "0123456789ABCDEF"[d]
    A, B = D(a), D(a); rows = []
    for i, d in enumerate(B):
        digs, carries, c = [], [], 0
        for x in A:
            t = x * d + c; digs.append(t % base); c = t // base; carries.append(c)
        if c: digs.append(c)
        rows.append((i, digs, carries[:-1] if not c else carries[:-1]))
    total = a * a; Tdig = D(total)
    W = len(Tdig) + 1; h = len(B) + 5.2
    fig, ax = plt.subplots(figsize=(0.42 * W + 0.4, 0.5 * h)); ax.axis("off"); ax.set_xlim(-1, W); ax.set_ylim(-h, 1)
    put = lambda col, y, s, **k: ax.text(W - 1 - col, y, s, ha="center", va="center", fontproperties=TT, **k)
    for j, d in enumerate(A): put(j, 0, ch(d), fontsize=17, color=INK)
    ax.text(W - 1 - (len(A) + 1), -1, "×", ha="center", va="center", fontsize=16, color=DIM)
    for j, d in enumerate(B): put(j, -1, ch(d), fontsize=17, color=INK)
    ax.plot([-0.6, W - 0.4], [-1.55, -1.55], color=INK, lw=1.6)
    y = -2.25
    for i, digs, carries in rows:
        for j, c in enumerate(carries):
            if c: put(i + j + 1, y + .45, ch(c), fontsize=8.5, color="#2f5fb3")
        for j, d in enumerate(digs): put(i + j, y, ch(d), fontsize=17, color=INK)
        y -= 1.05
    put(W - 0.6, y + 1.05, "+", fontsize=16, color=DIM)
    ax.plot([-0.6, W - 0.4], [y + .45, y + .45], color=INK, lw=1.6)
    cs, c = [], 0
    for col in range(len(Tdig)):
        s = sum(digs[col - i] for i, digs, _ in rows if 0 <= col - i < len(digs)) + c
        c = s // base; cs.append(c)
    for col, cv in enumerate(cs[:-1]):
        if cv: put(col + 1, y + .05, str(cv) if base == 10 else ch(cv), fontsize=9, color="#c0392b")
    for j, d in enumerate(Tdig): put(j, y - .6, ch(d), fontsize=17, color="#3B397B")
    fig.savefig(path, bbox_inches="tight"); plt.close(fig)

def lattice2(path, n, a, shown=99, zoom=20):
    """Full-width lattice: top panel 0..n, bottom panel zoomed to 0..zoom (for short late vectors)."""
    R = T.vrows(n, a)[:-1]; xs = [x for _, x, _ in R]; x0, x1 = min(xs) - 2, max(xs) + 2
    fig, (top, bot) = plt.subplots(2, 1, figsize=(7.4, 7.6), gridspec_kw=dict(height_ratios=[2.0, 1], hspace=.22))
    for ax, (y0, y1) in ((top, (-.05 * n, 1.08 * n)), (bot, (-zoom * .35, zoom * 1.15))):
        for x in range(x0, x1 + 1):
            for k in range(-1, 3):
                y = (a * x) % n + k * n
                if y0 <= y <= y1: ax.plot(x, y, "o", ms=4.5, color=FAINT, zorder=2)
        ax.axvline(0, color=LINE, ls=(0, (4, 4)), lw=.9); ax.axhline(0, color=LINE, ls=(0, (4, 4)), lw=.9)
        if ax is top: ax.axhline(n, color=LINE, ls=(0, (4, 4)), lw=.9)
        for _, x, r in R[:shown]:
            if y0 <= r <= y1:
                ax.annotate("", (x, r), (0, 0), arrowprops=dict(arrowstyle="-|>", lw=2.2, color=DIM, mutation_scale=14), zorder=4)
                ax.text(x + .4, r + .02 * (y1 - y0), f"({x}, {r})", fontsize=11, fontweight="bold", color=DIM)
        ax.plot(0, 0, "o", ms=5, color=INK, zorder=6)
        ax.set_xlim(x0 - .5, x1 + .5); ax.set_ylim(y0, y1); ax.set_xticks(range(x0, x1 + 1))
        ax.tick_params(axis="x", labelsize=7, colors=DIM); ax.tick_params(axis="y", labelsize=8, colors=DIM)
        ax.grid(color="#efefef", lw=.6)
        for s in ax.spines.values(): s.set_visible(False)
    top.set_yticks(range(0, n + 1, 32)); bot.set_yticks(range(0, zoom + 1, 4))
    fig.savefig(path, bbox_inches="tight"); plt.close(fig)
