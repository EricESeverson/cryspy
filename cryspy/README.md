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
| [`finite_field/`](finite_field/) | `Polynomial` over F_p, `FiniteField(p, f)` (F_(p^n) from an irreducible f, with Rabin's irreducibility test), `FieldStar(F)`, its nonzero elements as a group, and field discrete logs |
| [`aes.py`](aes.py) | AES-128/192/256 and Simplified AES (16 bits, by hand), both built on `FiniteField`; `derive_key` turns a Diffie-Hellman secret into an AES key |
| [`group_protocols.py`](group_protocols.py) | Diffie-Hellman and ElGamal in any group |
| [`prng.py`](prng.py) | pseudorandom generators: LCG, LFSR, Mersenne twister, Blum Blum Shub, hash-based, ChaCha20; and `ChaCha20Random`, where every random number in cryspy comes from (seeded once from the operating system; `cp.prng.seed(n)` repeats a run) |
| [`sequence_analysis.py`](sequence_analysis.py) | is a sequence random-looking? entropy, period, bigrams, runs, autocorrelation, and plots of each (`from cryspy.sequence_analysis import ...`; the plots need matplotlib) |
| [`factoring.py`](factoring.py) | finding a factor: Pollard p - 1, Dixon, Lehmer's sieve, the quadratic sieve |
| [`discrete_log.py`](discrete_log.py) | discrete logs mod p: brute force, window, rho, Pohlig-Hellman, index calculus, and the front door `dlog` |
| [`group_dlog.py`](group_dlog.py) | the same discrete log algorithms for any group |
| [`elliptic.py`](elliptic.py) | elliptic curves mod p: `EllipticPoint` (P + Q, k * P), `lift_x`, `sqrt_mod`, `EllipticCurve` (a curve as a group), and the curve secp256k1 |
| [`hashes.py`](hashes.py) | `sha256` of an int, bytes or a string, as an integer |
| [`signing.py`](signing.py) | RSA, ElGamal, DSA and ECDSA signatures (DSA and ECDSA are one algorithm in any group), and signature stacks that write a signature as text |
| [`commitment.py`](commitment.py) | commitments: a hash commitment, and Pedersen commitments mod p and on an elliptic curve (secp256k1 by default) |
| [`speedups.py`](speedups.py) | faster quadratic sieve and index calculus, for the Powers of Ten Walk |
| [`profiling/`](profiling/) | answer checking and timing tables for your own `is_prime`, factoring and dlog functions |
| [`unit1_test/`](unit1_test/) | the data behind the Unit 1 test (ciphertexts, toy English) |
| [`unit2_test/`](unit2_test/) | the numbers behind the Unit 2 test figures (the years, power maps, smooth rows) |
