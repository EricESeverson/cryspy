"""Number theory primitives."""


def _gcd(a: int, b: int) -> int:
    """gcd of two integers, by the Euclidean algorithm."""
    if b == 0: return a
    return _gcd(b, a % b)


# gcd() = 0 and lcm() = 1.
def gcd(*args: int) -> int:
    """Returns the gcd of all arguments.

    Args:
        *args: integers to take gcd of

    Returns:
        An integer which is the gcd of all args.
    """
    g = 0
    for x in args:
        g = _gcd(g, abs(x))
    return g


def lcm(*args: int) -> int:
    """Returns the lcm of all arguments.

    Args:
        *args: integers to take lcm of

    Returns:
        An integer which is the lcm of all args.
    """
    l = 1
    for x in args:
        l = (abs(x) * l) // _gcd(abs(x), l)
    return l


def crt(*args: tuple[int, int]) -> tuple[int, int]:
    """Solves x = a_i mod m_i for every pair (a_i, m_i) at once.

    The mods do not need to be relatively prime.

    Args:
        *args: pairs (a_i, m_i)

    Returns:
        a pair (x, m): the solutions are exactly the numbers that are x mod m,
        where m is the lcm of the m_i

    Raises:
        ValueError: if there is no solution
    """
    x, m = 0, 1
    for a, n in args:
        # Now works when m and n share a factor g: x + m*t = a mod n has a
        # solution t exactly when g divides a - x, and then dividing through
        # by g leaves m // g, which is invertible mod n // g.
        g = gcd(m, n)
        if (a - x) % g != 0:
            raise ValueError(f"no solution: x = {x} mod {m} and x = {a} mod {n}")
        t = (a - x) // g * mult_inverse(m // g, n // g) % (n // g)
        x, m = x + m * t, m // g * n
    return x % m, m


def vgcd(u: tuple[int, int], v: tuple[int, int]) -> tuple[int, int]:
    """The Euclidean algorithm on pairs, keeping track of a coefficient.

    Each step does w = u - q v on whole pairs, where q is the quotient of the
    second entries. So if every pair (c, r) has r = c * a mod n to start
    with, every pair along the way does too.

    Args:
        u, v: pairs (c, r).

    Returns:
        The last pair whose second entry is not 0. Its second entry is the
        gcd of the starting second entries.
    """
    if v[1] == 0: return u
    q, r = divmod(u[1], v[1])
    w = (u[0] - q*v[0], r)    # w = u - q v
    return vgcd(v, w)


def mult_inverse(a: int, n: int) -> int:
    """Returns the inverse of a mod n: the x in 0, ..., n - 1 with a * x = 1 mod n.

    Raises:
        ValueError: if a and n are not relatively prime.
    """
    gx, gy = vgcd((0, n), (1, a))
    if gy != 1: raise ValueError(f"gcd(n, a) = {gy} != 1")
    return gx % n


# Binary search. Each step of the loop halves the interval and squares a number half the
# size of n, so about (bits of n) / 2 squarings in all.
# Possible improvement for huge n: Newton's method takes far fewer steps
# (each one a big division).
def isqrt(n: int) -> int:
    """
    returns floor(n ** 0.5), but without float artifacts
    """
    # if n has L bits, floor(sqrt(n)) has (L + 1) // 2 bits, so it lies in
    # [2^(new_len - 1), 2^new_len)
    if n == 0:
        return 0
    new_len = (n.bit_length() + 1) // 2
    min = 1 << (new_len - 1)
    max = 1 << new_len
    while min < max - 1:
        mid = (min + max) // 2
        mid2 = mid ** 2
        if mid2 > n:
            max = mid
        elif mid2 < n:
            min = mid
        else:
            return mid
    return max - 1


# Trial division, stopping at isqrt(n) (computed once, not squaring d
# every step). When n is prime it returns n itself.
def factor(n: int) -> int:
    """Find a factor of n.

    Args:
        n: an integer

    Returns:
        A factor of n.
    """
    r = isqrt(n)
    d = 2
    while d <= r:
        if n % d == 0:
            return d
        d += 1
    return n


def factorize(n: int) -> dict[int, int]:
    """Find the prime factorization of n.

    If the prime factorization of n is `n = (p_1 ** e_1) * (p_2 ** e_2) ...`,
    returns the dictionary `{p_1: e_1, p_2: e_2, ... }`.

    Args:
        n: an integer

    Returns:
        A dictionary with prime factors and their exponents.
    """
    factors = {}
    d = 2
    r = isqrt(n)

    while d <= r:
        while n % d == 0:
            if d not in factors.keys():
                factors[d] = 0
            factors[d] += 1
            n = n // d
            r = isqrt(n)    # n got smaller, so its bound does too
        d += 1

    if n > 1:
        factors[n] = 1

    return factors


def totient(n: int) -> int:
    """
    returns totient value of n
    """
    factorization = factorize(n)
    # n * (1 - 1/p_1) * ... * (1 - 1/p_k)
    # substitute n = p_1^(e_1) * ... * p_k^(e_k)
    # = p_1^(e_1 - 1)(p_1 - 1) * ... * p_k^(e_k - 1)(p_k - 1)
    # Possible improvement: the formula as proved, n // p * (p - 1) for each
    # prime p, might be faster; worth timing.
    product = 1
    for prime, exp in factorization.items():
        product *= (prime ** (exp-1)) * (prime-1)
    return product


# Pass factorize(p - 1) as factorization to avoid factoring it again.
def is_gen(g: int, p: int, factorization: dict[int, int] | None = None) -> bool:
    """
    returns true iff g is a generator mod p
    """
    if pow(g, p - 1, p) != 1:
        return False
    if factorization is None:
        factorization = factorize(p - 1)
    for q in factorization.keys():
        if pow(g, (p - 1) // q, p) == 1:
            return False
    return True


def find_gen(p: int) -> int | None:
    """Find a generator of the multiplicative group mod p.

    Returns a primitive root of Z mod p.

    Args:
        p: the prime modulo value

    Returns:
        A primitive root of Z mod p
    """
    if p < 2:
        return None

    factorization = factorize(p - 1)
    for i in range(1, p):
        if is_gen(i, p, factorization):
            return i

    return None


# Building the whole list takes about p steps, too slow to ever run for a
# big p. Possible improvement: an iterator (yield) would let us loop through
# the primitive roots and stop at one we like.
def find_gens(p: int) -> list[int]:
    """
    Returns a list of multiplicative generators
    (primitive roots) within Z mod p
    """
    # finding first generator
    gen = 0
    for i in range(1, p):
        if is_gen(i, p):
            gen = i
            break

    # finding all of p's coprimes
    coprimes = [1]
    for i in range(2, p-1):
        if gcd(i, p-1) == 1:
            coprimes.append(i)

    # this produces the rest of the primitive roots
    return [pow(gen, i, p) for i in coprimes]


# Sieve of Eratosthenes.
# Possible improvement: the list takes n entries of memory. A segmented sieve
# (n numbers at a time), as an iterator, would not.
def primes_under(n: int) -> list[int]:
    """
    returns all primes less than or equal to n
    """
    max = isqrt(n)
    primes = []
    sieve = [False] * 2 + [True] * (n - 1)
    for i in range(2, max + 1):
        if sieve[i]:
            for j in range(i, n // i + 1):
                sieve[j * i] = False
            primes.append(i)

    for i in range(max + 1, n + 1):
        if sieve[i]:
            primes.append(i)

    return primes


# Built every time cryspy is imported.
# Possible improvement: tune how many small primes to keep.
SMALL_PRIMES: list[int] = primes_under(10000)


# Small primes first, then prove n prime by finding a generator.
# If the Fermat test fails for any g, n is not prime.
# Possible improvement: factorize(n - 1) runs before the first Fermat test.
# For a composite n with no small factor, one Fermat test would say "not prime" at once,
# but we first spend as long as factoring n - 1 takes. Testing first, then
# factoring, would fix this.
def is_prime(n: int) -> bool:
    """
    returns true iff n is prime
    """
    if n < 2:
        return False
    # check small prime factors, in one loop over SMALL_PRIMES
    for p in SMALL_PRIMES:
        if n % p == 0:
            return n == p

    # assume this is prime
    factorization = factorize(n - 1)
    for g in range(2, n):
        if pow(g, n - 1, n) != 1:
            return False
        if is_gen(g, n, factorization):
            return True
    return False


# Possible improvement: a faster version (for example, skip even numbers).
def next_prime(n: int) -> int:
    """
    Returns the next prime larger than n
    """
    i = n+1
    while not is_prime(i):
        i += 1
    return i


def next_relatively_prime(n: int, m: int) -> int:
    """
    Returns the next number larger than n that is relatively prime to m.
    For a power cipher mod p, next_relatively_prime(random bits, p - 1)
    turns shared random bits into a valid key.
    """
    i = n + 1
    while gcd(i, m) != 1:
        i += 1
    return i
