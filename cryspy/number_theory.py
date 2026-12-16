"""Number theory primitives."""
import random


def _gcd(a: int, b: int) -> int:
    """gcd of two integers, by the Euclidean algorithm (a loop)."""
    while b != 0:
        a, b = b, a % b
    return a


def gcd_recursive(a: int, b: int) -> int:
    """gcd of two integers, by the Euclidean algorithm, written recursively.

    The board version, kept as example code. Nothing else in cryspy calls it:
    Python stops a recursion after about 1000 calls, and the Euclidean
    algorithm takes about 0.58 steps per bit, so this raises RecursionError
    on numbers of roughly 1700 bits and up. gcd() uses the loop instead.

    Args:
        a, b: nonnegative integers.

    Returns:
        The gcd of a and b.
    """
    if b == 0: return a
    return gcd_recursive(b, a % b)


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
    while v[1] != 0:
        q, r = divmod(u[1], v[1])
        u, v = v, (u[0] - q*v[0], r)    # w = u - q v
    return u


def vgcd_recursive(u: tuple[int, int], v: tuple[int, int]) -> tuple[int, int]:
    """vgcd, written recursively: the board version, kept as example code.

    Same steps and answer as vgcd(). Nothing else in cryspy calls it, because
    it raises RecursionError on numbers of roughly 1700 bits and up (see
    gcd_recursive).

    Args:
        u, v: pairs (c, r).

    Returns:
        The last pair whose second entry is not 0.
    """
    if v[1] == 0: return u
    q, r = divmod(u[1], v[1])
    w = (u[0] - q*v[0], r)    # w = u - q v
    return vgcd_recursive(v, w)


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
    """The integer square root: floor(sqrt(n)), with no floats.

    Args:
        n: a nonnegative integer

    Returns:
        The biggest r with r^2 <= n.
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
def factor_trial(n: int) -> int:
    """Find a factor of n by trial division: the smallest prime factor.

    Args:
        n: an integer, at least 2

    Returns:
        The smallest prime factor of n (so n itself when n is prime).
    """
    r = isqrt(n)
    d = 2
    while d <= r:
        if n % d == 0:
            return d
        d += 1
    return n


# Trial division all the way to isqrt(n). Kept for comparison with factorize.
def factorize_trial(n: int) -> dict[int, int]:
    """Find the prime factorization of n, by trial division.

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
    """Euler's totient: how many of 1, ..., n are relatively prime to n.

    Args:
        n: a positive integer

    Returns:
        The product of p^(e - 1) (p - 1) over the prime powers p^e of n.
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
    """Is g a generator mod p, so that its powers give every nonzero number mod p?

    Args:
        g: the candidate
        p: a prime
        factorization: factorize(p - 1), if already known

    Returns:
        True when g^((p - 1)/q) is not 1 mod p for every prime q of p - 1.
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
    """The primes up to n, by the sieve of Eratosthenes.

    Args:
        n: an integer, at least 1

    Returns:
        Every prime p with p <= n, smallest first.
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
def is_prime_proof(n: int) -> bool:
    """
    returns true iff n is prime (a proof; slow when n - 1 is hard to factor)
    """
    if n < 2:
        return False
    # check small prime factors, in one loop over SMALL_PRIMES
    for p in SMALL_PRIMES:
        if n % p == 0:
            return n == p

    # assume this is prime
    factorization = factorize_trial(n - 1)
    for g in range(2, n):
        if pow(g, n - 1, n) != 1:
            return False
        if is_gen(g, n, factorization):
            return True
    return False


# ---------------------------------------------------------------------------
# Miller-Rabin and Pollard rho (2.1.B, 2.2.A).
# ---------------------------------------------------------------------------

def is_prime_miller_rabin(n: int, k: int = 100) -> bool:
    """Runs Miller-Rabin primality test on n

    Args:
        n: integer
        k: number of trial rounds; 100 by default

    Returns:
        Boolean value estimating whether n is prime
    """
    if n < 2:
        return False
    elif n % 2 == 0:
        return n == 2

    exp = n - 1
    d = 0
    # remove trailing zeroes
    while exp & 1 == 0:
        exp >>= 1
        d += 1

    # catches M-R fails
    for _ in range(k):
        if not _mr(n, random.randint(2, n - 1), exp, d):
            return False
    return True  # probably prime


def _mr(n: int, a: int, exp: int, d: int) -> bool:
    """Miller-Rabin primality test for a single a

    Args:
        n: integer
        a: integer
        exp: odd part of n - 1
        d: number of factors of 2 removed from n - 1

    Returns:
        M-R test result for this a
    """
    p = pow(a, exp, n)
    if p == 1:
        return True
    # construct the rest of the powers by repeated squaring
    for _ in range(d - 1):
        if p == n - 1:
            return True
        elif p == 1:
            return False
        p *= p
        p %= n
    # do the same checks a final time
    if p == n - 1:
        return True
    return False  # FLT fails


is_prime = is_prime_miller_rabin


def factor_rho(n: int) -> int:
    """Finds a factor of n by Pollard rho, iterating x -> x^2 + c mod n.

    Retries with a new c and seed when the tortoise meets the hare.

    Args:
        n: a composite number (on a prime, rho can keep retrying for a long
            time; factor() checks is_prime first)

    Returns:
        A factor of n bigger than 1.
    """
    add = 1
    seed = random.randint(0, n)
    while (factor := _rho(n, add, seed)):
        # we might get unlucky with our seed/add value
        if factor != -1:
            return factor
        add += 1
        seed = random.randint(0, n)


def _rho(n: int, add: int, seed: int) -> int:
    """One rho walk from seed; returns a factor, or -1 if the walk collides."""
    it = _iter(add, n)
    tortoise = seed
    hare = it(seed)
    while gcd(tortoise - hare, n) == 1:
        tortoise = it(tortoise)
        hare = it(it(hare))
    if tortoise == hare:
        return -1
    return gcd(tortoise - hare, n)


def _iter(add, n):
    """The rho step x -> x^2 + add mod n."""
    return lambda x: (x ** 2 + add) % n


# Known bugs: never returns when n = 2 mod 4 (no such n is a difference of
# two squares), and returns 1 when n is prime, after about n / 2 steps.
def factor_diff_squares(n: int) -> int:
    """Finds a factor of n as x - y, where n = x^2 - y^2.

    Starts at x = isqrt(n) and counts x up until x^2 - n is a square, so it
    is fast when n has two factors close to sqrt(n).

    Args:
        n: an odd composite number (see the comment above for what happens
            otherwise)

    Returns:
        x - y, a factor of n.
    """
    x = isqrt(n)
    while not (isqrt(x**2 - n)**2 == x**2 - n):
        x += 1
    y = isqrt(x**2 - n)
    return x - y


def _iroot(n: int, k: int) -> int:
    """The integer k-th root of n: the biggest r with r^k <= n."""
    lo, hi = 0, 1 << (n.bit_length() // k + 1)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if mid ** k <= n:
            lo = mid
        else:
            hi = mid - 1
    return lo


def _rho_steps(n: int, steps: int) -> int | None:
    """Pollard rho (x -> x^2 + 1), giving up after this many steps."""
    tortoise = hare = 2
    for _ in range(steps):
        tortoise = (tortoise * tortoise + 1) % n
        hare = (hare * hare + 1) % n
        hare = (hare * hare + 1) % n
        d = gcd(tortoise - hare, n)
        if d == n:
            return None
        if d > 1:
            return d
    return None


def factor(n: int) -> int:
    """Find a factor of n, choosing the method by the size of n.

    In order: trial division by the primes below 10000; if what is left is
    prime, n is prime; a perfect power m^k gives m; below 10^20, Pollard rho;
    above that, a short run of p - 1 and of rho (quick when n has a smooth
    or small factor), then the quadratic sieve (factor_qs_fast).

    Every method also has its own name: factor_trial, factor_rho,
    factor_p_minus_1, factor_quadratic_sieve, factor_qs_fast, ...

    Args:
        n: an integer, at least 2

    Returns:
        A factor d of n with 1 < d < n, or n itself when n is prime.

    Raises:
        ValueError: if n is too big for the quadratic sieve (see
            cryspy.speedups.MAX_B)
    """
    for p in SMALL_PRIMES:
        if n % p == 0:
            return p
    if is_prime(n):
        return n
    for k in range(2, n.bit_length()):
        r = _iroot(n, k)
        if r < 2:
            break
        if r ** k == n:
            return r
    if n < 10 ** 20:
        return factor_rho(n)
    from .factoring import factor_p_minus_1
    from .speedups import factor_qs_fast
    d = factor_p_minus_1(n, bound=10 ** 4) or _rho_steps(n, 10 ** 5) or factor_qs_fast(n)
    return d if d else factor_rho(n)


# Small primes by trial division, then split what is left with factor(),
# checking each piece with Miller-Rabin.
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
    if n < 2:
        return factors
    for p in SMALL_PRIMES:
        while n % p == 0:
            factors[p] = factors.get(p, 0) + 1
            n //= p
    pieces = [n] if n > 1 else []
    while pieces:
        m = pieces.pop()
        if is_prime(m):
            factors[m] = factors.get(m, 0) + 1
        else:
            d = factor(m)
            pieces += [d, m // d]
    return dict(sorted(factors.items()))


# Possible improvement: a faster version (for example, skip even numbers).
def next_prime(n: int) -> int:
    """The smallest prime bigger than n.

    Args:
        n: an integer

    Returns:
        The first of n + 1, n + 2, ... that is_prime accepts.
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
