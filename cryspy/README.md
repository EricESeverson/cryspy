# Inside cryspy

`import cryspy as cp` gives you everything below as `cp.<name>`, so you never need these file names to use the library. This page is for reading the code. Roughly in the order the course met them:

| File | What is in it |
|---|---|
| [`number_theory.py`](number_theory.py) | gcd and the extended Euclidean algorithm, inverses mod n, CRT, primality, generators, the front doors `factor` and `factorize` |
| [`encoders.py`](encoders.py) | text to bytes and back |
| [`compression.py`](compression.py) | LZ77 then a huffman code, as an encoder |
| [`spaces.py`](spaces.py) | the sets a cipher's messages and ciphertexts live in: `Bytes`, `Pair` |
| [`groups.py`](groups.py) | `Group`, `Zn` (mod n, under +), `ZpStar` (mod p, under *), and `Element` for writing `g ** a` |
| [`ciphers.py`](ciphers.py) | addition, multiplication, affine, exponentiation, power, RSA and ElGamal ciphers |
| [`stack.py`](stack.py) | `CryptoStack`: encode, cut into blocks, encrypt every block, send as text, and back |
| [`group_protocols.py`](group_protocols.py) | Diffie-Hellman and ElGamal in any group |
| [`prng.py`](prng.py) | pseudorandom generators: LCG, LFSR, Mersenne twister, Blum Blum Shub, hash-based, ChaCha20; and `ChaCha20Random`, where every random number in cryspy comes from (seeded once from the operating system; `cp.prng.seed(n)` repeats a run) |
| [`sequence_analysis.py`](sequence_analysis.py) | is a sequence random-looking? entropy, period, bigrams, runs, autocorrelation, and plots of each (`from cryspy.sequence_analysis import ...`; the plots need matplotlib) |
| [`factoring.py`](factoring.py) | finding a factor: Pollard p - 1, Dixon, Lehmer's sieve, the quadratic sieve |
| [`discrete_log.py`](discrete_log.py) | discrete logs mod p: brute force, window, rho, Pohlig-Hellman, index calculus, and the front door `dlog` |
| [`group_dlog.py`](group_dlog.py) | the same discrete log algorithms for any group |
| [`speedups.py`](speedups.py) | faster quadratic sieve and index calculus, for the Powers of Ten Walk |
| [`profiling/`](profiling/) | answer checking and timing tables for your own `is_prime`, factoring and dlog functions |
| [`unit1_test/`](unit1_test/) | the data behind the Unit 1 test (ciphertexts, toy English) |
| [`unit2_test/`](unit2_test/) | the numbers behind the Unit 2 test figures (the years, power maps, smooth rows) |
