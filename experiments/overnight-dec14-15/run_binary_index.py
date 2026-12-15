"""Compare polynomial index calculus to packed BSGS on Riley's prime-order cases."""
import argparse
import json
from math import isqrt
from pathlib import Path
from random import Random
import sys
from time import monotonic

from binary_index import precompute, individual, multiply, remainder, power
from run_walk import field_case


def packed_search(target, modulus):
    d = modulus.bit_length()-1
    n = (1 << d)-1
    width = min(131072, isqrt(n)+1)
    babies = {}
    v = 1
    for j in range(width):
        babies[v] = j
        v <<= 1
        if v >> d:
            v ^= modulus
    stride = power(2,n-width,modulus)
    tables = [[remainder(multiply(j << k, stride),modulus) for j in range(256)]
              for k in range(0,d,8)]
    v = target
    for i in range((n+width-1)//width):
        if v in babies:
            return i*width+babies[v], i+1
        acc = 0
        for table in tables:
            acc ^= table[v & 255]
            v >>= 8
        v = acc
    raise ArithmeticError('No log found')


def run(d, bound, count, log):
    start = monotonic()
    info, base, _, _, scale, key, n, _ = field_case(d)
    if info['base'] != 2 or info['order_factors'] != {n:1}:
        raise ValueError('Requires a prime group order and generator x')
    modulus = sum(1 << i for i in info['modulus_terms'])
    setup = monotonic()-start
    t = monotonic()
    smooth, logs, pairs, relations = precompute(modulus,bound)
    build = monotonic()-t
    for index in range(count):
        secret = Random(31077+d+1000*index).randrange(1,n)
        target = scale(base,secret)
        encoded = sum(c << j for j,c in enumerate(key(target)))
        t = monotonic()
        found, attempts = individual(encoded,modulus,smooth,logs)
        solve = monotonic()-t
        if found != secret or key(scale(base,found)) != key(target):
            raise ArithmeticError('Riley field verification failed')
        row = dict(info, method='polynomial index calculus', status='verified',
                   target_index=index, target=key(target), bound_degree=bound,
                   base_size=len(logs), pairs=pairs, relations=relations,
                   setup_seconds=setup, precompute_seconds=build, solve_seconds=solve,
                   target_trials=attempts, reused_table=index>0)
        if index == 0:
            width = min(131072,isqrt(n)+1)
            row['expected_giant_steps_for_this_target'] = secret//width+1
            if d <= 31:
                t = monotonic()
                other, steps = packed_search(encoded,modulus)
                row['packed_bsgs_seconds'] = monotonic()-t
                if other != found or steps != row['expected_giant_steps_for_this_target']:
                    raise ArithmeticError('Packed BSGS disagreement')
        log.write(json.dumps(row)+'\n')
        print(d,index,round(build,4),round(solve,5),row.get('packed_bsgs_seconds'),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--targets', type=int, default=5)
    parser.add_argument('--degrees', default='31:5,61:10')
    args = parser.parse_args()
    sys.path.insert(0,str(args.source.resolve()))
    with args.output.open('x',buffering=1) as log:
        for spec in args.degrees.split(','):
            d,b = (int(x) for x in spec.split(':'))
            run(d,b,args.targets,log)
