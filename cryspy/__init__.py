"""cryspy: the class library for Mathematical Cryptography, Block 2, 2026."""

__version__ = "0.8.0"

from .aes import AESCipher, SimplifiedAESCipher, derive_key
from .finite_field import FieldStar, FiniteField, Polynomial
from .ciphers import (AdditionCipher, AffineCipher, Cipher, ElGamalCipher,
                      ExponentiationCipher, GroupCipher, GroupPowerCipher,
                      MultiplicationCipher, PowerCipher, RSACipher,
                      find_key, find_key_from_factors)
from .compression import CompressionEncoder, TextCompressionEncoder
from .elliptic import EllipticCurve, EllipticPoint, lift_x, sqrt_mod
from .encoders import Encoder, TextEncoder
from .number_theory import (crt, factor, factor_diff_squares, factor_rho, factor_trial,
                            factorize, factorize_trial, find_gen, find_gens, gcd,
                            gcd_recursive, is_gen, is_prime, is_prime_miller_rabin,
                            is_prime_proof, isqrt, lcm, mult_inverse, next_prime,
                            next_relatively_prime, primes_under, totient, vgcd,
                            vgcd_recursive)
from .factoring import (L, factor_dixon, factor_dixon_near_sqrt, factor_lehmer_sieve,
                        factor_p_minus_1, factor_quadratic_sieve, is_smooth)
from .discrete_log import (dlog, dlog_index_calculus, dlog_pohlig_hellman_iterative,
                           dlog_pohlig_hellman_recursive, dlog_rho, dlog_slow,
                           dlog_slowest, dlog_split, dlog_window, index_calculus_descent,
                           index_calculus_table, order_of)
from .speedups import (dlog_from_table, dlog_index_calculus_fast, factor_qs_fast, index_calculus_descent_fast,
                       index_calculus_table_fast, is_smooth_fast)
from .stack import Blocker, CryptoStack
# The group classes are flat (cp.ZpStar); the dlogs written for every group
# stay in their module (cp.group_dlog.dlog_rho), since dlog_rho and friends
# already name the versions mod p.
from .groups import Element, Group, Zn, ZpStar
from .spaces import Bytes, Pair, Space
from . import discrete_log, factoring, group_dlog, group_protocols, groups, spaces, speedups
