"""Exact LLL with incremental, fraction-free Gram-Schmidt updates."""


def reduce_basis(public_basis):
    basis = [list(v) for v in public_basis]
    # D[j] is the Gram determinant of the first j columns.
    # L[i][j] = mu[i,j] * D[j+1]. Only extend the visited prefix.
    D, L = [1], []
    k = swaps = 0
    while k < len(basis):
        if k == len(L):
            row = []
            for j in range(k+1):
                value = sum(a*b for a, b in zip(basis[k], basis[j], strict=True))
                other = row if j == k else L[j]
                for i in range(j):
                    value = (D[i+1]*value - row[i]*other[i]) // D[i]
                row.append(value)
            D.append(row.pop())
            if D[-1] <= 0:
                raise ValueError("Dependent basis")
            L.append(row)
        if k == 0:
            k = 1
            continue
        row = L[k]
        for j in range(k-1, -1, -1):
            den = D[j+1]
            if 2*abs(row[j]) <= den:
                continue
            # Nearest integer with ties to even, as in round(Fraction(...)).
            q, r = divmod(row[j], den)
            if 2*r > den or (2*r == den and q % 2):
                q += 1
            basis[k] = [a-q*b for a,b in zip(basis[k], basis[j], strict=True)]
            row[j] -= q*den
            for i in range(j):
                row[i] -= q*L[j][i]
        m = row[k-1]
        numerator = D[k-1]*D[k+1] + m*m
        if 100*numerator >= 99*D[k]**2:
            k += 1
            continue
        # An adjacent swap changes one determinant and two columns of L.
        basis[k-1], basis[k] = basis[k], basis[k-1]
        L[k-1], L[k] = row[:-1], L[k-1]+[m]
        for later in L[k+1:]:
            a, b = later[k-1], later[k]
            later[k-1] = (D[k-1]*b + m*a) // D[k]
            later[k] = (D[k+1]*a - m*b) // D[k]
        D[k] = numerator // D[k]
        swaps += 1
        k = max(1, k-1)
    return basis, swaps
