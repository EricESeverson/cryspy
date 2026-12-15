"""Bounded Pohlig-Hellman on squarefree binary-field orders from the walk."""
from math import isqrt, prod
from pathlib import Path
from random import Random
import json
import sys
from time import monotonic

from binary_index import multiply, power, remainder
from run_walk import field_case


def pack(element):
    return sum(c << j for j,c in enumerate(element.coeffs))


def times_fixed(a, modulus):
    # Multiplication by a fixed field element is linear over the bit vector.
    tables = []
    for shift in range(0,modulus.bit_length()-1,8):
        table = [0]
        for bit in range(8):
            column = remainder(a << (shift+bit),modulus)
            table += [v ^ column for v in table]
        tables.append(table)
    def times(value):
        result = 0
        for table in tables:
            result ^= table[value & 255]
            value >>= 8
        return result
    return times


def log_prime(g, target, q, modulus):
    width = min(isqrt(q)+1,131072)
    baby = times_fixed(g,modulus)
    table = {}
    x = 1
    for j in range(width):
        table[x] = j
        x = baby(x)
    giant = times_fixed(power(g,(-width)%q,modulus),modulus)
    x = target
    for i in range((q+width-1)//width):
        j = table.get(x)
        if j is not None:
            return (i*width+j)%q, i+1
        x = giant(x)
    raise ValueError('Missing subgroup log')


def measure(d):
    start = monotonic()
    info, base, _, _, scale, key, n, _ = field_case(d)
    primes = list(info['order_factors'])
    if prod(primes)!=n:
        raise ValueError('Expected a squarefree order')
    secret = Random(31077+d).randrange(1,n)
    target = scale(base,secret)
    modulus = sum(1 << i for i in info['modulus_terms'])
    t = monotonic()
    answer = steps = 0
    for q in primes:
        m = n//q
        g = power(pack(base),m,modulus)
        h = power(pack(target),m,modulus)
        residue, count = log_prime(g,h,q,modulus)
        steps += count
        answer += residue*m*pow(m,-1,q)
    answer %= n
    elapsed = monotonic()-t
    if key(scale(base,answer)) != key(target) or answer != secret:
        raise ArithmeticError('Riley verification failed')
    return dict(info, target=key(target), method='Pohlig-Hellman', implementation='packed-bounded',
                status='verified', exponent_matches=True, giants=steps, memory_limit=131072,
                solve_seconds=elapsed, seconds=monotonic()-start)


if __name__ == '__main__':
    sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
    with Path(sys.argv[2]).open('x',buffering=1) as log:
        for d in map(int,sys.argv[3:]):
            row=measure(d)
            log.write(json.dumps(row)+'\n')
            print(d,row['seconds'],row['giants'],flush=True)
