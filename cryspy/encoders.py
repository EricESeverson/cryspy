"""Encoders: turn a message into bytes and back."""
from abc import ABC, abstractmethod


class Encoder(ABC):
    """Turns a message into bytes and back. Every encoder writes both ways."""
    @abstractmethod
    def encode(self, message: str) -> bytes:
        """Turns a message into bytes.

        Args:
            message: the text to encode.

        Returns:
            The bytes; decode gives back the same message.
        """
        ...

    @abstractmethod
    def decode(self, data: bytes) -> str:
        """Turns bytes back into the message. Inverse of encode.

        Args:
            data: bytes made by encode.

        Returns:
            The original message.
        """
        ...


class TextEncoder(Encoder):
    """Encodes text with a standard text encoding.

    Args:
        encoding: the name of the encoding, "utf-8" by default.
    """
    def __init__(self, encoding: str = "utf-8") -> None:
        self.encoding = encoding

    def encode(self, message: str) -> bytes:
        """Encodes message with self.encoding."""
        return message.encode(self.encoding)

    def decode(self, data: bytes) -> str:
        """Decodes data with self.encoding. Inverse of encode."""
        return data.decode(self.encoding)
