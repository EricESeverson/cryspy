# 2.2.A Team Bob
import cryspy as cp

def find_key(e, mod):
    phi = cp.totient(mod)
    return cp.mult_inverse(e, phi)

def find_key(e, mod, factors: list[int]):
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
