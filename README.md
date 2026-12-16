<p align="center"><img src="assets/cryspy-logo.svg" alt="cryspy" width="400"></p>

<!-- Eric: your description of the library goes here. -->

Course website: https://eric-severson.netlify.app/cryptography/

## Install

In Colab, or anywhere with Python 3.10 or later:

```python
!pip install -q git+https://github.com/EricESeverson/cryspy@v0.8.0
import cryspy as cp
```

`@v0.8.0` pins this version, so a notebook keeps working. Leave it off for the newest code on `main`. (Outside a notebook, drop the `!`.)

## Examples

Typed at a Python prompt after `import cryspy as cp`: lines after `>>>` are what you type, the line below is what comes back. Every function has a docstring: `help(cp.crt)`.

### Number theory

```python
>>> import cryspy as cp
>>> cp.gcd(1071, 462)
21
>>> cp.mult_inverse(7, 26)          # 7 * 15 = 105 = 1 mod 26
15
>>> cp.crt((2, 3), (3, 5), (2, 7))  # x = 23 mod 105
(23, 105)
>>> cp.is_prime(2**61 - 1)
True
>>> cp.factorize(2**32 + 1)
{641: 1, 6700417: 1}
>>> cp.find_gen(101)
2
```

### A cipher, then a whole message

A cipher encrypts one number at a time. A `CryptoStack` turns text into bytes, cuts the bytes into blocks, and encrypts every block.

```python
>>> affine = cp.AffineCipher(26)
>>> affine.encrypt(7, (5, 8))       # 5 * 7 + 8 = 43 = 17 mod 26
17
>>> affine.decrypt(17, (5, 8))
7
>>> affine.encrypt(7, (13, 8))
Traceback (most recent call last):
    ...
ValueError: gcd(n, a) = 13 != 1
>>> stack = cp.CryptoStack(cp.TextEncoder(), 8, cp.AdditionCipher(256))
>>> text = stack.send("Attack at dawn", 42)
>>> stack.receive(text, 42)
'Attack at dawn'
```

### RSA

```python
>>> p, q = cp.next_prime(10**30), cp.next_prime(2 * 10**30)
>>> n, e = p * q, 65537
>>> d = cp.find_key_from_factors(e, n, [p, q])   # the private key needs p and q
>>> rsa = cp.CryptoStack(cp.TextEncoder(), None, cp.RSACipher(n))
>>> text = rsa.send("Meet at noon.", e)          # anyone can encrypt with (n, e)
>>> rsa.receive(text, d)
'Meet at noon.'
```

### Diffie-Hellman and ElGamal, in a group

`ZpStar(p)` is the nonzero numbers mod a prime under multiplication. Its elements multiply and take powers with `*` and `**`.

```python
>>> G = cp.ZpStar(2**127 - 1)
>>> g = G(3)
>>> a, b = 2024, 1215                # Alice's and Bob's secrets
>>> A, B = g ** a, g ** b            # what they send in public
>>> B ** a == A ** b                 # the shared secret
True
>>> elgamal = cp.CryptoStack(cp.TextEncoder(), None, cp.ElGamalCipher(G, 3))
>>> text = elgamal.send("Meet at noon.", A.value)   # encrypt to Alice's public key
>>> elgamal.receive(text, a)
'Meet at noon.'
```

The same ciphers take any group. `Zn(n)` is the numbers mod n under addition, where ElGamal is easy to break.

### Lattices: the GGH cipher

```python
>>> ggh = cp.GGHCipher(8)                 # messages: 8 entries, each 0..15
>>> W, private = ggh.make_keys()          # public basis W; private (V, U^-1)
>>> cp.hadamard_ratio(private[0]) > 0.9 > cp.hadamard_ratio(W)
True
>>> stack = cp.CryptoStack(cp.TextEncoder(), ggh)
>>> stack.receive(stack.send("Meet at noon.", W), private)
'Meet at noon.'
```

### Breaking things

```python
>>> cp.factor(8051)
83
>>> cp.factor_quadratic_sieve(300000000580000000019)
10000000019
>>> cp.dlog(2, 57, 101)              # 2^65 = 57 mod 101
65
>>> H = cp.ZpStar(1000003)
>>> cp.dlog(2, H.power(2, 4321), H)  # in any group
4321
>>> cp.dlog(7, 861, cp.Zn(1000))     # 7 * 123 = 861 mod 1000
123
```

### More

- [Factoring and discrete logs](examples/factoring-and-discrete-logs.ipynb): every method, the front doors `cp.factor`, `cp.factorize`, `cp.dlog`, and index calculus in two steps. [Open in Colab](https://colab.research.google.com/github/EricESeverson/cryspy/blob/main/examples/factoring-and-discrete-logs.ipynb)
- [Visualizers](visualizers/): the interactive pages from the [course website](https://eric-severson.netlify.app/cryptography/), one folder per page.
- [Assessments](assessments/): the Unit 1 and Unit 2 tests, with solutions notebooks and the code behind their figures.
- [Daily summaries](daily-summaries/): one PDF per class day.

## Tests

```
pip install pytest
pytest
```
