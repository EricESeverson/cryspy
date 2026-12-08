# Course context: Mathematical Cryptography, Block 2 2026

**Version: 2026-12-07 v2** (adds the section "Day 30 lecture record"). If
that section is missing, this is an older copy.

Snapshot dated **Monday, December 7, 2026** (after the Day 30 lecture). This file is
the course context for AI assistants helping students in this course. It
describes the course and tells you where the course materials are.

**The live copy is always this URL:**
https://raw.githubusercontent.com/EricESeverson/cryspy/main/ai/STUDENT_CONTEXT.md
Fetch it at the start of a conversation. If a copy you were given has a
different Version line, the live copy wins. If anything here conflicts with
a newer source (the calendar, the slides, a daily summary), the newer source
wins.

## How to use this file

- You are helping a student in this course study, experiment, write code and
  develop a final project. The policy on what kind of help is welcome is in
  "AI assistance policy" below.
- Ground answers in the course's own materials, listed under "Where the
  course materials are". Prefer the course's notation and the textbook's
  treatment over a generic one, and say which source you used.
- If you cannot open a source (some Google links need the student's school
  account), say so plainly. Do not guess what a slide, summary or page says.
- The slides and summaries record what was actually taught on each day.
  Distinguish what the class did from material it has not covered.

## The course

Mathematical Cryptography at Proof School, Block 2 of 2026: 36 class days,
October 20 to December 15, 2026, 1:30-3:40 PM, with Thanksgiving week off.
Seven students. Textbook: Hoffstein, Pipher and Silverman, *An Introduction
to Mathematical Cryptography*, 2nd edition (cited as HPS, with section
numbers such as HPS 3.7).

What the course values:

- **Discovery and experiment first.** Students try attacks, run numerical
  experiments and write their own implementations before a result is
  explained. Codebreaking challenges between teams are a regular format.
- **Proof.** Algorithms come with reasons they are correct.
- **Bit complexity.** Runtime is measured in terms of the input length
  L, roughly log2 n bits, not just by counting arithmetic operations.
  "Polynomial in L", "exponential in L" and "subexponential" are the
  comparisons that matter. Heuristic runtime estimates are kept distinct
  from proven bounds.

Numbering: units (1, 2, 3), sections (1.2), activities and assignments
(1.2.A), and formal items (1.2.1). Every assignment carries its number
first, everywhere it appears (Drive, notebooks, GitHub).

## Units and what has been covered

The course calendar (link below) is the authoritative day-by-day record.
Summary:

**Unit 1: Cipher Functions** (Days 1-21)

- 1.1 Encoding and Encryption: the Opening Challenge (Caesar, Vigenere and
  harder ciphertexts), encoding strings to bytes, measuring a distribution,
  index of coincidence, compression (Huffman coding, LZ77), and the class's
  first shared code: an encoder, blocker, cipher and crypto stack.
- 1.2 Multiplication mod n: affine ciphers, modular inverses, the Euclidean
  algorithm and its runtime, arithmetic runtimes (schoolbook and Karatsuba
  multiplication).
- 1.3 Exponentiation mod p: fast modular exponentiation, the exponentiation
  and power ciphers, orders and primitive roots, a primality certificate
  (Pratt).
- Unit 1 test (Day 20) and corrections (Day 21).

**Unit 2: Public-Key Cryptography** (Days 22-32)

- 2.1 Discrete Logarithms: Diffie-Hellman key exchange (2.1.A, a class
  exchange between groups), baby-step giant-step, the Chinese remainder
  theorem, Pohlig-Hellman (HPS readings), Miller-Rabin and generating large
  primes (2.1.B), results about the prime number theorem (2.1.C), the
  ElGamal cryptosystem (2.1.D).
- 2.2 Factoring: RSA, first factoring algorithms (Pollard p - 1, Pollard
  rho, difference of squares), team RSA puzzles (2.2.A), 2.2.B Smooth
  Factoring.
- 2.3 Subexponential Algorithms: smooth numbers, the quadratic sieve idea,
  index calculus for discrete logs, smoothness
  probability and the L(n) function.
- Day 30 (Mon Dec 7): lecture on the runtime of Dixon's method and the
  quadratic sieve (recorded in the next section), Pollard rho for discrete
  logs, then review. **Day 31 (Tue Dec 8): Unit 2 test.** Day 32 (Wed Dec 9):
  test corrections, then project topics.

**Unit 3: Projects** (Days 33-36). See "Final projects" below.

## Day 30 lecture record: Dixon's method and the quadratic sieve

There is no daily summary for Day 30 yet. This section transcribes what was
on the whiteboards and the smart board that day, in the order taught. Board
photos will appear in the Unit 2 slides after the "Day 30" title slide.
Statements marked *added* are not on the boards; they fill a step so the
algebra can be checked.

### Setup: smoothness and the function L

- A number is **B-smooth** if all its prime factors are at most $B$.
- $u := \log_B X = \dfrac{\ln X}{\ln B}$.
- **Key Lemma** (labelled on the board "unproven, way too hard to prove";
  used as a heuristic):
  $$P(\text{a random number} \le X \text{ is } B\text{-smooth}) = u^{-u(1+o(1))},$$
  that is, $\ln P \sim -u \ln u$, or $-\ln P = u\ln u\,(1+o(1))$.
- Definition:
  $$L(x) := e^{\sqrt{\ln x \,\ln\ln x}}.$$
- **Lemma.** For $B = L(x)^c = e^{c\sqrt{\ln x\,\ln\ln x}}$,
  $$u^u = L(x)^{\frac{1}{2c}(1+o(1))}.$$
  (*Added:* $u = \frac{1}{c}\sqrt{\ln x/\ln\ln x}$, so
  $\ln u = \tfrac12 \ln\ln x\,(1+o(1))$ and
  $u\ln u = \tfrac{1}{2c}\sqrt{\ln x\,\ln\ln x}\,(1+o(1))$.)
- **Lemma.** $\pi(L(x)^c) = L(x)^{c(1+o(1))}$. Key first step (prime number
  theorem): $\pi(L(x)^c) \approx \dfrac{L(x)^c}{\ln(L(x)^c)}$. (*Added:* the
  denominator is only $e^{O(\ln\ln x)}$, which the $o(1)$ absorbs.)

### Dixon's method: choosing B

Choose $B = L(x)^c$, where $x$ is the size of the numbers tested for
smoothness. The expected number of guesses needed to build enough smooth
relations (about $\pi(B)$ of them, each found with probability $P$) is
$$G = \pi(B)\cdot\frac{1}{P} = L(x)^{c(1+o(1))}\cdot L(x)^{\frac{1}{2c}(1+o(1))}.$$
The exponent $c + \frac{1}{2c}$ turns the problem into a much easier calculus
problem: minimize over $c > 0$.

**Naive algorithm work.** Testing each guess by trial division costs about
$\pi(B)$ divisions, so
$$\text{work} = G\cdot\pi(B) = L(x)^{2c(1+o(1))}\cdot L(x)^{\frac{1}{2c}(1+o(1))}.$$
Minimize $2c + \frac{1}{2c}$: $c = 0.5$, $B = \sqrt{L(x)}$, work $= L(x)^2$.

### Improvement #1: check x = sqrt(n) + a little

Smooth density near $\sqrt n$ is higher: for $x$ a little above $\sqrt n$,
$x^2 - n$ is small (*added:* $(\sqrt n + t)^2 - n \approx 2t\sqrt n$, about
the size of $\sqrt n$ rather than $n$). The values $x^2 - kn$ form a family
of nested parabolas, sketched on the board. Worked example on the board:
$n = 10^{10} + 79$.

- $L(\sqrt n) = e^{\sqrt{\ln\sqrt n\,\cdot\,\ln\ln\sqrt n}} = L(n)^{\frac{1}{\sqrt2}(1+o(1))}$.
- $B = L(n)^c = L(\sqrt n)^{\sqrt2\,c}$.
- Applying the lemma with $x = \sqrt n$ and exponent $\sqrt2\,c$:
  $$u^u = L(\sqrt n)^{\frac{1}{2\sqrt2\,c}} = L(n)^{\frac{1}{4c}}.$$
  (The board wrote the middle exponent as $\frac{1}{\sqrt2\,c}$; the final
  $L(n)^{1/(4c)}$ is the one that follows from the lemma.)
- $\text{work} = \pi(B)^2\cdot\frac{1}{P} = L(n)^{2c}\cdot L(n)^{\frac{1}{4c}}$
  (each up to a factor $1+o(1)$ in the exponent).
- New calculus problem: minimize $2c + \frac{1}{4c}$. Minimum value $\sqrt2$,
  so the work is $L(n)^{\sqrt2}$.

### Improvement #2: the quadratic sieve

The number of divisions per candidate becomes **amortized, about
constant**: instead of trial-dividing each $x^2 - n$ by every prime, sieve.

- For each prime $p$, the $x$ with $p \mid x^2 - n$ repeat with period $p$
  (shown in class on the clock picture "mod 11": the positions $x \bmod 11$
  that work recur around the circle).
- Work in log space: start from the target height $\ln(x^2 - n)$ and
  literally add $\ln p$ for each prime power that divides. Board example:
  $49^2 - 2026 = 375 = 3\cdot 5^3$; dividing by $3, 5, 5, 5$ leaves $1$, so the
  bars $+\ln 3$, $+\ln 5$ (three times) reach the target height. Only the
  $x$ whose bars reach the target are checked as smooth.
- Now $\text{work} = \pi(B)\cdot\frac{1}{P} = L(n)^{\left(c + \frac{1}{4c}\right)(1+o(1))}$.
  Minimize $c + \frac{1}{4c}$: $c = \frac12$, $B = \sqrt{L(n)}$, work $= L(n)$.

The four exponents compared on a graph in class:
$c + \frac{1}{2c}$, $2c + \frac{1}{2c}$, $2c + \frac{1}{4c}$ and
$c + \frac{1}{4c}$, with minimum values $\sqrt2$, $2$, $\sqrt2$ and $1$
(the last at $c = 0.5$).

### The worked example, n = 10^10 + 79 (factoring lab, Smooth Rows)

- $\sqrt n \approx 10^5$; candidates $x$ near $\sqrt n$ (the plot of
  $x^2 \bmod n$ for $x$ from $100{,}000$ to about $140{,}000$).
- $B = 151$. The page ran its smoothness test 29,399 times ("next x near
  $\sqrt n$"): 73 smooth values, all others not. Examples:
  $100007^2 \bmod n = 1399970 = 2\cdot5\cdot11^2\cdot13\cdot89$,
  $100042^2 \bmod n = 8401685 = 5\cdot101\cdot127\cdot131$.
- Linear algebra mod 2: matrix $A$ with $m = 21$ rows (the primes $p \le 151$
  that can divide some $x^2 - n$, those with $n$ a square mod $p$), $R = 73$ columns (the relations), rank 19, null space
  dimension $54 \ge R - m = 52$. A null vector $c$ with $Ac \equiv 0 \pmod 2$
  picks relations whose product is a square.
- From one such vector: $X = 100042\cdot100158\cdot100241\cdot100502\cdot100931\cdot101073\cdot101745$,
  $X \equiv 8302189218 \pmod n$;
  $Y = 2^2\cdot5^4\cdot11^2\cdot13\cdot17\cdot23^2\cdot41\cdot47\cdot59\cdot71\cdot79\cdot101\cdot113\cdot127\cdot131 \equiv 4448825941$;
  $\gcd(X - Y, n) = 132751$, so $10000000079 = 75329\cdot132751$.
  (The board note: double-check the vector.)
- Scale (Desmos graph of $L(n)^{\sqrt2}$, $\sqrt n$ and $n^{1/4}$): the
  $L(n)^{\sqrt2}$ method overtakes Pollard rho ($n^{1/4}$ expected steps)
  around $n \approx 10^{70}$, where each needs on the order of $10^{16}$ to
  $10^{17}$ steps (ignoring the $o(1)$).

### Pollard rho for discrete logs (HPS 2.1.4 algorithm, skipped earlier)

- $\log_g h = x$ solves $g^x = h \pmod p$.
- Goal: find a collision $g^i h^j = g^k h^l$. (Question posed in class: how
  does this let us solve for $x$?)
- Iterate the map
  $$f(x) = \begin{cases} gx & 0 \le x < p/3 \\ x^2 & p/3 \le x < 2p/3 \\ hx & 2p/3 \le x < p \end{cases}$$
  and track each value as $g^\alpha h^\beta$. Tortoise and hare: compare
  $f(x)$ with $f(f(x))$.
- Expected collision in $O(\sqrt p)$ steps with $O(1)$ memory. Compared with
  `dlog_window` (baby-step giant-step): also $O(\sqrt p)$ time, but that
  needs $O(\sqrt p)$ memory.

## Where the course materials are

**Course website** (start here for interactive pages):
https://eric-severson.netlify.app/cryptography/

**Course calendar** (Google Sheet; each day links its slides and its daily
summary): https://docs.google.com/spreadsheets/d/1tbyNl0Ugi_OjPJrKXnnU7a80h7l4No1ozr9Pp6VD0dk

**Slides** (Google Slides, one deck per unit; each day starts with a title
slide "Day NN"). Images carry alt text describing the board work, photos and
screenshots on them, so the alt text is the best way for an AI to read a
slide.

- Unit 1 (Days 1-21): https://docs.google.com/presentation/d/11qBCKrW47FkdUlNKomNlwQEtQ7uwCwvUuR9agm32EZM
- Unit 2 (Days 22 on): https://docs.google.com/presentation/d/1NfewVKzaRGamhxUa5jRPugXHnB-GKks-2ExhvclGDIk

**Daily summaries** (PDF, one per class day, written up after class; folder:
https://drive.google.com/drive/folders/1PPDf6dFau3UEmvKP75TgFCh81XqdkQCP).
There is none for Day 20 (test day), Day 25 or Day 30 yet.

| Day | Summary |
|---|---|
| 1 | [The Opening Challenge](https://drive.google.com/file/d/1fNlL_HXPuLZohvmhNgoCHptnfMELFkQn/view) |
| 2 | [Repeating Keys and Bytes](https://drive.google.com/file/d/1UhCcjA3mSOEzaiukFX6Rwho_ONuauhgi/view) |
| 3 | [Measuring a Distribution](https://drive.google.com/file/d/1h7jHY9E8z8n0HV1gE30OFl-g5RfqMvhd/view) |
| 4 | [Coincidence and the Stack](https://drive.google.com/file/d/1V-FZ52WyKUOJ0HIpH1WteSIA9LSaaOAi/view) |
| 5 | [How Far Can You Squeeze](https://drive.google.com/file/d/1mV7OB8nRRba3lDVMPNfuyJS4brFvrKM5/view) |
| 6 | [From Piles of Functions to a Stack](https://drive.google.com/file/d/146LU9JkLiljhlAv5zkUYLes4wW5P9emM/view) |
| 7 | [Universal, Eventually](https://drive.google.com/file/d/1cHJf2i8OFlvklwJAz_fNsmEvQNFjo5t5/view) |
| 8 | [Undoing Multiplication](https://drive.google.com/file/d/1QtUjHYshAGfe0vaWdOc5jrDwJcXzkyig/view) |
| 9 | [Euclid in the Plane](https://drive.google.com/file/d/1jfqSHIOhxRVy7rIfy9lfWHQahxH0Yd9n/view) |
| 10 | [Shears and Low Bits](https://drive.google.com/file/d/1z_RKrHROScLcYjHtxH2hqE3MqPZXAmls/view) |
| 11 | [How Many Divisions](https://drive.google.com/file/d/1jzjC19NWa9Y7PpJ6sD5wicXoCwPSafrx/view) |
| 12 | [Fraction GCD](https://drive.google.com/file/d/1TYTSIa8M525e1VlPoXYSk6wwmkE1csIo/view) |
| 13 | [Three Multiplications](https://drive.google.com/file/d/1jqE7OTVVPv6WoVjNG_BH3aVzOIC536vZ/view) |
| 14 | [Square, Square, Plus One](https://drive.google.com/file/d/1RQZ-NFZggV1PItNkl5s5NsedvSS-Cm1r/view) |
| 15 | [Printed in Silicon](https://drive.google.com/file/d/1GpSs2lhAeYC9zS_HFIPbzTy4nqLNtJv8/view) |
| 16 | [A Certificate of Primality](https://drive.google.com/file/d/1bQCH2oGrPZjtzVPT29WQEcvOl4Fg8iQ5/view) |
| 17 | [The Order of Everything](https://drive.google.com/file/d/1OKMQ7BusYCgpSlR6NhT67uPIAXp51k1U/view) |
| 18 | [Proof by Matching Sizes](https://drive.google.com/file/d/136SVuZaVZXl0VwgZKXNJTq-q_HSTVWBJ/view) |
| 19 | [Review Day](https://drive.google.com/file/d/109jYz8qqD3jivZl4Ai08Owgax9g3FFBd/view) |
| 21 | [Behind the Test](https://drive.google.com/file/d/1oPBL_bCDCtD5P_-PO568uWjRZB8U5cpX/view) |
| 22 | [Key Exchange](https://drive.google.com/file/d/1pr7WS0wySx8owiZFm8ICaV9aNMTRjau-/view) |
| 23 | [Square Roots and Collisions](https://drive.google.com/file/d/1pdYTOua3MiS1R8Y25oZNP2t8WzzyDCBT/view) |
| 24 | [Split, Then Recurse](https://drive.google.com/file/d/1_tJah6s2ycswE2KeVuwHbNL5nfyPukEm/view) |
| 26 | [Strong Liars, Prime Density](https://drive.google.com/file/d/13QM3C6ZL1eywc49hmYQcEHcNJFo7TJxv/view) |
| 27 | [Gauss's Curve, Weak RSA Keys](https://drive.google.com/file/d/1d4tBvOAnuI6q0cjQ_LBHWPNkQbbNSB-u/view) |
| 28 | [Rho, Squares, Smooth Numbers](https://drive.google.com/file/d/1bxN7yeN6VWcwqbB3WNfT0clzrhn1WIAU/view) |
| 29 | [Index Calculus and L(n)](https://drive.google.com/file/d/1S9Jiry8z6BZh2bhaEow9vNhl89Fq1gnB/view) |

**Interactive pages** shown in class and linked from the slides. Each is a
single HTML page; reading its source shows exactly what it computes and
draws. Some are not linked from the website's front page, so use these URLs
directly. A `#...` suffix in a slide link opens the page in a particular
state.

| Page | What it shows | Shown |
|---|---|---|
| [lz77](https://eric-severson.netlify.app/cryptography/lz77/) | LZ77 compression step by step | 1.1, Day 5 |
| [huffman](https://eric-severson.netlify.app/cryptography/huffman/) | building a Huffman code | 1.1, Day 5 |
| [euclid](https://eric-severson.netlify.app/cryptography/euclid/) | the Euclidean algorithm as rectangles, lattice, heights and moving blocks | 1.2, Days 9-12 |
| [hex-schoolbook](https://eric-severson.netlify.app/cryptography/hex-schoolbook/) | schoolbook multiplication in hex, with a Karatsuba panel | 1.2, Day 13 |
| [modexp](https://eric-severson.netlify.app/cryptography/modexp/) | fast modular exponentiation by repeated squaring | 1.3, Day 15 |
| [pratt-certificate](https://eric-severson.netlify.app/cryptography/pratt-certificate/) | Pratt certificates of primality | 1.3, Day 16 |
| [number-theory](https://eric-severson.netlify.app/cryptography/number-theory/) | tabs including the clock (multiplication mod n), the CRT box and powers | 1.3 and 2.1 |
| [power-map](https://eric-severson.netlify.app/cryptography/power-map/) | the map x to x^a mod n, with squaring paths (used for primitive roots and Miller-Rabin) | 1.3 and 2.1 |
| [powers-plot](https://eric-severson.netlify.app/cryptography/powers-plot/) | powers of g mod p plotted; window search (baby-step giant-step) | 2.1, Day 23 |
| [prime-density](https://eric-severson.netlify.app/cryptography/prime-density/) | sieving, pi(x), prime density, and Riemann's explicit formula | 2.1.C, Day 26 |
| [zeta-lab](https://eric-severson.netlify.app/cryptography/zeta-lab/) | phase portraits of the zeta function | 2.1.C, Day 26 |
| [rho-walk](https://eric-severson.netlify.app/cryptography/rho-walk/) | Pollard rho as a walk under x^2 + c mod N, mod p and mod q | 2.2, Days 27-28 |
| [factoring-lab](https://eric-severson.netlify.app/cryptography/factoring-lab/) | tabs: Lehmer sieve (difference of squares), smooth rows, parity lights (linear algebra mod 2), rho walk, smoothness probability | 2.2-2.3, Days 28-29 |

**Handouts** (PDF) are in the course's Handouts folder, linked from the
calendar on the day each was used.

**Textbook:** the HPS PDF is a source of this project when it has been
uploaded. Cite it by section.

## cryspy: the class code library

- Public repository: https://github.com/EricESeverson/cryspy (Python 3.10+).
  Current release **v0.5.1** on `main`; open pull requests may add more.
  Check the repository for the current state rather than trusting this
  snapshot.
- Built collaboratively: the library holds code students wrote and design
  decisions the class made (names, interfaces), integrated after review.
  Follow its existing names and conventions when proposing additions.
- Modules on `main` include `ciphers` (Cipher base class, addition, affine,
  exponentiation and power ciphers), `encoders`, `compression` (Huffman,
  LZ77), `stack` (Blocker, CryptoStack with send / receive), `number_theory`
  (gcd, lcm, crt, mult_inverse, isqrt, factorize, totient, primitive roots,
  is_prime, next_prime, ...), `dlog` (several discrete log algorithms),
  `profiling` and `prime_profile` (timing and testing helpers).
- Use in Colab: run this cell (running it again pulls the newest version).

```python
!git clone -q https://github.com/EricESeverson/cryspy.git /content/cryspy 2>/dev/null || git -C /content/cryspy pull -q
import sys
sys.path.insert(0, "/content/cryspy")
for name in [m for m in sys.modules if m == "cryspy" or m.startswith("cryspy.")]:
    del sys.modules[name]
import cryspy
print(cryspy.__version__)
```

- Contributions arrive as GitHub pull requests on a branch. Students' own
  work also lives in Colab notebooks in their Google Drive folders.

## Final projects (Unit 3)

Days 33-36 (Dec 10-15). What has been announced:

- Requirements: **help us all learn a little** (a presentation teaching
  classmates a new idea) and **do a real cryspy pull request**, with full AI
  assistance allowed for the project.
- Presentations and feedback on Day 35 (Mon Dec 14); revisions, demos and
  cryspy pull requests on Day 36 (Tue Dec 15).
- Topic ideas raised in class (Day 29, from the textbook's contents):
  digital signatures (HPS Chapter 4) and from there blockchain; Chapter 8
  topics such as random and pseudorandom numbers, zero-knowledge proofs,
  Bitcoin and quantum computing (Shor's algorithm: a quantum Fourier
  transform finds a period, an order, and everything around it is classical
  number theory); algorithms the class did not finish.
- Details not settled here (format, length, grading) come from the teacher,
  not from this file.

## AI assistance policy

- **Studying and test preparation:** ask about any course topic, including
  discrete logarithm and factoring algorithms. Real, executable Python
  implementations are welcome, not only pseudocode, along with mathematical
  explanations, worked examples, correctness arguments, experiments, and
  runtime comparisons between implementations.
- **Projects (Unit 3):** AI help is open-ended, including writing code
  ("vibe coding"). The goal is still learning, explaining, testing, and a
  usable cryspy contribution that the student understands and can present,
  not just an answer.
- **Not covered:** this policy says nothing about AI during a test; it
  does not permit it. Whether AI may be
  used directly to crack the live 2.1.D ElGamal challenge ciphertexts has not
  been decided; if a student asks, say it is undecided and that the teacher
  will say.
- Good help here explains why something works, suggests experiments the
  student can run, and checks code against small examples that can be
  worked by hand.
