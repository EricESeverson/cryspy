"""Shared data for the Unit 1 test figures and solutions (Nov 16). Import this; never duplicate numbers.

The toy English comes from cryspy's unit1_test (pip install cryspy, see the top README):
u1.generate(n, seed) is the same generator the test was made with."""
from collections import Counter
from math import log2
from cryspy import unit1_test as u1

TOK = [" ", "E", "T", "A", "O", "I", "N", "H", "S", "R", "D", ".", "L", "U", "C", "M"]  # numbers 1..16
NUM = {t: i + 1 for i, t in enumerate(TOK)}
def gen(ntok, seed): return u1.generate(ntok, seed=seed)
# --- source sample (Figs 1-2): one stream; prefixes are what the histograms show
TEXT = gen(100_000, 4242)
ALPHABET = sorted(set(TEXT))
NS = [64, 256, 1024, 4096]
# --- toy cipher: told key k0 = 3; plaintext starts with the warm-up
K0, WARM, CT_LEN, CT_SEED = 3, "NICE ONE.", 600, 373   # space leads every position mod 8 by >= 3
PT = (WARM + " " + gen(CT_LEN + 100, CT_SEED))[:CT_LEN]
def keys(n, k0=K0):
    out, k = [], k0
    for _ in range(n): out.append(k); k = 2 * k % 17
    return out
KEYS = keys(CT_LEN)
CT = "".join(TOK[(k * NUM[c]) % 17 - 1] for k, c in zip(KEYS, PT))
def freqs(s): return [s.count(c) / len(s) for c in ALPHABET]
def entropy(p): return sum(-x * log2(x) for x in p if x > 0)
def norm2(p): return sum(x * x for x in p)
SWEEP = [(n, sum(entropy(freqs(CT[j::n])) for j in range(n)) / n, sum(norm2(freqs(CT[j::n])) for j in range(n)) / n) for n in range(1, 33)]
# --- LZ77
LZ_TEXTS = {"shells": "SHE SELLS SEA SHELLS ON THE SEA SHORE.", "theater": "AT THE THEATER THE HEATER HEATS THE SEAT."}
# --- affine known plaintext mod 256
def to_bytes(t): return [16 * TOK.index(t[i]) + TOK.index(t[i + 1]) for i in range(0, len(t), 2)]
def from_bytes(bs): return "".join(TOK[x >> 4] + TOK[x & 15] for x in bs)
AFF_MSG, AFF_A, AFF_B = PT, 45, 90   # same plaintext as Problem 1; crib = its first 4 tokens "NICE"
AFF_PB = to_bytes(AFF_MSG); AFF_CB = [(AFF_A * x + AFF_B) % 256 for x in AFF_PB]
def vrows(n, a):
    R = [(None, 0, n), (None, 1, a)]
    while R[-1][2]:
        (_, x0, r0), (_, x1, r1) = R[-2], R[-1]; q = r0 // r1; R.append((q, x0 - q * x1, r0 - q * r1))
    return R
# --- squaring tables
def rep(p, g=3):
    R, x, k = [], g, 0
    while True:
        s = x * x; r = s % p; R.append((k, x, s, r))
        if r == p - 1: return R
        x, k = r, k + 1
SQ_A = 6561            # k = 3 entry; 6561^2 mod 65537 = 54449 (k = 4 entry)
DIV_N, DIV_A = 65536, 54449   # power cipher exponent inverse: d = e^-1 mod 2^16
F = [0, 1]
while len(F) < 30: F.append(F[-1] + F[-2])
# --- power cipher mod 65537 on 16-bit blocks (4 tokens), e = DIV_A; d = e^-1 mod 2^16 (Figure 14)
POW_P, POW_E = 65537, DIV_A
POW_D = pow(POW_E, -1, 65536)
POW_M = [int("".join(format(TOK.index(c), "X") for c in PT[i:i + 4]), 16) for i in range(0, len(PT), 4)]
POW_C = [pow(m, POW_E, POW_P) for m in POW_M]
assert all(pow(c, POW_D, POW_P) == m for m, c in zip(POW_M, POW_C))
