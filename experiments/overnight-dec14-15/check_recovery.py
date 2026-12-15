"""Check an observed GGH transition with exact independent projection tests."""
from fractions import Fraction
import json
from run_recovery import make_case, orthogonalize, nearest_plane, dot
from integer_lll import reduce_basis


def check(d, seed, samples):
    public, cases, _ = make_case(d,seed,samples)
    basis, swaps = reduce_basis(public)
    # Recompute from scratch. No determinant or mu from the reducer is reused.
    gs = orthogonalize(basis)
    for k in range(1,d):
        assert all(abs(x)<=Fraction(1,2) for x in gs.coefficients[k])
        assert gs.norms[k] >= (Fraction(99,100)-gs.coefficients[k][-1]**2)*gs.norms[k-1]
    outcomes = []
    for i,(target,planted,private) in enumerate(cases):
        if not private:
            continue
        noise = [x-y for x,y in zip(target,planted)]
        projections = [abs(dot(noise,v)/norm) for v,norm in zip(gs.vectors,gs.norms)]
        # Translation by the planted lattice point does not change a rounding
        # decision away from ties. A projection over 1/2 guarantees a miss.
        assert Fraction(1,2) not in projections
        answer = nearest_plane(target,basis,gs)
        assert nearest_plane(planted,basis,gs) == planted
        assert (answer==planted) == (max(projections)<Fraction(1,2))
        outcomes.append(dict(index=i, recovered=answer==planted,
                             max_projection=float(max(projections)),
                             planted_distance_squared=dot(noise,noise),
                             returned_distance_squared=sum((a-b)**2 for a,b in zip(target,answer))))
    return dict(dimension=d,seed=seed,swaps=swaps,lll_verified=True,points=outcomes)


if __name__=='__main__':
    print(json.dumps(check(112,0,12)))
