# Course context: Mathematical Cryptography, Block 2 2026

**Version: 2026-12-10 v4** (general guidance; day-by-day content lives in
the slides and daily summaries, not here).

This file is the course context for AI assistants helping students in this course. It
describes the course and tells you where the course materials are.

**The live copy is always this URL:**
https://raw.githubusercontent.com/EricESeverson/cryspy/ai-context/ai/STUDENT_CONTEXT.md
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
- Unit 2 test (Day 31) and corrections (Day 32).
- For what happened on a particular day, and what comes next, use the
  calendar and that day's slides and summary.

**Unit 3: Projects** (Days 33-36). See "Final projects" below.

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
The calendar links each day's summary. A day with no summary yet is covered
by that day's slides.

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
  Check `main` and the open pull requests for the current state; this file
  does not track versions.
- Built collaboratively: the library holds code students wrote and design
  decisions the class made (names, interfaces), integrated after review.
  Follow its existing names and conventions when proposing additions.
- Modules on `main` include `ciphers` (Cipher base class, addition, affine,
  exponentiation and power ciphers), `encoders`, `compression` (Huffman,
  LZ77), `stack` (Blocker, CryptoStack with send / receive), `number_theory`
  (gcd, lcm, crt, mult_inverse, isqrt, factorize, totient, primitive roots,
  is_prime, next_prime, ...), `dlog` (several discrete log algorithms),
  `factoring` (factoring algorithms; arriving with pull request #47, which
  also adds Pohlig-Hellman, rho and index calculus to `dlog`),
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
- Before writing a new function, check whether cryspy already has it, and
  call the existing one.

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
- Each student has their own cryspy branch, `project-<number>`, plus a
  project Doc, slides and a Colab notebook in their Drive folder. The
  notebook's setup cell loads the student's branch.
- Students mostly edit their branch in the GitHub web interface, pasting
  code in by hand. Give complete files, or complete functions with the exact
  file and place they go. Put new work in new files rather than rewriting
  existing cryspy files, which also keeps the branch easy to merge.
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
