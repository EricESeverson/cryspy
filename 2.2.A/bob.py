# 2.2.A Team Bob
import cryspy as cp
import random

def find_key(e, mod):
    phi = cp.totient(mod)
    return cp.mult_inverse(e, phi)

def find_key_from_factors(e, mod, factors: list[int]):
    phi = 1
    for i in factors:
        phi *= i-1
    phi = int(phi)
    return cp.mult_inverse(e, phi)


class MyRSA(cp.RSACipher):
    """
    def decrypt(self, num, key):
        if type(key) == int:
            phi = cp.totient(self.mod)

        key_inv = cp.mult_inverse(key, phi)
        return pow(num, key_inv, self.mod)
    """

    def decrypt(self, num, decrypt_key):
       return pow(num, decrypt_key, self.mod)


def miller_rabin_iter(n, a):
    exp_bits = bin(n-1)[2:]
    cur = 1
    sqrt = None

    for i in exp_bits:
        cur *= cur
        if i == '1':
            cur *= a

        cur %= n

        if (cur != 1) or (i == '1'):
            sqrt = cur

    if cur != 1:
        return False

    return sqrt in (1, n-1)  


def miller_rabin(n, iters=100):
    if n <= 2:
        return n == 2

    if (n%2) == 0:
        return False

    for _ in range(iters):
        a = random.randint(2, n-1)
        if not miller_rabin_iter(n, a):
            return False
    return True

def get_quad_step(mod):
   return lambda x: (x ** 2 + 1)%mod


def factor_rho(n):
    step = get_quad_step(n)
    a = random.randint(2, n-1)


    fast = step(a)
    slow = a

    while True:
        g = cp.gcd(fast-slow, n)
        if g != 1:
            if g == n:
                return factor_rho(n)
            return g

        fast = step(step(fast))
        slow = step(slow)
