| function | biggest general input solved | biggest special-shape input solved |
|---|---|---|
| `factor` | **55 bits** in 5.0 s | 227 bits in 5.3 s (one small factor: p 28 bits, q 200 bits) |
| `factor_diff_squares` | **55 bits** in 679 ms | 2048 bits in 1 ms (close primes: 2048 bits, q - p about 2^10) |
| `factor_lehmer_sieve` | **63 bits** in 37.1 s | 2048 bits in 24 ms (close primes: 2048 bits, q - p about 2^10) |
| `factor_rho` | **95 bits** in 24.0 s | 255 bits in 25.8 s (puzzles: puzzle 6 (n6)) |
| `factor_p_minus_1` | **80 bits** in 447 ms | 1024 bits in 224 ms (smooth p - 1: 1024 bits, biggest prime in p - 1 ~10^3) |
| `factor_dixon` | **69 bits** in 3.0 min | 219 bits in 63 ms (one small factor: p 20 bits, q 200 bits) |
| `factor_dixon_near_sqrt` | **105 bits** in 6.4 min | no bigger |
| `factor_quadratic_sieve` | **164 bits** in 19.0 min | no bigger |
| `dlog_slow` | **28 bits** in 7.8 s | 256 bits in 5 ms (g of small order: 256 bits, g of 16-bit prime order) |
| `dlog_split` | **24 bits** in 2.0 s | 256 bits in 56 ms (smooth p - 1: 256 bits, p - 1 has primes < 1000) |
| `dlog_window` | **48 bits** in 46.1 s | no bigger |
| `dlog_pohlig_hellman_recursive` | **48 bits** in 23.6 s | 1024 bits in 710 ms (smooth p - 1: 1024 bits, p - 1 has primes < 1000) |
| `dlog_pohlig_hellman_iterative` | **48 bits** in 31.9 s | 1024 bits in 1.0 s (smooth p - 1: 1024 bits, p - 1 has primes < 1000) |
| `dlog_rho` | **48 bits** in 1.6 s | 256 bits in 10 ms (g of small order: 256 bits, g of 16-bit prime order) |
| `dlog_index_calculus` | **64 bits** in 8.0 min | no bigger |
