# Line profiles

Each table is one call, with the function's code and, for every line, how many times it ran and its share of that function's time. Made with the profilers' own `line_profile` helper. A run that hits its time limit still shows where its time went.

## Big inputs: where each algorithm works, and where it gives out

### `factor_p_minus_1`: 1024-bit input, solved

After 607 ms (with the profiler on).

`factor_p_minus_1(99426899...80311541) = 10166281...72658759`

```text
        hits    %  cryspy.factoring.factor_p_minus_1
                   def factor_p_minus_1(n: int, bound: int = 10**6) -> int | None:
           1    0      if n % 2 == 0:
           1    0      a = 2
       1,953    0      for k in range(2, bound):
       1,953    9          a = pow(a, k, n)                 # now a = 2^(k!) mod n
       1,953   91          d = gcd(a - 1, n)
       1,953    0          if d == n:
       1,953    0          if d > 1:
           1    0              return d

        hits    %  cryspy.number_theory._gcd
                   def _gcd(a: int, b: int) -> int:
   1,172,830    0      if b == 0: return a
   1,168,924  100      return _gcd(b, a % b)

        hits    %  cryspy.number_theory.gcd
                   def gcd(*args: int) -> int:
       1,953    0      g = 0
       5,859    0      for x in args:
       3,906  100          g = _gcd(g, abs(x))
       1,953    0      return g
```

### `factor_p_minus_1`: 128-bit input, gave up (returned None)

After 40.6 s (with the profiler on).

`factor_p_minus_1(23420696...50090811) = None`

```text
        hits    %  cryspy.factoring.factor_p_minus_1
                   def factor_p_minus_1(n: int, bound: int = 10**6) -> int | None:
           1    0      if n % 2 == 0:
           1    0      a = 2
     999,999    0      for k in range(2, bound):
     999,998    9          a = pow(a, k, n)                 # now a = 2^(k!) mod n
     999,998   90          d = gcd(a - 1, n)
     999,998    0          if d == n:
     999,998    0          if d > 1:
           1    0      return None

        hits    %  cryspy.number_theory._gcd
                   def _gcd(a: int, b: int) -> int:
  78,922,943    1      if b == 0: return a
  76,922,947   99      return _gcd(b, a % b)

        hits    %  cryspy.number_theory.gcd
                   def gcd(*args: int) -> int:
     999,998    0      g = 0
   2,999,994    1      for x in args:
   1,999,996   98          g = _gcd(g, abs(x))
     999,998    0      return g
```

### `factor_rho`: 84-bit input, solved

After 68.1 s (with the profiler on).

`factor_rho(16237456054957639743269047) = 2367308441167`

```text
        hits    %  cryspy.number_theory.factor_rho
                   def factor_rho(n: int) -> int:
           1    0      add = 1
           1    0      seed = random.randint(0, n)
           1  100      while (factor := _rho(n, add, seed)):
           1    0          if factor != -1:
           1    0              return factor

        hits    %  cryspy.number_theory._gcd
                   def _gcd(a: int, b: int) -> int:
 135,038,814    1      if b == 0: return a
 129,956,512   99      return _gcd(b, a % b)

        hits    %  cryspy.number_theory._iter
                   def _iter(add, n):
           1  100      return lambda x: (x ** 2 + add) % n

        hits    %  cryspy.number_theory._rho
                   def _rho(n: int, add: int, seed: int) -> int:
           1    0      it = _iter(add, n)
           1    0      tortoise = seed
           1    0      hare = it(seed)
   2,541,150   95      while gcd(tortoise - hare, n) == 1:
   2,541,149    2          tortoise = it(tortoise)
   2,541,149    3          hare = it(it(hare))
           1    0      if tortoise == hare:
           1    0      return gcd(tortoise - hare, n)

        hits    %  cryspy.number_theory.gcd
                   def gcd(*args: int) -> int:
   2,541,151    1      g = 0
   7,623,453    1      for x in args:
   5,082,302   98          g = _gcd(g, abs(x))
   2,541,151    1      return g
```

### `factor_rho`: 110-bit input, ran out of time

After 300 s (with the profiler on).

`factor_rho(76617678...92845321): slow`

```text
        hits    %  cryspy.number_theory.factor_rho
                   def factor_rho(n: int) -> int:
           1    0      add = 1
           1    0      seed = random.randint(0, n)
           1  100      while (factor := _rho(n, add, seed)):

        hits    %  cryspy.number_theory._gcd
                   def _gcd(a: int, b: int) -> int:
 588,763,558    1      if b == 0: return a
 571,454,875   99      return _gcd(b, a % b)

        hits    %  cryspy.number_theory._iter
                   def _iter(add, n):
           1  100      return lambda x: (x ** 2 + add) % n

        hits    %  cryspy.number_theory._rho
                   def _rho(n: int, add: int, seed: int) -> int:
           1    0      it = _iter(add, n)
           1    0      tortoise = seed
           1    0      hare = it(seed)
   8,654,342   96      while gcd(tortoise - hare, n) == 1:
   8,654,341    2          tortoise = it(tortoise)
   8,654,341    3          hare = it(it(hare))

        hits    %  cryspy.number_theory.gcd
                   def gcd(*args: int) -> int:
   8,654,342    0      g = 0
  25,963,025    1      for x in args:
  17,308,684   98          g = _gcd(g, abs(x))
   8,654,341    0      return g
```

### `factor_lehmer_sieve`: 2048-bit input, solved

After 19.0 ms (with the profiler on).

`factor_lehmer_sieve(17314719...78335249) = 13158540...66284909`

```text
        hits    %  cryspy.factoring.factor_lehmer_sieve
                   def factor_lehmer_sieve(n: int) -> int | None:
           1    0      if n % 2 == 0:
           1   94      if is_prime(n):
           1    6      x = isqrt(n)
           2    0      while True:
           2    0          s = x * x - n
           2    0          if s >= 0 and all(s % m in SQUARES_MOD[m] for m in SCREEN):
           1    0              y = isqrt(s)
           1    0              if y * y == s:
           1    0                  return x - y
           1    0          x += 1

        hits    %  cryspy.number_theory._mr
                   def _mr(n: int, a: int, exp: int, d: int) -> bool:
           1  100      p = pow(a, exp, n)
           1    0      if p == 1:
           4    0      for _ in range(d - 1):
           3    0          if p == n - 1:
           3    0          elif p == 1:
           3    0          p *= p
           3    0          p %= n
           1    0      if p == n - 1:
           1    0      return False  # FLT fails

        hits    %  cryspy.number_theory.is_prime_miller_rabin
                   def is_prime_miller_rabin(n: int, k: int = 100) -> bool:
           1    0      if n < 2:
           1    0      elif n % 2 == 0:
           1    0      exp = n - 1
           1    0      d = 0
           5    0      while exp & 1 == 0:
           4    0          exp >>= 1
           4    0          d += 1
           1    0      for _ in range(k):
           1  100          if not _mr(n, random.randint(2, n - 1), exp, d):
           1    0              return False

        hits    %  cryspy.number_theory.isqrt
                   def isqrt(n: int) -> int:
           2    0      if n == 0:
           2    0      new_len = (n.bit_length() + 1) // 2
           2    0      min = 1 << (new_len - 1)
           2    0      max = 1 << new_len
       1,031   10      while min < max - 1:
       1,030   20          mid = (min + max) // 2
       1,030   46          mid2 = mid ** 2
       1,030    9          if mid2 > n:
         537    6              max = mid
         493    5          elif mid2 < n:
         492    4              min = mid
                           else:
           1    0              return mid
           1    0      return max - 1
```

### `factor_lehmer_sieve`: 72-bit input, ran out of time

After 300 s (with the profiler on).

`factor_lehmer_sieve(2554570034099764392029): slow`

```text
        hits    %  cryspy.factoring.factor_lehmer_sieve
                   def factor_lehmer_sieve(n: int) -> int | None:
           1    0      if n % 2 == 0:
           1    0      if is_prime(n):
           1    0      x = isqrt(n)
 154,452,421    6      while True:
 154,452,421    8          s = x * x - n
 154,452,421   53          if s >= 0 and all(s % m in SQUARES_MOD[m] for m in SCREEN):
   3,008,813   28              y = isqrt(s)
   3,008,813    0              if y * y == s:
 154,452,420    6          x += 1

        hits    %  cryspy.number_theory.isqrt
                   def isqrt(n: int) -> int:
   3,008,814    1      if n == 0:
   3,008,814    1      new_len = (n.bit_length() + 1) // 2
   3,008,814    1      min = 1 << (new_len - 1)
   3,008,814    1      max = 1 << new_len
  95,097,501   18      while min < max - 1:
  92,088,687   19          mid = (min + max) // 2
  92,088,687   19          mid2 = mid ** 2
  92,088,687   16          if mid2 > n:
  46,286,465    8              max = mid
  45,802,222    7          elif mid2 < n:
  45,802,222    8              min = mid
                           else:
   3,008,814    1      return max - 1
```

### `factor_dixon`: 56-bit input, ran out of time

After 300 s (with the profiler on).

`factor_dixon(68316881036952469): slow`

```text
        hits    %  cryspy.factoring.factor_dixon
                   def factor_dixon(n: int, B: int | None = None) -> int | None:
           1    0      if n % 2 == 0:
           1    0      if is_prime(n):
           1    0      if B is None:
           1    0          B = int(L(n) ** 0.5)
           1    0      primes = primes_under(max(B, MIN_B))
           1    0      def candidates():
           1  100      return factor_with_relations(n, primes, candidates())

        hits    %  cryspy.factoring.L
                   def L(x: int) -> float:
           1   60      ln_x = math.log(x)
           1   40      return math.exp(math.sqrt(ln_x * math.log(ln_x)))

        hits    %  cryspy.factoring.factor_with_relations
                   def factor_with_relations(n: int, primes: list[int], candidates) -> int | None:
          96    0      for q in primes:
          95    0          if n % q == 0 and q < n:
           1    0      relations = []
           1    0      need = len(primes) + 10              # pi(B), plus a little
   5,193,255    5      for x, v in candidates:
   5,193,255   95          e = is_smooth(v, primes) if v > 0 else None
   5,193,254    0          if e is None:
   5,193,164    0              continue
          90    0          relations.append((x, e))
          90    0          if len(relations) >= need:

        hits    %  cryspy.factoring.is_smooth
                   def is_smooth(a: int, primes: list[int]) -> list[int] | None:
   5,193,255    0      exponents = []
 498,552,449   23      for q in primes:
 493,359,195   24          e = 0
 508,269,328   26          while a % q == 0:
  14,910,133    1              a //= q
  14,910,133    1              e += 1
 493,359,195   24          exponents.append(e)
   5,193,254    0      if a == 1:
          90    0          return exponents
   5,193,164    1      return None
```

### `factor_dixon`: 69-bit input, ran out of time

After 300 s (with the profiler on).

`factor_dixon(413017890881596653311): slow`

```text
        hits    %  cryspy.factoring.factor_dixon
                   def factor_dixon(n: int, B: int | None = None) -> int | None:
           1    0      if n % 2 == 0:
           1    0      if is_prime(n):
           1    0      if B is None:
           1    0          B = int(L(n) ** 0.5)
           1    0      primes = primes_under(max(B, MIN_B))
           1    0      def candidates():
           1  100      return factor_with_relations(n, primes, candidates())

        hits    %  cryspy.factoring.L
                   def L(x: int) -> float:
           1   75      ln_x = math.log(x)
           1   25      return math.exp(math.sqrt(ln_x * math.log(ln_x)))

        hits    %  cryspy.factoring.factor_with_relations
                   def factor_with_relations(n: int, primes: list[int], candidates) -> int | None:
         151    0      for q in primes:
         150    0          if n % q == 0 and q < n:
           1    0      relations = []
           1    0      need = len(primes) + 10              # pi(B), plus a little
   3,311,821    3      for x, v in candidates:
   3,311,821   96          e = is_smooth(v, primes) if v > 0 else None
   3,311,820    0          if e is None:
   3,311,813    0              continue
           7    0          relations.append((x, e))
           7    0          if len(relations) >= need:

        hits    %  cryspy.factoring.is_smooth
                   def is_smooth(a: int, primes: list[int]) -> list[int] | None:
   3,311,821    0      exponents = []
 500,084,850   23      for q in primes:
 496,773,030   24          e = 0
 506,544,412   27          while a % q == 0:
   9,771,382    1              a //= q
   9,771,382    0              e += 1
 496,773,030   24          exponents.append(e)
   3,311,820    0      if a == 1:
           7    0          return exponents
   3,311,813    0      return None
```

### `factor_dixon_near_sqrt`: 92-bit input, ran out of time

After 600 s (with the profiler on).

`factor_dixon_near_sqrt(36332932...16897457): slow`

```text
        hits    %  cryspy.factoring.factor_dixon_near_sqrt
                   def factor_dixon_near_sqrt(n: int, B: int | None = None) -> int | None:
           1    0      if n % 2 == 0:
           1    0      if is_prime(n):
           1    0      if B is None:
           1    0          B = int(L(n) ** 0.5)
           1    0      primes = wheel_primes(n, max(B, MIN_B))
           1    0      def candidates():
           1  100      return factor_with_relations(n, primes, candidates())

        hits    %  cryspy.factoring.L
                   def L(x: int) -> float:
           1   67      ln_x = math.log(x)
           1   33      return math.exp(math.sqrt(ln_x * math.log(ln_x)))

        hits    %  cryspy.factoring.factor_with_relations
                   def factor_with_relations(n: int, primes: list[int], candidates) -> int | None:
         224    0      for q in primes:
         223    0          if n % q == 0 and q < n:
           1    0      relations = []
           1    0      need = len(primes) + 10              # pi(B), plus a little
   4,048,638    1      for x, v in candidates:
   4,048,638   99          e = is_smooth(v, primes) if v > 0 else None
   4,048,637    0          if e is None:
   4,048,488    0              continue
         149    0          relations.append((x, e))
         149    0          if len(relations) >= need:

        hits    %  cryspy.factoring.is_smooth
                   def is_smooth(a: int, primes: list[int]) -> list[int] | None:
   4,048,638    0      exponents = []
 906,894,711   23      for q in primes:
 902,846,074   24          e = 0
 917,946,068   27          while a % q == 0:
  15,099,994    1              a //= q
  15,099,994    0              e += 1
 902,846,074   24          exponents.append(e)
   4,048,637    0      if a == 1:
         149    0          return exponents
   4,048,488    0      return None

        hits    %  cryspy.factoring.square_roots_mod
                   def square_roots_mod(n: int, q: int) -> list[int]:
         470  100      return [r for r in range(q) if r * r % q == n % q]

        hits    %  cryspy.factoring.wheel_primes
                   def wheel_primes(n: int, B: int) -> list[int]:
           1  100      return [q for q in primes_under(B) if square_roots_mod(n, q)]
```

### `factor_dixon_near_sqrt`: 105-bit input, ran out of time

After 300 s (with the profiler on).

`factor_dixon_near_sqrt(36785540...67443841): slow`

```text
        hits    %  cryspy.factoring.factor_dixon_near_sqrt
                   def factor_dixon_near_sqrt(n: int, B: int | None = None) -> int | None:
           1    0      if n % 2 == 0:
           1    0      if is_prime(n):
           1    0      if B is None:
           1    0          B = int(L(n) ** 0.5)
           1    0      primes = wheel_primes(n, max(B, MIN_B))
           1    0      def candidates():
           1  100      return factor_with_relations(n, primes, candidates())

        hits    %  cryspy.factoring.L
                   def L(x: int) -> float:
           1   75      ln_x = math.log(x)
           1   25      return math.exp(math.sqrt(ln_x * math.log(ln_x)))

        hits    %  cryspy.factoring.factor_with_relations
                   def factor_with_relations(n: int, primes: list[int], candidates) -> int | None:
         420    0      for q in primes:
         419    0          if n % q == 0 and q < n:
           1    0      relations = []
           1    0      need = len(primes) + 10              # pi(B), plus a little
   1,063,602    0      for x, v in candidates:
   1,063,602  100          e = is_smooth(v, primes) if v > 0 else None
   1,063,601    0          if e is None:
   1,063,537    0              continue
          64    0          relations.append((x, e))
          64    0          if len(relations) >= need:

        hits    %  cryspy.factoring.is_smooth
                   def is_smooth(a: int, primes: list[int]) -> list[int] | None:
   1,063,602    0      exponents = []
 446,712,426   23      for q in primes:
 445,648,825   24          e = 0
 449,990,466   28          while a % q == 0:
   4,341,641    0              a //= q
   4,341,641    0              e += 1
 445,648,825   24          exponents.append(e)
   1,063,601    0      if a == 1:
          64    0          return exponents
   1,063,537    0      return None

        hits    %  cryspy.factoring.square_roots_mod
                   def square_roots_mod(n: int, q: int) -> list[int]:
         875  100      return [r for r in range(q) if r * r % q == n % q]

        hits    %  cryspy.factoring.wheel_primes
                   def wheel_primes(n: int, B: int) -> list[int]:
           1  100      return [q for q in primes_under(B) if square_roots_mod(n, q)]
```

### `factor_quadratic_sieve`: 130-bit input, solved

After 341 s (with the profiler on).

`factor_quadratic_sieve(78170135...52887507) = 23859185906479489051`

```text
        hits    %  cryspy.factoring.factor_quadratic_sieve
                   def factor_quadratic_sieve(n: int, B: int | None = None) -> int | None:
           1    0      if n % 2 == 0:
           1    0      if is_prime(n):
           1    0      if B is None:
           1    0          B = int(L(n) ** 0.5)
           1    1      primes = wheel_primes(n, max(B, MIN_B))
           1   99      return factor_with_relations(n, primes, sieve_candidates(n, primes))

        hits    %  cryspy.factoring.L
                   def L(x: int) -> float:
           1   67      ln_x = math.log(x)
           1   33      return math.exp(math.sqrt(ln_x * math.log(ln_x)))

        hits    %  cryspy.factoring.factor_from_relations
                   def factor_from_relations(n: int, relations: list[tuple[int, list[int]]],
           1   97      for used in find_squares(relations):
           1    0          X, total = 1, [0] * len(primes)
         515    0          for i in used:
         514    0              x, e = relations[i]
         514    0              X = X * x % n
         514    2              total = [a + b for a, b in zip(total, e)]
           1    0          Y = 1
       1,291    0          for q, t in zip(primes, total):
       1,290    0              Y = Y * pow(q, t // 2, n) % n
           1    0          d = gcd(X - Y, n)
           1    0          if 1 < d < n:
           1    0              return d

        hits    %  cryspy.factoring.factor_with_relations
                   def factor_with_relations(n: int, primes: list[int], candidates) -> int | None:
       1,291    0      for q in primes:
       1,290    0          if n % q == 0 and q < n:
           1    0      relations = []
           1    0      need = len(primes) + 10              # pi(B), plus a little
      57,958   85      for x, v in candidates:
      57,958   15          e = is_smooth(v, primes) if v > 0 else None
      57,958    0          if e is None:
      56,658    0              continue
       1,300    0          relations.append((x, e))
       1,300    0          if len(relations) >= need:
           1    0              d = factor_from_relations(n, relations, primes)
           1    0              if d is not None:
           1    0                  return d

        hits    %  cryspy.factoring.find_squares
                   def find_squares(relations: list[tuple[int, list[int]]]):
           1    0      pivots = {}                          # column -> (odd places, which relations)
       1,225    0      for i, (_, e) in enumerate(relations):
       1,225   11          odd = {j for j, a in enumerate(e) if a % 2}
       1,225    0          used = {i}
      31,677    1          while odd:
      31,676   10              j = max(odd)
      31,676    1              if j not in pivots:
       1,224    0                  pivots[j] = (odd, used)
       1,224    0                  break
      30,452   25              odd = odd ^ pivots[j][0]
      30,452   53              used = used ^ pivots[j][1]
                           else:
           1    0              yield used                   # these relations multiply to a square

        hits    %  cryspy.factoring.is_smooth
                   def is_smooth(a: int, primes: list[int]) -> list[int] | None:
      57,958    0      exponents = []
  74,823,778   23      for q in primes:
  74,765,820   24          e = 0
  75,280,886   27          while a % q == 0:
     515,066    0              a //= q
     515,066    0              e += 1
  74,765,820   25          exponents.append(e)
      57,958    0      if a == 1:
       1,300    0          return exponents
      56,658    0      return None

        hits    %  cryspy.factoring.sieve_candidates
                   def sieve_candidates(n: int, primes: list[int], width: int = 100000):
           1    0      roots = {q: square_roots_mod(n, q) for q in primes}
           1    0      slack = 2 * math.log(primes[-1])     # room for prime powers we skip
           1    0      start = isqrt(n) + 1
       1,498    0      while True:
       1,498    1          logs = [0.0] * width             # logs[i] is for x = start + i
   1,933,918    0          for q in primes:
   5,795,762    0              for r in roots[q]:
 442,591,571   30                  for i in range((r - start) % q, width, q):
 438,728,229   34                      logs[i] += math.log(q)
 149,732,750   10          for i in range(width):
 149,731,253   10              x = start + i
 149,731,253   15              if logs[i] > math.log(x * x - n) - slack:
      57,958    0                  yield x, x * x - n
       1,497    0          start += width

        hits    %  cryspy.factoring.square_roots_mod
                   def square_roots_mod(n: int, q: int) -> list[int]:
       3,830  100      return [r for r in range(q) if r * r % q == n % q]

        hits    %  cryspy.factoring.wheel_primes
                   def wheel_primes(n: int, B: int) -> list[int]:
           1  100      return [q for q in primes_under(B) if square_roots_mod(n, q)]
```

### `factor_quadratic_sieve`: 164-bit input, ran out of time

After 300 s (with the profiler on).

`factor_quadratic_sieve(14925358...58435833): slow`

```text
        hits    %  cryspy.factoring.factor_quadratic_sieve
                   def factor_quadratic_sieve(n: int, B: int | None = None) -> int | None:
           1    0      if n % 2 == 0:
           1    0      if is_prime(n):
           1    0      if B is None:
           1    0          B = int(L(n) ** 0.5)
           1   12      primes = wheel_primes(n, max(B, MIN_B))
           1   88      return factor_with_relations(n, primes, sieve_candidates(n, primes))

        hits    %  cryspy.factoring.L
                   def L(x: int) -> float:
           1   60      ln_x = math.log(x)
           1   40      return math.exp(math.sqrt(ln_x * math.log(ln_x)))

        hits    %  cryspy.factoring.factor_with_relations
                   def factor_with_relations(n: int, primes: list[int], candidates) -> int | None:
       5,019    0      for q in primes:
       5,018    0          if n % q == 0 and q < n:
           1    0      relations = []
           1    0      need = len(primes) + 10              # pi(B), plus a little
      15,113   80      for x, v in candidates:
      15,112   20          e = is_smooth(v, primes) if v > 0 else None
      15,112    0          if e is None:
      14,825    0              continue
         287    0          relations.append((x, e))
         287    0          if len(relations) >= need:

        hits    %  cryspy.factoring.is_smooth
                   def is_smooth(a: int, primes: list[int]) -> list[int] | None:
      15,112    0      exponents = []
  75,847,128   23      for q in primes:
  75,832,016   24          e = 0
  75,973,585   27          while a % q == 0:
     141,569    0              a //= q
     141,569    0              e += 1
  75,832,016   24          exponents.append(e)
      15,112    0      if a == 1:
         287    0          return exponents
      14,825    0      return None

        hits    %  cryspy.factoring.sieve_candidates
                   def sieve_candidates(n: int, primes: list[int], width: int = 100000):
           1   10      roots = {q: square_roots_mod(n, q) for q in primes}
           1    0      slack = 2 * math.log(primes[-1])     # room for prime powers we skip
           1    0      start = isqrt(n) + 1
       1,236    0      while True:
       1,236    1          logs = [0.0] * width             # logs[i] is for x = start + i
   6,198,466    1          for q in primes:
  18,590,456    2              for r in roots[q]:
 250,722,567   23                  for i in range((r - start) % q, width, q):
 238,329,342   25                      logs[i] += math.log(q)
 123,501,235   11          for i in range(width):
 123,500,000   11              x = start + i
 123,500,000   17              if logs[i] > math.log(x * x - n) - slack:
      15,112    0                  yield x, x * x - n
       1,235    0          start += width

        hits    %  cryspy.factoring.square_roots_mod
                   def square_roots_mod(n: int, q: int) -> list[int]:
      15,116  100      return [r for r in range(q) if r * r % q == n % q]

        hits    %  cryspy.factoring.wheel_primes
                   def wheel_primes(n: int, B: int) -> list[int]:
           1  100      return [q for q in primes_under(B) if square_roots_mod(n, q)]
```

### `dlog_pohlig_hellman_recursive`: 1024-bit input, solved

After 1.00 s (with the profiler on).

`dlog_pohlig_hellman_recursive(72866895...63947685, 14430489...42626272, 16614533...96356251) = 40894233...46933660`

```text
        hits    %  cryspy.dlog.dlog_pohlig_hellman_recursive
                   def dlog_pohlig_hellman_recursive(g: int, h: int, p: int) -> int:
           1    0      h %= p
           1   30      n = order_of(g, p)
           1    0      if h == 0 or pow(h, n, p) != 1:
           1   70      return _pohlig_hellman(g, h, p, n, prime_list(n))

        hits    %  cryspy.dlog._pohlig_hellman
                   def _pohlig_hellman(g: int, h: int, p: int, n: int, primes: list[int]) -> int:
         129    0      if n == 1:
           1    0          return 0
         128    0      q = primes[0]
         128    2      x0 = dlog_window(pow(g, n // q, p), pow(h, n // q, p), p, order=q)
         128    0      h_rest = h * mult_inverse(pow(g, x0, p), p) % p
         128   98      j = _pohlig_hellman(pow(g, q, p), h_rest, p, n // q, primes[1:])
         128    0      return x0 + q * j

        hits    %  cryspy.dlog.dlog_window
                   def dlog_window(g: int, h: int, p: int, order: int | None = None) -> int:
         128    1      window_size = isqrt(order or p) + 1
         128   65      g_inv = mult_inverse(g, p)
         128   30      window = {h * pow(g_inv, j, p) % p: j for j in range(window_size)}
         128    0      cur = 1
         128    2      step = pow(g, window_size, p)
       1,275    0      for i in range(window_size):
       1,275    0          if cur in window:
         128    0              return i * window_size + window[cur]
       1,147    3          cur = (cur * step) % p

        hits    %  cryspy.dlog.order_of
                   def order_of(g: int, p: int) -> int:
           1    0      n = p - 1
          90    0      for q in factorize(p - 1):
          89  100          while n % q == 0 and pow(g, n // q, p) == 1:
           1    0      return n

        hits    %  cryspy.dlog.prime_list
                   def prime_list(n: int) -> list[int]:
           1  100      return [q for q, e in factorize(n).items() for _ in range(e)]

        hits    %  cryspy.number_theory.mult_inverse
                   def mult_inverse(a: int, n: int) -> int:
         256  100      gx, gy = vgcd((0, n), (1, a))
         256    0      if gy != 1: raise ValueError(f"gcd(n, a) = {gy} != 1")
         256    0      return gx % n

        hits    %  cryspy.number_theory.vgcd
                   def vgcd(u: tuple[int, int], v: tuple[int, int]) -> tuple[int, int]:
     151,978    0      if v[1] == 0: return u
     151,722    0      q, r = divmod(u[1], v[1])
     151,722    0      w = (u[0] - q*v[0], r)    # w = u - q v
     151,722  100      return vgcd(v, w)
```

### `dlog_pohlig_hellman_iterative`: 1024-bit input, solved

After 1.33 s (with the profiler on).

`dlog_pohlig_hellman_iterative(72866895...63947685, 14430489...42626272, 16614533...96356251) = 40894233...46933660`

```text
        hits    %  cryspy.dlog.dlog_pohlig_hellman_iterative
                   def dlog_pohlig_hellman_iterative(g: int, h: int, p: int) -> int:
           1    0      h %= p
           1   23      n = order_of(g, p)
           1    0      if h == 0 or pow(h, n, p) != 1:
           1    0      x, m = 0, 1
         129    0      for q in prime_list(n):
         128   14          g_m = pow(g, m, p)
         128   19          h_m = h * mult_inverse(pow(g, x, p), p) % p
         128    0          k = n // m // q
         128   44          j = dlog_window(pow(g_m, k, p), pow(h_m, k, p), p, order=q)
         128    0          x, m = x + m * j, m * q
           1    0      return x

        hits    %  cryspy.dlog.dlog_window
                   def dlog_window(g: int, h: int, p: int, order: int | None = None) -> int:
         128    1      window_size = isqrt(order or p) + 1
         128   65      g_inv = mult_inverse(g, p)
         128   30      window = {h * pow(g_inv, j, p) % p: j for j in range(window_size)}
         128    0      cur = 1
         128    2      step = pow(g, window_size, p)
       1,275    0      for i in range(window_size):
       1,275    0          if cur in window:
         128    0              return i * window_size + window[cur]
       1,147    3          cur = (cur * step) % p

        hits    %  cryspy.dlog.order_of
                   def order_of(g: int, p: int) -> int:
           1    0      n = p - 1
          90    0      for q in factorize(p - 1):
          89  100          while n % q == 0 and pow(g, n // q, p) == 1:
           1    0      return n

        hits    %  cryspy.dlog.prime_list
                   def prime_list(n: int) -> list[int]:
           1  100      return [q for q, e in factorize(n).items() for _ in range(e)]

        hits    %  cryspy.number_theory.mult_inverse
                   def mult_inverse(a: int, n: int) -> int:
         256  100      gx, gy = vgcd((0, n), (1, a))
         256    0      if gy != 1: raise ValueError(f"gcd(n, a) = {gy} != 1")
         256    0      return gx % n

        hits    %  cryspy.number_theory.vgcd
                   def vgcd(u: tuple[int, int], v: tuple[int, int]) -> tuple[int, int]:
     151,677    0      if v[1] == 0: return u
     151,421    0      q, r = divmod(u[1], v[1])
     151,421    0      w = (u[0] - q*v[0], r)    # w = u - q v
     151,421  100      return vgcd(v, w)
```

### `dlog_pohlig_hellman_iterative`: 56-bit input, ran out of time

After 302 s (with the profiler on).

`dlog_pohlig_hellman_iterative(49044603043574927, 4044245182431827, 63042314744708843): slow`

```text
        hits    %  cryspy.dlog.dlog_pohlig_hellman_iterative
                   def dlog_pohlig_hellman_iterative(g: int, h: int, p: int) -> int:
           1    0      h %= p
           1    0      n = order_of(g, p)
           1    0      if h == 0 or pow(h, n, p) != 1:
           1    0      x, m = 0, 1
           2    0      for q in prime_list(n):
           2    0          g_m = pow(g, m, p)
           2    0          h_m = h * mult_inverse(pow(g, x, p), p) % p
           2    0          k = n // m // q
           2  100          j = dlog_window(pow(g_m, k, p), pow(h_m, k, p), p, order=q)
           1    0          x, m = x + m * j, m * q

        hits    %  cryspy.dlog.dlog_window
                   def dlog_window(g: int, h: int, p: int, order: int | None = None) -> int:
           2    0      window_size = isqrt(order or p) + 1
           2    0      g_inv = mult_inverse(g, p)
           3  100      window = {h * pow(g_inv, j, p) % p: j for j in range(window_size)}
           1    0      cur = 1
           1    0      step = pow(g, window_size, p)
           1    0      for i in range(window_size):
           1    0          if cur in window:
           1    0              return i * window_size + window[cur]

        hits    %  cryspy.dlog.order_of
                   def order_of(g: int, p: int) -> int:
           1    0      n = p - 1
           3   99      for q in factorize(p - 1):
           2    1          while n % q == 0 and pow(g, n // q, p) == 1:
           1    0      return n

        hits    %  cryspy.dlog.prime_list
                   def prime_list(n: int) -> list[int]:
           1  100      return [q for q, e in factorize(n).items() for _ in range(e)]
```

### `dlog_window`: 44-bit input, solved

After 8.56 s (with the profiler on).

`dlog_window(289103111167, 7609512966734, 12362585649803) = 230214902638`

```text
        hits    %  cryspy.dlog.dlog_window
                   def dlog_window(g: int, h: int, p: int, order: int | None = None) -> int:
           1    0      window_size = isqrt(order or p) + 1
           1    0      g_inv = mult_inverse(g, p)
           1  100      window = {h * pow(g_inv, j, p) % p: j for j in range(window_size)}
           1    0      cur = 1
           1    0      step = pow(g, window_size, p)
      65,476    0      for i in range(window_size):
      65,476    0          if cur in window:
           1    0              return i * window_size + window[cur]
      65,475    0          cur = (cur * step) % p
```

### `dlog_rho`: 48-bit input, solved

After 6.48 s (with the profiler on).

`dlog_rho(2, 135130353480758, 195768787459139) = 191191325122672`

```text
        hits    %  cryspy.dlog.dlog_rho
                   def dlog_rho(g: int, h: int, p: int) -> int:
           1    0      h %= p
           1    0      n = order_of(g, p)
           1    0      if h == 0 or pow(h, n, p) != 1:
           1    0      def step(y, a, b):
           1    0      while True:
           1    0          a, b = random.randrange(n), random.randrange(n)
           1    0          start = (pow(g, a, p) * pow(h, b, p) % p, a, b)
           1    0          tortoise, hare = step(*start), step(*step(*start))
   2,334,623    6          while tortoise[0] != hare[0]:
   2,334,622   33              tortoise = step(*tortoise)
   2,334,622   61              hare = step(*step(*hare))
           1    0          _, a, b = tortoise
           1    0          _, A, B = hare
           1    0          u, v = (b - B) % n, (A - a) % n
           1    0          d = gcd(u, n)
           1    0          if v % d != 0 or d > 1000:
           1    0          x0 = (v // d) * mult_inverse(u // d, n // d) % (n // d)
           2    0          for i in range(d):
           2    0              x = x0 + i * (n // d)
           2    0              if pow(g, x, p) == h:
           1    0                  return x

        hits    %  cryspy.dlog.order_of
                   def order_of(g: int, p: int) -> int:
           1    0      n = p - 1
           3   99      for q in factorize(p - 1):
           2    0          while n % q == 0 and pow(g, n // q, p) == 1:
           1    0      return n
```

### `dlog_rho`: 56-bit input, ran out of time

After 300 s (with the profiler on).

`dlog_rho(49044603043574927, 4044245182431827, 63042314744708843): slow`

```text
        hits    %  cryspy.dlog.dlog_rho
                   def dlog_rho(g: int, h: int, p: int) -> int:
           1    0      h %= p
           1    0      n = order_of(g, p)
           1    0      if h == 0 or pow(h, n, p) != 1:
           1    0      def step(y, a, b):
           1    0      while True:
           1    0          a, b = random.randrange(n), random.randrange(n)
           1    0          start = (pow(g, a, p) * pow(h, b, p) % p, a, b)
           1    0          tortoise, hare = step(*start), step(*step(*start))
 114,079,889    6          while tortoise[0] != hare[0]:
 114,079,889   33              tortoise = step(*tortoise)
 114,079,888   61              hare = step(*step(*hare))

        hits    %  cryspy.dlog.order_of
                   def order_of(g: int, p: int) -> int:
           1    0      n = p - 1
           3   99      for q in factorize(p - 1):
           2    1          while n % q == 0 and pow(g, n // q, p) == 1:
           1    0      return n
```

### `dlog_index_calculus`: 56-bit input, solved

After 380 s (with the profiler on).

`dlog_index_calculus(2, 11959942050788707, 45690713160417107) = 20637910434643650`

```text
        hits    %  cryspy.dlog.dlog_index_calculus
                   def dlog_index_calculus(g: int, h: int, p: int, B: int | None = None) -> int:
           1    0      h %= p
           1    0      if h == 0:
           1    0      if p < 20:
           1    0      r = g if is_gen(g, p) else find_gen(p)
           1  100      table = index_calculus_table(r, p, B)
           1    0      log_h = index_calculus_descent(r, h, p, table)
           1    0      if r == g:
           1    0          return log_h

        hits    %  cryspy.dlog.index_calculus_descent
                   def index_calculus_descent(g: int, h: int, p: int, table: dict[int, int]) -> int:
           1    0      primes = sorted(table)
      45,632    0      while True:
      45,632    5          j = random.randrange(p - 1)
      45,632   94          e = is_smooth(h * pow(g, -j, p) % p, primes)
      45,632    0          if e is not None:
           1    0              return (sum(a * table[q] for a, q in zip(e, primes)) + j) % (p - 1)

        hits    %  cryspy.dlog.index_calculus_table
                   def index_calculus_table(g: int, p: int, B: int | None = None) -> dict[int, int]:
           1    0      if B is None:
           1    0          B = int(L(p) ** 0.5)
           1    0      primes = [q for q in primes_under(max(B, 10)) if q < p]
           1    0      systems = [EquationsMod(len(primes), q, e) for q, e in factorize(p - 1).items()]
   8,425,294    3      while not all(s.solved() for s in systems):
   8,425,293    5          y = random.randrange(p - 1)
   8,425,293   92          e = is_smooth(pow(g, y, p), primes)
   8,425,293    0          if e is not None:
         228    0              for s in systems:
         152    0                  s.add(e, y)
           1    0      logs = [s.answer() for s in systems]
          75    0      return {q: crt(*((answer[i], s.m) for answer, s in zip(logs, systems)))[0]
          75    0              for i, q in enumerate(primes)}
```

### `dlog_index_calculus`: 72-bit input, ran out of time

After 300 s (with the profiler on).

`dlog_index_calculus(2, 1852523337963541623429, 2653404369204181837787): slow`

```text
        hits    %  cryspy.dlog.dlog_index_calculus
                   def dlog_index_calculus(g: int, h: int, p: int, B: int | None = None) -> int:
           1    0      h %= p
           1    0      if h == 0:
           1    0      if p < 20:
           1    0      r = g if is_gen(g, p) else find_gen(p)
           1  100      table = index_calculus_table(r, p, B)

        hits    %  cryspy.dlog.index_calculus_table
                   def index_calculus_table(g: int, p: int, B: int | None = None) -> dict[int, int]:
           1    0      if B is None:
           1    0          B = int(L(p) ** 0.5)
           1    0      primes = [q for q in primes_under(max(B, 10)) if q < p]
           1    0      systems = [EquationsMod(len(primes), q, e) for q, e in factorize(p - 1).items()]
   4,066,752    1      while not all(s.solved() for s in systems):
   4,066,752    2          y = random.randrange(p - 1)
   4,066,752   96          e = is_smooth(pow(g, y, p), primes)
   4,066,751    0          if e is not None:
          12    0              for s in systems:
           8    0                  s.add(e, y)
```

## Mid-size inputs (overnight run)

### `factor_rho`: 63-bit input, solved

After 609 ms (with the profiler on).

`factor_rho(8969607293875213171) = 2095513151`

```text
        hits    %  cryspy.number_theory.factor_rho
                   def factor_rho(n: int) -> int:
           1    0      add = 1
           1    0      seed = random.randint(0, n)
           1  100      while (factor := _rho(n, add, seed)):
           1    0          if factor != -1:
           1    0              return factor

        hits    %  cryspy.number_theory._gcd
                   def _gcd(a: int, b: int) -> int:
   1,636,620    1      if b == 0: return a
   1,556,758   99      return _gcd(b, a % b)

        hits    %  cryspy.number_theory._iter
                   def _iter(add, n):
           1    0      return lambda x: (x ** 2 + add) % n

        hits    %  cryspy.number_theory._rho
                   def _rho(n: int, add: int, seed: int) -> int:
           1    0      it = _iter(add, n)
           1    0      tortoise = seed
           1    0      hare = it(seed)
      39,930   94      while gcd(tortoise - hare, n) == 1:
      39,929    2          tortoise = it(tortoise)
      39,929    4          hare = it(it(hare))
           1    0      if tortoise == hare:
           1    0      return gcd(tortoise - hare, n)

        hits    %  cryspy.number_theory.gcd
                   def gcd(*args: int) -> int:
      39,931    1      g = 0
     119,793    2      for x in args:
      79,862   97          g = _gcd(g, abs(x))
      39,931    1      return g
```

### `factor_p_minus_1`: 255-bit input, solved

After 5.91 s (with the profiler on).

`factor_p_minus_1(52453922...17895949) = 19715856...81727083`

```text
        hits    %  cryspy.factoring.factor_p_minus_1
                   def factor_p_minus_1(n: int, bound: int = 10**6) -> int | None:
           1    0      if n % 2 == 0:
           1    0      a = 2
     100,002    0      for k in range(2, bound):
     100,002    8          a = pow(a, k, n)                 # now a = 2^(k!) mod n
     100,002   91          d = gcd(a - 1, n)
     100,002    0          if d == n:
     100,002    0          if d > 1:
           1    0              return d

        hits    %  cryspy.number_theory._gcd
                   def _gcd(a: int, b: int) -> int:
  15,329,430    0      if b == 0: return a
  15,129,426  100      return _gcd(b, a % b)

        hits    %  cryspy.number_theory.gcd
                   def gcd(*args: int) -> int:
     100,002    0      g = 0
     300,006    0      for x in args:
     200,004   99          g = _gcd(g, abs(x))
     100,002    0      return g
```

### `factor_lehmer_sieve`: 256-bit input, solved

After 3.08 ms (with the profiler on).

`factor_lehmer_sieve(78206535...18784153) = 27965431...20960523`

```text
        hits    %  cryspy.factoring.factor_lehmer_sieve
                   def factor_lehmer_sieve(n: int) -> int | None:
           1    0      if n % 2 == 0:
           1    3      if is_prime(n):
           1    3      x = isqrt(n)
       1,001    2      while True:
       1,001    4          s = x * x - n
       1,001   26          if s >= 0 and all(s % m in SQUARES_MOD[m] for m in SCREEN):
          43   58              y = isqrt(s)
          43    0              if y * y == s:
           1    0                  return x - y
       1,000    3          x += 1

        hits    %  cryspy.number_theory.isqrt
                   def isqrt(n: int) -> int:
          44    0      if n == 0:
          44    0      new_len = (n.bit_length() + 1) // 2
          44    0      min = 1 << (new_len - 1)
          44    0      max = 1 << new_len
       3,096   19      while min < max - 1:
       3,053   20          mid = (min + max) // 2
       3,053   20          mid2 = mid ** 2
       3,053   16          if mid2 > n:
       1,531    8              max = mid
       1,522    7          elif mid2 < n:
       1,521    8              min = mid
                           else:
           1    0              return mid
          43    1      return max - 1
```

### `factor_dixon`: 49-bit input, solved

After 23.2 s (with the profiler on).

`factor_dixon(392126900013841) = 22292311`

```text
        hits    %  cryspy.factoring.factor_dixon
                   def factor_dixon(n: int, B: int | None = None) -> int | None:
           1    0      if n % 2 == 0:
           1    0      if is_prime(n):
           1    0      if B is None:
           1    0          B = int(L(n) ** 0.5)
           1    0      primes = primes_under(max(B, MIN_B))
           1    0      def candidates():
           1  100      return factor_with_relations(n, primes, candidates())

        hits    %  cryspy.factoring.L
                   def L(x: int) -> float:
           1   67      ln_x = math.log(x)
           1   33      return math.exp(math.sqrt(ln_x * math.log(ln_x)))

        hits    %  cryspy.factoring.factor_from_relations
                   def factor_from_relations(n: int, relations: list[tuple[int, list[int]]],
           3   77      for used in find_squares(relations):
           3    0          X, total = 1, [0] * len(primes)
         104    1          for i in used:
         101    1              x, e = relations[i]
         101    1              X = X * x % n
         101   11              total = [a + b for a, b in zip(total, e)]
           3    0          Y = 1
         288    2          for q, t in zip(primes, total):
         285    3              Y = Y * pow(q, t // 2, n) % n
           3    2          d = gcd(X - Y, n)
           3    0          if 1 < d < n:
           1    2              return d

        hits    %  cryspy.factoring.factor_with_relations
                   def factor_with_relations(n: int, primes: list[int], candidates) -> int | None:
          96    0      for q in primes:
          95    0          if n % q == 0 and q < n:
           1    0      relations = []
           1    0      need = len(primes) + 10              # pi(B), plus a little
     544,022    5      for x, v in candidates:
     544,022   95          e = is_smooth(v, primes) if v > 0 else None
     544,022    0          if e is None:
     543,917    0              continue
         105    0          relations.append((x, e))
         105    0          if len(relations) >= need:
           1    0              d = factor_from_relations(n, relations, primes)
           1    0              if d is not None:
           1    0                  return d

        hits    %  cryspy.factoring.find_squares
                   def find_squares(relations: list[tuple[int, list[int]]]):
           1    0      pivots = {}                          # column -> (odd places, which relations)
          96    3      for i, (_, e) in enumerate(relations):
          96   17          odd = {j for j, a in enumerate(e) if a % 2}
          96    2          used = {i}
         585    5          while odd:
         582   15              j = max(odd)
         582    5              if j not in pivots:
          93    2                  pivots[j] = (odd, used)
          93    0                  break
         489   26              odd = odd ^ pivots[j][0]
         489   25              used = used ^ pivots[j][1]
                           else:
           3    0              yield used                   # these relations multiply to a square

        hits    %  cryspy.factoring.is_smooth
                   def is_smooth(a: int, primes: list[int]) -> list[int] | None:
     544,022    0      exponents = []
  52,226,112   23      for q in primes:
  51,682,090   23          e = 0
  53,242,787   27          while a % q == 0:
   1,560,697    1              a //= q
   1,560,697    1              e += 1
  51,682,090   24          exponents.append(e)
     544,022    0      if a == 1:
         105    0          return exponents
     543,917    1      return None
```

### `factor_dixon_near_sqrt`: 72-bit input, solved

After 96.2 s (with the profiler on).

`factor_dixon_near_sqrt(2607307658961614482259) = 88331461633`

```text
        hits    %  cryspy.factoring.factor_dixon_near_sqrt
                   def factor_dixon_near_sqrt(n: int, B: int | None = None) -> int | None:
           1    0      if n % 2 == 0:
           1    0      if is_prime(n):
           1    0      if B is None:
           1    0          B = int(L(n) ** 0.5)
           1    0      primes = wheel_primes(n, max(B, MIN_B))
           1    0      def candidates():
           1  100      return factor_with_relations(n, primes, candidates())

        hits    %  cryspy.factoring.L
                   def L(x: int) -> float:
           1   50      ln_x = math.log(x)
           1   50      return math.exp(math.sqrt(ln_x * math.log(ln_x)))

        hits    %  cryspy.factoring.factor_from_relations
                   def factor_from_relations(n: int, relations: list[tuple[int, list[int]]],
           1   83      for used in find_squares(relations):
           1    0          X, total = 1, [0] * len(primes)
          40    0          for i in used:
          39    0              x, e = relations[i]
          39    1              X = X * x % n
          39    6              total = [a + b for a, b in zip(total, e)]
           1    0          Y = 1
          80    1          for q, t in zip(primes, total):
          79    2              Y = Y * pow(q, t // 2, n) % n
           1    3          d = gcd(X - Y, n)
           1    0          if 1 < d < n:
           1    3              return d

        hits    %  cryspy.factoring.factor_with_relations
                   def factor_with_relations(n: int, primes: list[int], candidates) -> int | None:
          80    0      for q in primes:
          79    0          if n % q == 0 and q < n:
           1    0      relations = []
           1    0      need = len(primes) + 10              # pi(B), plus a little
   2,785,130    1      for x, v in candidates:
   2,785,130   98          e = is_smooth(v, primes) if v > 0 else None
   2,785,130    0          if e is None:
   2,785,041    0              continue
          89    0          relations.append((x, e))
          89    0          if len(relations) >= need:
           1    0              d = factor_from_relations(n, relations, primes)
           1    0              if d is not None:
           1    0                  return d

        hits    %  cryspy.factoring.find_squares
                   def find_squares(relations: list[tuple[int, list[int]]]):
           1    0      pivots = {}                          # column -> (odd places, which relations)
          75    4      for i, (_, e) in enumerate(relations):
          75   16          odd = {j for j, a in enumerate(e) if a % 2}
          75    1          used = {i}
         416    5          while odd:
         415   16              j = max(odd)
         415    4              if j not in pivots:
          74    1                  pivots[j] = (odd, used)
          74    1                  break
         341   28              odd = odd ^ pivots[j][0]
         341   24              used = used ^ pivots[j][1]
                           else:
           1    0              yield used                   # these relations multiply to a square

        hits    %  cryspy.factoring.is_smooth
                   def is_smooth(a: int, primes: list[int]) -> list[int] | None:
   2,785,130    0      exponents = []
 222,810,400   23      for q in primes:
 220,025,270   23          e = 0
 227,267,199   28          while a % q == 0:
   7,241,929    1              a //= q
   7,241,929    1              e += 1
 220,025,270   24          exponents.append(e)
   2,785,130    0      if a == 1:
          89    0          return exponents
   2,785,041    1      return None

        hits    %  cryspy.factoring.square_roots_mod
                   def square_roots_mod(n: int, q: int) -> list[int]:
         172  100      return [r for r in range(q) if r * r % q == n % q]

        hits    %  cryspy.factoring.wheel_primes
                   def wheel_primes(n: int, B: int) -> list[int]:
           1  100      return [q for q in primes_under(B) if square_roots_mod(n, q)]
```

### `factor_quadratic_sieve`: 99-bit input, solved

After 7.85 s (with the profiler on).

`factor_quadratic_sieve(40263751...88570681) = 441480978621929`

```text
        hits    %  cryspy.factoring.factor_quadratic_sieve
                   def factor_quadratic_sieve(n: int, B: int | None = None) -> int | None:
           1    0      if n % 2 == 0:
           1    0      if is_prime(n):
           1    0      if B is None:
           1    0          B = int(L(n) ** 0.5)
           1    1      primes = wheel_primes(n, max(B, MIN_B))
           1   99      return factor_with_relations(n, primes, sieve_candidates(n, primes))

        hits    %  cryspy.factoring.L
                   def L(x: int) -> float:
           1   67      ln_x = math.log(x)
           1   33      return math.exp(math.sqrt(ln_x * math.log(ln_x)))

        hits    %  cryspy.factoring.factor_from_relations
                   def factor_from_relations(n: int, relations: list[tuple[int, list[int]]],
           1   93      for used in find_squares(relations):
           1    0          X, total = 1, [0] * len(primes)
         140    0          for i in used:
         139    0              x, e = relations[i]
         139    0              X = X * x % n
         139    5              total = [a + b for a, b in zip(total, e)]
           1    0          Y = 1
         344    0          for q, t in zip(primes, total):
         343    0              Y = Y * pow(q, t // 2, n) % n
           1    0          d = gcd(X - Y, n)
           1    0          if 1 < d < n:
           1    1              return d

        hits    %  cryspy.factoring.factor_with_relations
                   def factor_with_relations(n: int, primes: list[int], candidates) -> int | None:
         344    0      for q in primes:
         343    0          if n % q == 0 and q < n:
           1    0      relations = []
           1    0      need = len(primes) + 10              # pi(B), plus a little
       7,709   85      for x, v in candidates:
       7,709   14          e = is_smooth(v, primes) if v > 0 else None
       7,709    0          if e is None:
       7,356    0              continue
         353    0          relations.append((x, e))
         353    0          if len(relations) >= need:
           1    0              d = factor_from_relations(n, relations, primes)
           1    0              if d is not None:
           1    0                  return d

        hits    %  cryspy.factoring.find_squares
                   def find_squares(relations: list[tuple[int, list[int]]]):
           1    0      pivots = {}                          # column -> (odd places, which relations)
         324    0      for i, (_, e) in enumerate(relations):
         324   18          odd = {j for j, a in enumerate(e) if a % 2}
         324    0          used = {i}
       3,417    2          while odd:
       3,416   12              j = max(odd)
       3,416    2              if j not in pivots:
         323    0                  pivots[j] = (odd, used)
         323    0                  break
       3,093   25              odd = odd ^ pivots[j][0]
       3,093   39              used = used ^ pivots[j][1]
                           else:
           1    0              yield used                   # these relations multiply to a square

        hits    %  cryspy.factoring.is_smooth
                   def is_smooth(a: int, primes: list[int]) -> list[int] | None:
       7,709    0      exponents = []
   2,651,896   23      for q in primes:
   2,644,187   23          e = 0
   2,718,333   27          while a % q == 0:
      74,146    1              a //= q
      74,146    1              e += 1
   2,644,187   24          exponents.append(e)
       7,709    0      if a == 1:
         353    0          return exponents
       7,356    0      return None

        hits    %  cryspy.factoring.sieve_candidates
                   def sieve_candidates(n: int, primes: list[int], width: int = 100000):
           1    1      roots = {q: square_roots_mod(n, q) for q in primes}
           1    0      slack = 2 * math.log(primes[-1])     # room for prime powers we skip
           1    0      start = isqrt(n) + 1
          66    0      while True:
          66    1          logs = [0.0] * width             # logs[i] is for x = start + i
      22,704    0          for q in primes:
      67,848    0              for r in roots[q]:
  18,231,615   28                  for i in range((r - start) % q, width, q):
  18,186,405   34                      logs[i] += math.log(q)
   6,508,577   10          for i in range(width):
   6,508,512   10              x = start + i
   6,508,512   16              if logs[i] > math.log(x * x - n) - slack:
       7,709    0                  yield x, x * x - n
          65    0          start += width

        hits    %  cryspy.factoring.square_roots_mod
                   def square_roots_mod(n: int, q: int) -> list[int]:
         992  100      return [r for r in range(q) if r * r % q == n % q]

        hits    %  cryspy.factoring.wheel_primes
                   def wheel_primes(n: int, B: int) -> list[int]:
           1  100      return [q for q in primes_under(B) if square_roots_mod(n, q)]
```

### `dlog_window`: 36-bit input, solved

After 257 ms (with the profiler on).

`dlog_window(13, 6908926885, 51264703199) = 5660867417`

```text
        hits    %  cryspy.dlog.dlog_window
                   def dlog_window(g: int, h: int, p: int, order: int | None = None) -> int:
           1    0      window_size = isqrt(order or p) + 1
           1    0      g_inv = mult_inverse(g, p)
           1   97      window = {h * pow(g_inv, j, p) % p: j for j in range(window_size)}
           1    0      cur = 1
           1    0      step = pow(g, window_size, p)
      25,002    1      for i in range(window_size):
      25,002    1          if cur in window:
           1    0              return i * window_size + window[cur]
      25,001    1          cur = (cur * step) % p
```

### `dlog_pohlig_hellman_recursive`: 11-bit input, solved

After 908 µs (with the profiler on).

`dlog_pohlig_hellman_recursive(2, 1000, 1979) = 1091`

```text
        hits    %  cryspy.dlog.dlog_pohlig_hellman_recursive
                   def dlog_pohlig_hellman_recursive(g: int, h: int, p: int) -> int:
           1    0      h %= p
           1   45      n = order_of(g, p)
           1    0      if h == 0 or pow(h, n, p) != 1:
           1   54      return _pohlig_hellman(g, h, p, n, prime_list(n))

        hits    %  cryspy.dlog._pohlig_hellman
                   def _pohlig_hellman(g: int, h: int, p: int, n: int, primes: list[int]) -> int:
           4    0      if n == 1:
           1    0          return 0
           3    0      q = primes[0]
           3   39      x0 = dlog_window(pow(g, n // q, p), pow(h, n // q, p), p, order=q)
           3   10      h_rest = h * mult_inverse(pow(g, x0, p), p) % p
           3   50      j = _pohlig_hellman(pow(g, q, p), h_rest, p, n // q, primes[1:])
           3    1      return x0 + q * j

        hits    %  cryspy.dlog.dlog_window
                   def dlog_window(g: int, h: int, p: int, order: int | None = None) -> int:
           3   28      window_size = isqrt(order or p) + 1
           3   47      g_inv = mult_inverse(g, p)
           3    8      window = {h * pow(g_inv, j, p) % p: j for j in range(window_size)}
           3    0      cur = 1
           3    3      step = pow(g, window_size, p)
           9    3      for i in range(window_size):
           9    0          if cur in window:
           3    6              return i * window_size + window[cur]
           6    6          cur = (cur * step) % p

        hits    %  cryspy.dlog.order_of
                   def order_of(g: int, p: int) -> int:
           1    0      n = p - 1
           4   98      for q in factorize(p - 1):
           3    1          while n % q == 0 and pow(g, n // q, p) == 1:
           1    0      return n

        hits    %  cryspy.dlog.prime_list
                   def prime_list(n: int) -> list[int]:
           1  100      return [q for q, e in factorize(n).items() for _ in range(e)]

        hits    %  cryspy.number_theory.factorize
                   def factorize(n: int) -> dict[int, int]:
           2    0      factors = {}
           2    0      if n < 2:
       2,460   47      for p in SMALL_PRIMES:
       2,464   52          while n % p == 0:
           6    0              factors[p] = factors.get(p, 0) + 1
           6    0              n //= p
           2    0      pieces = [n] if n > 1 else []
           2    0      while pieces:
                           else:
           2    1      return dict(sorted(factors.items()))

        hits    %  cryspy.number_theory.vgcd
                   def vgcd(u: tuple[int, int], v: tuple[int, int]) -> tuple[int, int]:
          32   11      if v[1] == 0: return u
          26    5      q, r = divmod(u[1], v[1])
          26    2      w = (u[0] - q*v[0], r)    # w = u - q v
          26   82      return vgcd(v, w)
```

### `dlog_pohlig_hellman_iterative`: 11-bit input, solved

After 557 µs (with the profiler on).

`dlog_pohlig_hellman_iterative(2, 1000, 1979) = 1091`

```text
        hits    %  cryspy.dlog.dlog_pohlig_hellman_iterative
                   def dlog_pohlig_hellman_iterative(g: int, h: int, p: int) -> int:
           1    0      h %= p
           1   47      n = order_of(g, p)
           1    0      if h == 0 or pow(h, n, p) != 1:
           1    0      x, m = 0, 1
           4   45      for q in prime_list(n):
           3    0          g_m = pow(g, m, p)
           3    2          h_m = h * mult_inverse(pow(g, x, p), p) % p
           3    0          k = n // m // q
           3    5          j = dlog_window(pow(g_m, k, p), pow(h_m, k, p), p, order=q)
           3    0          x, m = x + m * j, m * q
           1    0      return x

        hits    %  cryspy.dlog.dlog_window
                   def dlog_window(g: int, h: int, p: int, order: int | None = None) -> int:
           3   30      window_size = isqrt(order or p) + 1
           3   52      g_inv = mult_inverse(g, p)
           3    4      window = {h * pow(g_inv, j, p) % p: j for j in range(window_size)}
           3    0      cur = 1
           3    4      step = pow(g, window_size, p)
           9    0      for i in range(window_size):
           9    4          if cur in window:
           3    4              return i * window_size + window[cur]
           6    0          cur = (cur * step) % p

        hits    %  cryspy.dlog.order_of
                   def order_of(g: int, p: int) -> int:
           1    0      n = p - 1
           4   99      for q in factorize(p - 1):
           3    1          while n % q == 0 and pow(g, n // q, p) == 1:
           1    0      return n

        hits    %  cryspy.dlog.prime_list
                   def prime_list(n: int) -> list[int]:
           1  100      return [q for q, e in factorize(n).items() for _ in range(e)]

        hits    %  cryspy.number_theory.factorize
                   def factorize(n: int) -> dict[int, int]:
           2    0      factors = {}
           2    0      if n < 2:
       2,460   47      for p in SMALL_PRIMES:
       2,464   52          while n % p == 0:
           6    0              factors[p] = factors.get(p, 0) + 1
           6    0              n //= p
           2    0      pieces = [n] if n > 1 else []
           2    0      while pieces:
                           else:
           2    1      return dict(sorted(factors.items()))

        hits    %  cryspy.number_theory.vgcd
                   def vgcd(u: tuple[int, int], v: tuple[int, int]) -> tuple[int, int]:
          26   12      if v[1] == 0: return u
          20    5      q, r = divmod(u[1], v[1])
          20   10      w = (u[0] - q*v[0], r)    # w = u - q v
          20   72      return vgcd(v, w)
```

### `dlog_rho`: 36-bit input, solved

After 384 ms (with the profiler on).

`dlog_rho(5, 44324547864, 56719608047) = 6253266561`

```text
        hits    %  cryspy.dlog.dlog_rho
                   def dlog_rho(g: int, h: int, p: int) -> int:
           1    0      h %= p
           1    0      n = order_of(g, p)
           1    0      if h == 0 or pow(h, n, p) != 1:
           1    0      def step(y, a, b):
           1    0      while True:
           1    0          a, b = random.randrange(n), random.randrange(n)
           1    0          start = (pow(g, a, p) * pow(h, b, p) % p, a, b)
           1    0          tortoise, hare = step(*start), step(*step(*start))
     239,810    6          while tortoise[0] != hare[0]:
     239,809   33              tortoise = step(*tortoise)
     239,809   61              hare = step(*step(*hare))
           1    0          _, a, b = tortoise
           1    0          _, A, B = hare
           1    0          u, v = (b - B) % n, (A - a) % n
           1    0          d = gcd(u, n)
           1    0          if v % d != 0 or d > 1000:
           1    0          x0 = (v // d) * mult_inverse(u // d, n // d) % (n // d)
           1    0          for i in range(d):
           1    0              x = x0 + i * (n // d)
           1    0              if pow(g, x, p) == h:
           1    0                  return x

        hits    %  cryspy.dlog.order_of
                   def order_of(g: int, p: int) -> int:
           1    0      n = p - 1
           3  100      for q in factorize(p - 1):
           2    0          while n % q == 0 and pow(g, n // q, p) == 1:
           1    0      return n
```

### `dlog_index_calculus`: 48-bit input, solved

After 28.1 s (with the profiler on).

`dlog_index_calculus(5, 139219520619086, 144902912320967) = 103468076890811`

```text
        hits    %  cryspy.dlog.dlog_index_calculus
                   def dlog_index_calculus(g: int, h: int, p: int, B: int | None = None) -> int:
           1    0      h %= p
           1    0      if h == 0:
           1    0      if p < 20:
           1    0      r = g if is_gen(g, p) else find_gen(p)
           1   98      table = index_calculus_table(r, p, B)
           1    2      log_h = index_calculus_descent(r, h, p, table)
           1    0      if r == g:
           1    0          return log_h

        hits    %  cryspy.dlog.index_calculus_descent
                   def index_calculus_descent(g: int, h: int, p: int, table: dict[int, int]) -> int:
           1    0      primes = sorted(table)
      34,059    0      while True:
      34,059    7          j = random.randrange(p - 1)
      34,059   92          e = is_smooth(h * pow(g, -j, p) % p, primes)
      34,059    1          if e is not None:
           1    0              return (sum(a * table[q] for a, q in zip(e, primes)) + j) % (p - 1)

        hits    %  cryspy.dlog.index_calculus_table
                   def index_calculus_table(g: int, p: int, B: int | None = None) -> dict[int, int]:
           1    0      if B is None:
           1    0          B = int(L(p) ** 0.5)
           1    0      primes = [q for q in primes_under(max(B, 10)) if q < p]
           1    0      systems = [EquationsMod(len(primes), q, e) for q, e in factorize(p - 1).items()]
   1,392,914    4      while not all(s.solved() for s in systems):
   1,392,913    7          y = random.randrange(p - 1)
   1,392,913   88          e = is_smooth(pow(g, y, p), primes)
   1,392,913    1          if e is not None:
         141    0              for s in systems:
          94    0                  s.add(e, y)
           1    0      logs = [s.answer() for s in systems]
          48    0      return {q: crt(*((answer[i], s.m) for answer, s in zip(logs, systems)))[0]
          48    0              for i, q in enumerate(primes)}
```
