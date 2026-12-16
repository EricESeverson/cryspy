<p align="center"><img src="assets/cryspy-logo.svg" alt="cryspy" width="400"></p>

<!-- Eric: your description of the library goes here. -->

## Install

In Colab, or anywhere with Python 3.10 or later:

```python
!pip install -q git+https://github.com/EricESeverson/cryspy@v0.8.0
import cryspy as cp
```

`@v0.8.0` pins this version, so a notebook keeps working. Leave it off for the newest code on `main`. (Outside a notebook, drop the `!`.)

## Examples

Each block runs on its own after `import cryspy as cp`. Every function has a docstring: `help(cp.crt)`.

### Number theory

```python
cp.gcd(1071, 462)              # 21
cp.mult_inverse(7, 26)         # 15, since 7 * 15 = 105 = 1 mod 26
cp.crt((2, 3), (3, 5), (2, 7)) # (23, 105): x = 23 mod 105
cp.is_prime(2**61 - 1)         # True
cp.factorize(2**32 + 1)        # {641: 1, 6700417: 1}
cp.find_gen(101)               # 2, a generator mod 101
```

### A cipher, then a whole message

A cipher encrypts one number at a time. A `CryptoStack` turns text into bytes, cuts the bytes into blocks, and encrypts every block.

```python
affine = cp.AffineCipher(26)
affine.encrypt(7, (5, 8))      # 5 * 7 + 8 = 43 = 17 mod 26
affine.decrypt(17, (5, 8))     # 7
# affine.encrypt(7, (13, 8)) raises ValueError: 13 has no inverse mod 26

stack = cp.CryptoStack(cp.TextEncoder(), 8, cp.AdditionCipher(256))
text = stack.send("Attack at dawn", 42)    # hex
stack.receive(text, 42)                    # 'Attack at dawn'
```

### RSA

```python
p, q = cp.next_prime(10**30), cp.next_prime(2 * 10**30)
n, e = p * q, 65537
d = cp.find_key_from_factors(e, n, [p, q])   # private key: needs p and q

rsa = cp.CryptoStack(cp.TextEncoder(), None, cp.RSACipher(n))
text = rsa.send("Meet at noon.", e)          # anyone can encrypt with (n, e)
rsa.receive(text, d)                         # 'Meet at noon.'
```

### Diffie-Hellman and ElGamal, in a group

`ZpStar(p)` is the nonzero numbers mod a prime under multiplication. Its elements multiply and take powers with `*` and `**`.

```python
G = cp.ZpStar(2**127 - 1)
g = G(3)
a, b = 2024, 1215                 # Alice's and Bob's secrets
A, B = g ** a, g ** b             # what they send in public
B ** a == A ** b                  # True: the shared secret

elgamal = cp.CryptoStack(cp.TextEncoder(), None, cp.ElGamalCipher(G, 3))
text = elgamal.send("Meet at noon.", A.value)   # encrypt to Alice's public key
elgamal.receive(text, a)                        # 'Meet at noon.'
```

The same ciphers take any group. `Zn(n)` is the numbers mod n under addition, where ElGamal is easy to break.

### Breaking things

```python
cp.factor(8051)                       # a factor: 83 or 97
cp.factor_quadratic_sieve(300000000580000000019)   # 10000000019 or 30000000001
cp.dlog(2, 57, 101)                   # 65: 2^65 = 57 mod 101
H = cp.ZpStar(1000003)
cp.dlog(2, H.power(2, 4321), H)       # 4321, in any group
cp.dlog(7, 861, cp.Zn(1000))          # 123: 7 * 123 = 861 mod 1000
```

### More

- [Factoring and discrete logs](examples/factoring-and-discrete-logs.ipynb): every method, the front doors `cp.factor`, `cp.factorize`, `cp.dlog`, and index calculus in two steps. [Open in Colab](https://colab.research.google.com/github/EricESeverson/cryspy/blob/main/examples/factoring-and-discrete-logs.ipynb)
- [Visualizers](visualizers/): the interactive pages from the course website.

## Tests

```
pip install pytest
pytest
```
