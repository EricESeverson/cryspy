"""Redraws the plotted Unit 1 test figures from test_data.py into out/ (one PDF each).

Run from this folder:  python make_figures.py   (needs cryspy and matplotlib)

The original build also laid the figures out with LaTeX and added figures drawn
in the course widgets (the LZ77 sheets, the primitive root clock, the conversion
and times tables); those are not redrawn here.
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent.resolve()
sys.path.insert(0, str(HERE))
import test_data as T
import fig_lib as FL

OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
FL.histograms(OUT / "histograms.pdf")
FL.vectors(OUT / "vectors.pdf")
FL.sweep(OUT / "sweep.pdf")
FL.lattice2(OUT / "lattice_student.pdf", 256, 124, shown=2)
FL.known_points(OUT / "known_points.pdf", [(T.AFF_PB[0], T.AFF_CB[0]), (T.AFF_PB[1], T.AFF_CB[1])])
FL.schoolbook(OUT / "school_dec.pdf", T.SQ_A, 10)
FL.schoolbook(OUT / "school_hex.pdf", T.SQ_A, 16)
print("wrote", sorted(p.name for p in OUT.iterdir()))
