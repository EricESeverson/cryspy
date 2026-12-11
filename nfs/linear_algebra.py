"""Exponent vectors mod 2, and the subsets of relations that multiply to squares.

Each relation becomes a row of bits, stored as one Python int:
    bit 0                        sign of a - b*m
    next bits, one per p         exponent of p in a - b*m, mod 2
    next bits, one per (p, r)    exponent of that prime ideal, mod 2
    last bits, one per (q, s)    1 if ((a - b*s)/q) = -1
A set of rows whose XOR is 0 gives a product that is a square on the
rational side and (very likely) a square in Z[alpha].
"""


def legendre(x, q):
    """Euler's criterion: 1, -1, or 0."""
    t = pow(x, (q - 1) // 2, q)
    return -1 if t == q - 1 else t


def column_index(rat_primes, alg_pairs, chars):
    index = {-1: 0}
    for p in rat_primes:
        index[p] = len(index)
    for pr in alg_pairs:
        index[pr] = len(index)
    for qs in chars:
        index[("char",) + qs] = len(index)
    return index


def row_bits(rel, index, chars):
    bits = 0
    for p, e in rel.rational.items():
        if e % 2:
            bits ^= 1 << index[p]
    for pr, e in rel.algebraic.items():
        if e % 2:
            bits ^= 1 << index[pr]
    for q, s in chars:
        if legendre((rel.a - rel.b * s) % q, q) == -1:
            bits ^= 1 << index[("char", q, s)]
    return bits


def dependencies(rows):
    """Gaussian elimination over F_2, one row at a time.

    Each row is reduced against the pivots found so far. A row that
    reduces to 0 is a dependency; `combo` records which original rows
    were XORed together to get there. Returns a list of index lists.
    """
    pivots = {}          # leading bit -> (row, combo)
    deps = []
    for i, row in enumerate(rows):
        combo = 1 << i
        while row:
            lead = row.bit_length() - 1
            if lead not in pivots:
                pivots[lead] = (row, combo)
                break
            prow, pcombo = pivots[lead]
            row ^= prow
            combo ^= pcombo
        else:
            deps.append([j for j in range(len(rows)) if combo >> j & 1])
    return deps
