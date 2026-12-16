"""Compression encoders: LZ77, then a huffman code."""
from collections import Counter
from collections.abc import Hashable, Sequence

from .encoders import Encoder
from .stack import Blocker


class CompressionEncoder(Encoder):
    """Compress using LZ77 and huffman.

    Given an alphabet and optionally letter weights, compresses
    and decompresses from a string to a bit string or bytes with
    LZ77 + huffman encoding.

    Args:
        alphabet: a sequence of hashable symbols. A string of
            characters works.
        letter_weights: counts or frequencies of each character
            to create the huffman tree. If not supplied, assumes
            a uniform distribution.
    """

    def __init__(self, alphabet: Sequence[Hashable], letter_weights: dict[Hashable, float] | None = None) -> None:
        self.alphabet = alphabet
        if letter_weights is None:
            letter_weights = {c: 1 for c in alphabet}
        self.code = create_huffman_tree(letter_weights)

    def compress(self, message: Sequence) -> str:
        """Compress using LZ77 and huffman encoding.
        
        Args:
            message: a string with each letter in `self.alphabet`.

        Returns:
            Compressed bitstring.
        """

        for c in message:
            if c not in self.code:
                raise ValueError(f"{c!r} is not in the alphabet")
        LZ77_list = LZ77_encode(message, self.code)
        return LZ77_to_bits(LZ77_list, self.code)

    def decompress(self, bits: str) -> Sequence:
        """Decompress using LZ77 and huffman encoding.
        
        Args:
            bits: bit string from `self.compress`.

        Returns:
            Decompressed message.
        """

        LZ77_list = bits_to_LZ77(bits, self.code)
        symbols = LZ77_decode(LZ77_list)
        # give back the same kind of sequence as the alphabet
        if isinstance(self.alphabet, str):
            return "".join(symbols)
        if isinstance(self.alphabet, (bytes, bytearray)):
            return bytes(symbols)
        return symbols

    def encode(self, message: Sequence) -> bytes:
        """Compress using LZ77 and huffman encoding, then encode into bytes.
        
        Args:
            message: a string with each letter in `self.alphabet`.

        Returns:
            Compressed and encoded bytes.
        """

        # Blocker pads, with 8-bit blocks
        return bytes(Blocker(8).block_bits(self.compress(message)))

    def decode(self, data: bytes) -> str:
        """Decode and decompress from bytes using LZ77 and huffman encoding.
        
        Args:
            data: compressed bytes message from `self.encode`.

        Returns:
            Decoded and decompressed message.
        """

        return self.decompress(Blocker(8).deblock_bits(list(data)))


class TextCompressionEncoder(CompressionEncoder):
    """Compress text: UTF-8 encode it, then LZ77 and huffman on the bytes.

    Args:
        corpus: sample text whose byte frequencies build the huffman tree.
            If not supplied, assumes a uniform distribution on bytes.
    """

    def __init__(self, corpus: str | None = None) -> None:
        letter_weights = None
        if corpus is not None:
            counts = Counter(corpus.encode("utf-8"))
            # + 1 so every byte gets a code, even one the corpus never uses
            letter_weights = {b: counts[b] + 1 for b in range(256)}
        super().__init__(bytes(range(256)), letter_weights)

    def encode(self, message: str) -> bytes:
        """UTF-8 encode, then compress into bytes."""
        return super().encode(message.encode("utf-8"))

    def decode(self, data: bytes) -> str:
        """Decompress, then UTF-8 decode."""
        return super().decode(data).decode("utf-8")


class LZ77_Entry:
    """An entry in an LZ77 table.

    Args:
        is_literal: whether the entry is a literal.
        val: either a literal in the alphabet, or a tuple of two ints
            representing a match clause.
    """

    def __init__(self, is_literal: bool, val):
        self.is_literal = is_literal
        self.val = val


def LZ77_encode(message: Sequence, code: dict[Hashable, str]) -> list[LZ77_Entry]:
    """Compress message using LZ77. O(len(message)^3). Inverse of `LZ77_decode`.

    Args:
        message: the symbols to compress.
        code: the Huffman code, used to tell whether a match costs fewer
            bits than its literals.

    Returns:
        A list of literals and (distance, length) matches.
    """

    out = []
    i = 0
    while i < len(message):
        longest_m = 0
        longest_start = 0
        for j in range(i - 1, -1, -1):
            # count how many symbols match starting at i and at j
            m = 0
            while i + m < len(message) and message[i + m] == message[j + m]:
                m += 1
            if longest_m < m:
                longest_start = j
                longest_m = m

        d = i - longest_start
        literal_bits = sum(1 + len(code[c]) for c in message[i:i + longest_m])
        if longest_m >= 2 and match_bits(i, d, longest_m) < literal_bits:
            out.append(LZ77_Entry(False, (d, longest_m)))
            i += longest_m
        else:
            out.append(LZ77_Entry(True, message[i]))
            i += 1
    return out


def match_bits(i: int, d: int, m: int) -> int:
    """The number of bits LZ77_to_bits uses for a match at position i.

    Args:
        i: the position of the match in the message.
        d: how far back the match starts.
        m: the length of the match.

    Returns:
        1 flag bit, plus ceil(log2 i) bits for d - 1, plus 2 * (bits of m) - 1
        bits for m.
    """
    return 1 + (i - 1).bit_length() + (2 * m.bit_length() - 1)


def LZ77_decode(lst: list[LZ77_Entry]) -> list:
    """Decompress lst using LZ77. O(len(message)). Inverse of `LZ77_encode`.

    Args:
        lst: the entries from LZ77_encode.

    Returns:
        The decompressed symbols, as a list.
    """

    out = []
    for a in lst:
        if a.is_literal:
            out.append(a.val)
            continue

        d, m = a.val
        start = len(out) - d
        # copying one symbol at a time lets a match overlap itself (d < m)
        for k in range(m):
            out.append(out[start + k])

    return out


def LZ77_to_bits(LZ77_list: list[LZ77_Entry], code: dict[Hashable, str]) -> str:
    """Encode an LZ77 list into a bit string. Inverse of `bits_to_LZ77`.

    Each literal character `c` in LZ77_list gets encoded as a `0` followed
    by `code[c]`. Each match clause `(d, m)` after `i` decoded characters 
    gets encoded as a `1`, followed by `d-1` written in binary with the same
    number of bits as `i-1`, followed by `m` written with the Elias gamma code.

    Args:
        LZ77_list: the entries from LZ77_encode.
        code: the huffman tree from create_huffman_tree.

    Returns:
        The bit string representing LZ77_list.
    """

    bits = []
    i = 0  # how many symbols have been encoded so far

    for a in LZ77_list:
        if a.is_literal:
            bits.append("0")
            bits.append(code[a.val])
            i += 1
            continue

        bits.append("1")
        d, m = a.val

        width = (i - 1).bit_length()
        if width > 0:
            bits.append(_to_binary(d - 1, width))

        m_bitstr = bin(m)[2:]
        bits.append("0" * (len(m_bitstr) - 1))
        bits.append(m_bitstr)
        i += m

    return "".join(bits)


def _to_binary(n: int, width: int) -> str:
    """Writes n in binary with leading zeros, width bits in all."""
    n_bitstr = bin(n)[2:]
    return ("0" * (width - len(n_bitstr))) + n_bitstr


def bits_to_LZ77(bits: str, code: dict[Hashable, str]) -> list[LZ77_Entry]:
    """Decode a bit string into an LZ77 list. Inverse of `LZ77_to_bits`.

    Args:
        bits: the bit string of an encoded LZ77 list.
        code: the huffman tree from create_huffman_tree.

    Returns:
        The LZ77 list from bits.
    """
    letter_of = {code[c]: c for c in code}
    k = 0  # position in bits
    i = 0  # how many symbols have been decoded so far
    out = []
    while k < len(bits):
        if bits[k] == "0":
            # literal: read bits until they spell a Huffman code
            k += 1
            word = bits[k]
            while word not in letter_of:
                k += 1
                word += bits[k]
            k += 1
            out.append(LZ77_Entry(True, letter_of[word]))
            i += 1
        else:
            k += 1
            # d - 1 in a fixed ceil(log2 i) bits
            width = (i - 1).bit_length()
            d = 0
            for _ in range(width):
                d <<= 1
                if bits[k] == "1":
                    d += 1
                k += 1
            d += 1
            # m: count zeros to get the width, then read that many bits
            width = 1
            while bits[k] == "0":
                k += 1
                width += 1
            m = 0
            for _ in range(width):
                m <<= 1
                if bits[k] == "1":
                    m += 1
                k += 1
            out.append(LZ77_Entry(False, (d, m)))
            i += m
    return out


def create_huffman_tree(letter_weights: dict[Hashable, float]) -> dict[Hashable, str]:
    """Build a Huffman code. O(n log n) in the alphabet size.

    Args:
        letter_weights: the frequency of each character in an alphabet.

    Returns:
        A dict mapping each character to its prefix free string of 0s and 1s.

    Raises:
        ValueError: if there are fewer than two letters.
    """

    if len(letter_weights) < 2:
        raise ValueError("A Huffman code needs at least two letters")

    class TreeNode:
        """A node of the Huffman tree: a letter at a leaf, None inside."""
        def __init__(self, letter, weight: float, left, right):
            self.letter = letter
            self.weight = weight
            self.left = left
            self.right = right

        def __lt__(self, other):
            return self.weight < other.weight

    nodes = MinHeap()

    for letter in letter_weights:
        nodes.insert(TreeNode(letter, letter_weights[letter], None, None))

    while len(nodes) > 1:
        a = nodes.pop()
        b = nodes.pop()
        nodes.insert(TreeNode(None, a.weight + b.weight, a, b))

    encodings = {}

    def dfs(node: TreeNode, prefix: str):
        """Gives every leaf below node its code: prefix, then 0 left, 1 right."""
        if node.left is None:
            encodings[node.letter] = prefix
            return

        dfs(node.left, prefix + "0")
        dfs(node.right, prefix + "1")

    dfs(nodes.pop(), "")

    return encodings


class MinHeap:
    """Implements a min-heap with a binary indexed tree.

    Insertion and popping are O(log n).
    """

    def __init__(self) -> None:
        self.lst = []
        self.size = 0

    def __len__(self) -> int:
        return self.size

    def _swap(self, a: int, b: int) -> None:
        """Swaps two elements in the BIT

        Args:
            a: first index
            b: second index
        """

        temp = self.lst[a]
        self.lst[a] = self.lst[b]
        self.lst[b] = temp

    def insert(self, element) -> None:
        """Inserts an element to the heap.

        Args:
            element: element to be inserted
        """

        self.lst.append(element)
        cur = self.size
        self.size += 1

        while cur > 0:
            parent = (cur - 1) // 2
            if self.lst[parent] < self.lst[cur]:
                break
            self._swap(parent, cur)
            cur = parent

    def pop(self):
        """Removes and returns the least element in the heap.
        
        Returns:
            The least element in the heap.

        Raises:
            IndexError if the heap is empty
        """

        if self.size == 0:
            raise IndexError("Cannot pop from an empty heap")

        top = self.lst[0]
        self.size -= 1

        if self.size == 0:
            self.lst = []
            return top

        self.lst[0] = self.lst.pop()

        cur = 0
        while cur < self.size:
            left = 2 * cur + 1
            right = 2 * cur + 2

            # swap with the smaller child, so the smallest of the three ends up on top
            smallest = cur
            if left < self.size and self.lst[left] < self.lst[smallest]:
                smallest = left
            if right < self.size and self.lst[right] < self.lst[smallest]:
                smallest = right
            if smallest == cur:
                break
            self._swap(cur, smallest)
            cur = smallest

        return top
