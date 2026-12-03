# 2.2.A Team Alice

import cryspy as cp
import random 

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
        if not _mr(n, random.randint(2, n-1), exp, d):
            return False

    return True # probably prime


def _mr(n: int, a: int, exp: int, d: int) -> bool:
    """Miller-Rabin primality test for singular a

    Args:
        n: integer
        a: integer
        exp: exponent, log base 2 of n-1
        d: log2((n-1)/b), or the number of trailing 0s removed

    
    Returns:
        M-R test result for particular a
    """

    p = pow(a, exp, n)

    if p == 1:
        # last step before getting to 1 was not a square
        # so we can not apply the square root thing to this
        return True

    # construct the rest of the powers by repeated squaring
    # we kind of want to check from top to bottom
    # but if check is fast
    for _ in range(d-1):
       if p == n-1: # we don't actually check a ** n-1 with this if check
           return True
           
       elif p == 1:
           return False
      
       p *= p
       p %= n

    # do the same checks a final time
    if p == n-1:
        return True

    return False # FLT fails


def factor_diff_squares(n: int) -> int:
    """
    TODO
    """
    x = cp.isqrt(n)
    while not (cp.isqrt(x**2 - n)**2 == x**2 - n):
        x += 1
    y = cp.isqrt(x**2 - n)
    return x-y


def factor_rho(n: int) -> int:
    """
    TODO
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
    """
    TODO
    """
    
    it = _iter(add, n)
    tortoise = seed
    hare = it(seed)
    
    while cp.gcd(tortoise - hare, n) == 1:
        tortoise = it(tortoise)
        hare = it(it(hare))
        
    if tortoise == hare:
        return -1
        
    return cp.gcd(tortoise - hare, n)


def _iter(add, n):
    return lambda x: (x ** 2 + add) % n





