import hashlib

def sha256_int(n: int) -> int:
    """Convert n to bytes and hash with sha256

    Args:
        n: integer to hash

    Returns:
        Sha256 hash of n as an integer.
    """

    if n < 0:
        raise ValueError("n must be nonnegative")

    length = max(1, (n.bit_length() + 7) // 8)
    data = n.to_bytes(length, byteorder="big")

    digest = hashlib.sha256(data).digest()
    return int.from_bytes(digest, byteorder="big")

def sha256_bytes(b: bytes) -> int:
    """Hash bytes with sha256

    Args:
        b: bytes to hash

    Returns:
        Sha256 hash of b as an integer.
    """
    digest = hashlib.sha256(b).digest()
    return int.from_bytes(digest, byteorder="big")

def sha256_string(s: str) -> int:
    """Encode s as UTF-8 and hash with sha256

    Args:
        s: string to hash

    Returns:
        Sha256 hash of s as an integer.
    """
    return sha256_bytes(s.encode("utf-8"))

def sha256(m) -> int:
    """General sha256 for int, bytes, or string input.

    Args:
        m: an int, bytes (or bytearray), or str to hash

    Returns:
        Sha256 hash of m as an integer.
    """
    # bool is a subclass of int; reject it so True doesn't silently hash as 1
    if isinstance(m, bool):
        raise TypeError("cannot hash a bool")
    if isinstance(m, int):
        return sha256_int(m)
    if isinstance(m, (bytes, bytearray)):
        return sha256_bytes(bytes(m))
    if isinstance(m, str):
        return sha256_string(m)
    raise TypeError(f"cannot hash type {type(m).__name__}")
