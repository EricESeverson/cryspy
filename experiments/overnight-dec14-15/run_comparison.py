"""Compare Brandon's six generators with bounded-memory bit statistics."""

import argparse
from datetime import datetime
import hashlib
from itertools import islice
import json
from pathlib import Path
from random import Random
import sys
from time import perf_counter

import numpy as np

NAMES = ("lcg", "lfsr", "mt19937", "bbs", "sha256", "chacha20")
TAPS = [16, 14, 13, 11]
LCG_A, LCG_C, LCG_M = 1664525, 1013904223, 2**32
BBS_P, BBS_Q = 2147483647, 1000000007
LAGS = (1, 2, 4, 8, 16, 32, 50)


def original(prng, name, seed, words):
    if name == "lcg":
        return prng.linear_congruential_generator(seed, LCG_A, LCG_C, LCG_M, words)
    if name == "lfsr":
        return prng.linear_feedback_shift_register(seed, TAPS, 16, words, 32)
    if name == "mt19937":
        return prng.mersenne_twister(seed, words)
    if name == "bbs":
        return prng.blum_blum_shub(seed, BBS_P, BBS_Q, words, 32)
    if name == "sha256":
        return prng.hash_based_generator(seed, words, 32)
    return prng.chacha20(seed, words)


def mt_words(seed):
    """Stateful version of the branch's MT19937 loop."""
    mask = 0xFFFFFFFF
    state = [seed]
    for i in range(1, 624):
        prev = state[-1]
        state.append((1812433253 * (prev ^ (prev >> 30)) + i) & mask)
    while True:
        for i in range(624):
            y = (state[i] & 0x80000000) | (state[(i+1) % 624] & 0x7FFFFFFF)
            state[i] = state[(i+397) % 624] ^ (y >> 1)
            if y & 1:
                state[i] ^= 0x9908B0DF
        for y in state:
            y ^= y >> 11
            y ^= (y << 7) & 0x9D2C5680
            y ^= (y << 15) & 0xEFC60000
            yield y ^ (y >> 18)


def bbs_words(seed):
    modulus = BBS_P * BBS_Q
    state = seed*seed % modulus
    while True:
        word = 0
        for _ in range(32):
            state = state*state % modulus
            word = (word << 1) | (state & 1)
        yield word


def sha_words(seed):
    prefix = seed.to_bytes(8, "big")
    counter = 0
    while True:
        block = hashlib.sha256(prefix + counter.to_bytes(8, "big")).digest()
        for i in range(0, 32, 4):
            yield int.from_bytes(block[i:i+4], "big")
        counter += 1


def chacha_words(prng, seed):
    key = seed.to_bytes(32, "little")
    nonce = bytes(12)
    counter = 0
    while counter < 2**32:
        yield from prng.chacha20_block(key, counter, nonce)
        counter += 1
    raise ValueError("ChaCha20 counter exhausted")


REVERSE = [int(f"{x:08b}"[::-1], 2) for x in range(256)]


def lfsr_words(state):
    """Brandon's fixed 16-bit taps, eight steps at once, same bit order."""
    while True:
        word = 0
        for _ in range(4):
            # The next eight feedback bits use only current bits 0 through 12.
            feedback = (state ^ (state >> 2) ^ (state >> 3) ^ (state >> 5)) & 255
            word = (word << 8) | REVERSE[state & 255]
            state = (state >> 8) | (feedback << 8)
        yield word


class Stream:
    def __init__(self, prng, name, seed, fast_lfsr=False):
        self.prng, self.name, self.state = prng, name, seed
        streams = {"mt19937": mt_words, "bbs": bbs_words, "sha256": sha_words}
        if fast_lfsr and name == "lfsr":
            self.words = lfsr_words(seed)
            self.name = "lfsr-byte"
        elif name in streams:
            self.words = streams[name](seed)
        elif name == "chacha20":
            self.words = chacha_words(prng, seed)

    def take(self, count):
        if self.name == "lcg":
            words = original(self.prng, self.name, self.state, count)
            self.state = words[-1]
            return words
        if self.name == "lfsr":
            words = original(self.prng, self.name, self.state, count+1)
            # The next 16 output bits are the current register, low bit first.
            self.state = int(f"{words.pop():032b}"[:16][::-1], 2)
            return words
        return list(islice(self.words, count))


class BitStats:
    def __init__(self):
        self.bits = self.ones = self.longest = self.carry = 0
        self.last = None
        self.tail = np.empty(0, dtype=np.uint8)
        self.runs = np.zeros(34, dtype=np.int64)
        self.pairs = np.zeros((len(LAGS), 4), dtype=np.int64)

    def update(self, chunk):
        self.bits += len(chunk)
        self.ones += int(chunk.sum())
        data = np.concatenate((self.tail, chunk))
        for i, lag in enumerate(LAGS):
            start = max(lag, len(self.tail))
            if start < len(data):
                joint = 2*data[start-lag:len(data)-lag] + data[start:]
                self.pairs[i] += np.bincount(joint, minlength=4)
        self.tail = data[-max(LAGS):].copy()

        boundaries = np.flatnonzero(chunk[:-1] != chunk[1:]) + 1
        lengths = np.diff(np.concatenate(([0], boundaries, [len(chunk)])))
        if self.carry:
            if chunk[0] == self.last:
                lengths[0] += self.carry
            else:
                self.runs[min(self.carry, 33)] += 1
        self.runs += np.bincount(np.minimum(lengths[:-1], 33), minlength=34)
        self.carry = int(lengths[-1])
        self.last = int(chunk[-1])
        self.longest = max(self.longest, int(lengths.max()))

    def summary(self):
        runs = self.runs.copy()
        if self.carry:
            runs[min(self.carry, 33)] += 1
        return {"bits": self.bits, "ones": self.ones, "longest_run": self.longest,
                "run_counts_1_to_32_and_33_plus": runs[1:].tolist(),
                "pair_counts_by_lag": dict(zip(LAGS, self.pairs.tolist(), strict=True))}


def write(log, record):
    log.write(json.dumps(record) + "\n")
    print(record["generator"], record["seed"], record["mode"], record["bits"], flush=True)


def run_seed(prng, args, name, index, log):
    rng = Random(f"Brandon PRNG comparison {name} seed {index}")
    limits = {"lcg": 2**32, "lfsr": 2**16, "mt19937": 2**32,
              "bbs": min(BBS_P, BBS_Q), "sha256": 2**64, "chacha20": 2**256}
    seed = rng.randrange(2, limits[name])
    direct_words = min(8192, 2**args.bit_powers[0]//32)
    before = perf_counter()
    reference = original(prng, name, seed, direct_words)
    seconds = perf_counter() - before
    fast = args.fast_lfsr and name == "lfsr"
    check = Stream(prng, name, seed, fast)
    half = direct_words//2
    if check.take(half) + check.take(direct_words-half) != reference:
        raise ValueError(f"{name} batched stream diverged from the branch function")
    write(log, {"generator": name, "seed": seed, "seed_index": index, "mode": "original",
                "bits": 32*direct_words, "generation_seconds": seconds})

    stream = Stream(prng, name, seed, fast)
    all_bits, low_bits = BitStats(), BitStats()
    byte_counts = np.zeros(256, dtype=np.int64)
    count = 0
    generation = analysis = 0.0
    for exponent in args.bit_powers:
        target = 2**exponent//32
        while count < target:
            if datetime.now() >= args.stop_at:
                return False
            before = perf_counter()
            words = stream.take(min(args.batch_words, target-count))
            t1 = perf_counter()
            generation += t1-before
            values = np.asarray(words, dtype=">u4")
            as_bytes = values.view(np.uint8)
            all_bits.update(np.unpackbits(as_bytes))
            low_bits.update((values & 1).astype(np.uint8))
            byte_counts += np.bincount(as_bytes, minlength=256)
            count += len(words)
            analysis += perf_counter()-t1
        write(log, {"generator": name, "seed": seed, "seed_index": index, "mode": "batched",
                    "implementation": "lfsr-byte" if fast else "baseline",
                    "bits": 32*count, "generation_seconds": generation, "analysis_seconds": analysis,
                    "all_bits": all_bits.summary(), "low_bits": low_bits.summary(),
                    "byte_counts": byte_counts.tolist()})
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("stop_at", type=datetime.fromisoformat)
    parser.add_argument("--generators", nargs="+", choices=NAMES, default=NAMES)
    parser.add_argument("--bit-powers", nargs="+", type=int, default=[18, 22, 26, 28])
    parser.add_argument("--seed-start", type=int, default=0)
    parser.add_argument("--seeds", type=int, default=6)
    parser.add_argument("--batch-words", type=int, default=4096)
    parser.add_argument("--fast-lfsr", action="store_true", help="use byte steps for the batched LFSR")
    args = parser.parse_args()
    if args.bit_powers != sorted(set(args.bit_powers)) or min(args.bit_powers) < 6:
        parser.error("bit powers must be strictly increasing and at least 6")
    if min(args.seeds, args.batch_words) <= 0:
        parser.error("seed count and batch size must be positive")
    sys.path.insert(0, str(args.source.resolve()))
    from cryspy import prng

    with args.output.open("x", buffering=1) as log:
        for index in range(args.seed_start, args.seed_start+args.seeds):
            for name in args.generators:
                if datetime.now() >= args.stop_at or not run_seed(prng, args, name, index, log):
                    return


if __name__ == "__main__":
    main()
