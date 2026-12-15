"""Small polynomial index calculus for binary fields of prime group order.

A bit at position i encodes x^i. The generator is x and the field modulus
is x^d + h, over GF(2). The linear system is modulo 2^d-1 (assumed prime).
"""
from random import Random


def remainder(a, b):
    while a.bit_length() >= b.bit_length():
        a ^= b << (a.bit_length()-b.bit_length())
    return a


def multiply(a, b):
    result = 0
    while b:
        bit = b & -b
        result ^= a << (bit.bit_length()-1)
        b ^= bit
    return result


def power(a, k, modulus):
    result = 1
    while k:
        if k & 1:
            result = remainder(multiply(result, a), modulus)
        a = remainder(multiply(a, a), modulus)
        k >>= 1
    return result


def quotient(a, b):
    q = 0
    while a.bit_length() >= b.bit_length():
        shift = a.bit_length()-b.bit_length()
        q ^= 1 << shift
        a ^= b << shift
    assert not a
    return q


def factor_base(bound):
    primes = []
    for f in range(2, 1 << (bound+1)):
        if all(remainder(f, p) for p in primes if 2*(p.bit_length()-1) < f.bit_length()):
            primes.append(f)
    return primes


class Smooth:
    def __init__(self, bound):
        self.base = factor_base(bound)
        # A polynomial of degree <= 31 fits in four bytes. Remainder
        # is linear over GF(2), so combine four tiny precomputed tables.
        self.tables = []
        for p in self.base:
            self.tables.append([[remainder(i << shift, p) for i in range(256)]
                                for shift in (0, 8, 16, 24)])

    def __call__(self, a):
        if not a:
            return None
        result = []
        for i, p in enumerate(self.base):
            if a == 1:
                return result
            if p.bit_length() > a.bit_length():
                return None
            t0, t1, t2, t3 = self.tables[i]
            while a != 1:
                if a >> 32:
                    r = remainder(a,p)
                else:
                    r = t0[a & 255] ^ t1[(a >> 8) & 255] ^ t2[(a >> 16) & 255] ^ t3[a >> 24]
                if r:
                    break
                result.append(i)
                a = quotient(a, p)
        return result if a == 1 else None


def fractions(target, modulus, max_trials):
    """Split shifted targets into two lower degree polynomials by Euclid."""
    d = modulus.bit_length()-1
    n = (1 << d)-1
    rng = Random(71231+d+target)
    shift = rng.randrange(n)
    current = remainder(multiply(target, power(2,shift,modulus)),modulus)
    h = modulus ^ (1 << d)
    for trial in range(1,max_trials+1):
        # Advance by d powers of x using the sparse field modulus.
        shift = (shift+d) % n
        current = remainder(multiply(current,h),modulus)
        a = current
        old, b, prev = modulus, 1, 0
        while a.bit_length()-1 > d//2:
            j = old.bit_length()-a.bit_length()
            old ^= a << j
            prev ^= b << j
            if old.bit_length() < a.bit_length():
                old, a = a, old
                prev, b = b, prev
        yield trial, shift, a, b


def precompute(modulus, bound, max_trials=500000):
    n = (1 << (modulus.bit_length()-1))-1
    smooth = Smooth(bound)
    size = len(smooth.base)
    pivots = {0: [1]+[0]*(size-1)+[1]}
    relations = 0
    for trials, shift, a, b in fractions(1, modulus, max_trials):
        left = smooth(a)
        if left is None:
            continue
        right = smooth(b)
        if right is None:
            continue
        relations += 1
        row = [0]*size+[shift]
        for i in left:
            row[i] += 1
        for i in right:
            row[i] -= 1
        for i in range(size):
            if not row[i]:
                continue
            if i not in pivots:
                inverse = pow(row[i], -1, n)
                pivots[i] = [v*inverse % n for v in row]
                break
            q = row[i]
            row = [(v-q*w) % n for v,w in zip(row,pivots[i])]
        if len(pivots) == size:
            logs = [0]*size
            for j in reversed(range(size)):
                r = pivots[j]
                logs[j] = (r[-1]-sum(v*t for v,t in zip(r,logs))) % n
            if any(power(2,e,modulus)!=p for p,e in zip(smooth.base,logs)):
                raise ArithmeticError('factor base verification failed')
            return smooth, logs, trials, relations
    raise ValueError(f'Only {len(pivots)}/{size} pivots after {trials} pairs')


def individual(target, modulus, smooth, logs, max_trials=100000):
    n = (1 << (modulus.bit_length()-1))-1
    for trial, shift, a, b in fractions(target, modulus, max_trials):
        top = smooth(a)
        if top is None:
            continue
        bottom = smooth(b)
        if bottom is None:
            continue
        answer = (sum(logs[i] for i in top)-sum(logs[i] for i in bottom)-shift) % n
        if power(2,answer,modulus)!=target:
            raise ArithmeticError('target verification failed')
        return answer, trial
    raise ValueError('No smooth target representation within budget')
