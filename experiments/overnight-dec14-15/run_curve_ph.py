"""Pohlig-Hellman on the original curve walk, reusing verified point orders."""
import argparse
from datetime import datetime
import json
from pathlib import Path
from random import Random
import signal
import sys
from time import monotonic

from run_walk import curve_case, search, time_limit, TimeLimit, alarm_handler
from run_curve_orders import measure


def solve(base, target, order, factors, identity, combine, scale, key, search_fn=search):
    # Lift one digit at a time, then combine coprime residues by CRT.
    answer = 0
    for q, exponent in factors.items():
        generator = scale(base, order//q)
        if generator == identity:
            raise ValueError("Point order is too large")
        value, place = 0, 1
        for _ in range(exponent):
            residual = combine(target, scale(base, -value))
            digit_target = scale(residual, order//(place*q))
            digit, _, _ = search_fn(generator, digit_target, identity, combine, scale, key, q, 131072)
            value += digit*place
            place *= q
        cofactor = order//place
        answer += value*cofactor*pow(cofactor, -1, place)
    return answer % order


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source', type=Path)
    cli.add_argument('output', type=Path)
    cli.add_argument('stop_at', type=datetime.fromisoformat)
    cli.add_argument('--orders', type=Path, nargs='+', default=[])
    cli.add_argument('--parameters', type=int, nargs='+', required=True)
    cli.add_argument('--seconds-per-case', type=float, default=60)
    cli.add_argument('--batch', action='store_true', help='batch curve additions and use signed baby steps')
    args = cli.parse_args()
    from curve_batches import search_batched
    sys.path.insert(0, str(args.source.resolve()))
    from cryspy.number_theory import factorize
    signal.signal(signal.SIGALRM, alarm_handler)
    known = {}
    for path in args.orders:
        with path.open() as rows:
            for line in rows:
                if not line.endswith('\n'):
                    break
                row = json.loads(line)
                if 'point_order' in row and (row['status'] == 'verified' or row.get('phase') in ('factor_order','dlog')):
                    known[row['parameter']] = row
    with args.output.open('x', buffering=1) as log:
        for d in args.parameters:
            limit = min(args.seconds_per_case, (args.stop_at-datetime.now()).total_seconds())
            if limit <= 0:
                break
            start = monotonic()
            row = dict(parameter=d, method='Pohlig-Hellman', reused_order=d in known)
            phase = 'point_order'
            try:
                record = known.get(d) or measure(d, limit, 131072, args.batch)
                if 'point_order' not in record:
                    raise TimeLimit
                row['order_run_seconds'] = record.get('order_run_seconds',record['seconds'])
                row['batched'] = args.batch
                phase = 'setup'
                with time_limit(limit-(monotonic()-start)):
                    info, base, identity, add, scale, key, bound, _ = curve_case(d)
                    order = int(record['point_order'])
                    if info['p'] != record['p'] or info['base'] != record['base'] or scale(base,order) != identity:
                        raise ValueError('Order record does not match the walk')
                    secret = Random(31077+d).randrange(1, bound)
                    target = scale(base, secret)
                    row.update(info, target=key(target), point_order=str(order))
                    t = monotonic()
                    phase = 'factor_order'
                    factors = factorize(order)
                    row['order_factors'] = factors
                    phase = 'dlog'
                    found = solve(base, target, order, factors, identity, add, scale, key,
                                  search_batched if args.batch else search)
                    if scale(base, found) != target or found != secret % order:
                        raise ValueError('Wrong logarithm')
                    row.update(status='verified', exponent_matches=found==secret,
                               solve_seconds=round(monotonic()-t, 6))
            except TimeLimit:
                row.update(status='timeout', phase=phase)
            row['seconds'] = round(monotonic()-start, 6)
            log.write(json.dumps(row)+'\n')
            print(d, row['status'], row['seconds'], flush=True)


if __name__ == '__main__':
    main()
