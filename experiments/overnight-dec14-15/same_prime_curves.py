"""Selected curves at the original d=27 prime. Confirm orders independently."""
import json
from math import isqrt, prod
from pathlib import Path
from random import Random
from time import monotonic
import sys

from curve_batches import search_batched
from run_curve_ph import solve

P = 10**27 + 103
# Class-number-one j-invariants. These give candidates, not an order oracle.
J = {19:-96**3, 28:255**3, 43:-960**3, 163:-640320**3}


# For -427, take a root of the degree-two class polynomial mod P.
# These integer coefficients come from the sum and product of the two
# j-values at (-1 + i*sqrt(427)/a)/2, a = 1 and 7.
S = -15611455512523783919812608000
T = 155041756222618916546936832000000
J[427] = (S + pow(S*S-4*T,(P+1)//4,P))*pow(2,-1,P)%P
assert (J[427]**2-S*J[427]+T)%P == 0


def trace_candidate(D):
    # Cornacchia's algorithm for t^2 + D*y^2 = 4p.
    root = pow(-D,(P+1)//4,P)
    for k in range(4):
        a,b = 4*P,root+k*P
        if (b*b+D)%a:
            continue
        while b*b > 4*P:
            a,b = b,a%b
        y = isqrt((4*P-b*b)//D)
        if b*b+D*y*y == 4*P:
            return b
    raise ValueError(D)


def fixture(D, sign):
    from cryspy import EllipticPoint
    from cryspy.number_theory import factorize
    order = P+1+sign*trace_candidate(D)
    factors = factorize(order)
    if prod(q**e for q,e in factors.items()) != order:
        raise ValueError('incomplete factorization')
    j = J[D]
    c = j*pow(1728-j,-1,P)%P
    for twist in [1,-1]:
        a,b = 3*c%P,2*c*twist%P
        assert (4*a**3+27*b*b)%P
        for x in range(128):
            u = (x**3+a*x+b)%P
            y = pow(u,(P+1)//4,P)
            if not y or y*y%P != u:
                continue
            g = EllipticPoint(x,min(y,P-y),a,b,P)
            if not (order*g).is_infinity():
                break
            if any(((order//q)*g).is_infinity() for q in factors):
                continue
            # Point order is exact. Its only multiple in the Hasse interval
            # is itself, so this also certifies the whole curve order.
            assert abs(order-P-1)<=isqrt(4*P) and 2*order>P+1+isqrt(4*P)
            return g,order,factors
    return None


def main():
    sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
    with Path(sys.argv[2]).open('x',buffering=1) as out:
        cases = [(427,-1)] if '--long' in sys.argv else [(163,1),(19,-1),(28,1),(28,-1),(43,-1)]
        for D,sign in cases:
            t=monotonic()
            case=fixture(D,sign)
            if case is None:
                print(D,sign,'no full generator in sample',flush=True)
                continue
            g,n,factors=case
            secret=Random(31077+27).randrange(1,P+1+isqrt(4*P))
            target=secret*g
            print("starting log", D, n, factors,flush=True)
            start=monotonic()
            answer=solve(g,target,n,factors,0*g,lambda a,b:a+b,lambda a,k:k*a,
                         lambda a:(a.X,a.Y),search_batched)
            elapsed=monotonic()-start
            if answer*g!=target or answer!=secret%n:
                raise ArithmeticError('log mismatch')
            row=dict(parameter=27,p=str(P),a=g.a,b=g.b,base=[g.X,g.Y],target=[target.X,target.Y],
                     discriminant=-D,sign=sign,point_order=str(n),order_factors=factors,
                     largest_factor=max(factors),method='batched Pohlig-Hellman',
                     setup_seconds=start-t,solve_seconds=elapsed,status='verified')
            out.write(json.dumps(row)+'\n')
            print(D,sign,n,max(factors),round(elapsed,4),flush=True)


if __name__=='__main__':
    main()
