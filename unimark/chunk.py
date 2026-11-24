"""Version 1 format: CI magic (2 bytes), version (1), payload length (1), and payload."""

import os
import time

from .exceptions import (
    InvalidMagicError,
    PayloadTooLargeError,
    TruncatedChunkError,
    UnsupportedVersionError,
)


MAGIC = b"CI"
VERSION = 0x01

NONCE_SIZE = 4
PROVIDER_SIZE = 2
TIMESTAMP_SIZE = 6
PAYLOAD_FIXED_SIZE = NONCE_SIZE + PROVIDER_SIZE + TIMESTAMP_SIZE

PROVIDER_MAX = (1 << (PROVIDER_SIZE * 8)) - 1
TIMESTAMP_MAX = (1 << (TIMESTAMP_SIZE * 8)) - 1

HEADER_SIZE = 4

MAX_PAYLOAD_SIZE = 255


class ContentIdentifier:
    """A payload with a 4-byte nonce, 2-byte provider ID, 6-byte timestamp, and UTF-8 model label."""

    __slots__ = ("nonce", "provider", "timestamp_ms", "model")

    def __init__(self, nonce, provider, timestamp_ms, model):
        if not isinstance(nonce, (bytes, bytearray)):
            raise TypeError('nonce must be bytes or bytearray')
        if len(nonce) != NONCE_SIZE:
            raise ValueError('nonce must be %d bytes' % NONCE_SIZE)
        if not 0 <= provider <= PROVIDER_MAX:
            raise ValueError('provider must be between 0 and %d' % PROVIDER_MAX)
        if not 0 <= timestamp_ms <= TIMESTAMP_MAX:
            raise ValueError('timestamp_ms must be between 0 and %d' % TIMESTAMP_MAX)
        if not isinstance(model, str):
            raise TypeError('model must be a string')

        self.nonce = bytes(nonce)
        self.provider = provider
        self.timestamp_ms = timestamp_ms
        self.model = model

    def to_payload(self):
        result = bytearray()
        result += self.nonce
        result += self.provider.to_bytes(PROVIDER_SIZE, "big")
        result += self.timestamp_ms.to_bytes(TIMESTAMP_SIZE, "big")
        result += self.model.encode("utf-8")
        return bytes(result)

    @classmethod
    def from_payload(cls, data):
        if len(data) < PAYLOAD_FIXED_SIZE:
            raise TruncatedChunkError(
                'Payload needs at least %d bytes; got %d' % (PAYLOAD_FIXED_SIZE, len(data))
            )
        nonce = bytes(data[0:4])
        provider = int.from_bytes(data[4:6], "big")
        timestamp_ms = int.from_bytes(data[6:12], "big")
        try:
            model = bytes(data[12:]).decode("utf-8")
        except UnicodeDecodeError as e:
            raise TruncatedChunkError('Model label is not valid UTF-8: %s' % e)
        return cls(nonce, provider, timestamp_ms, model)

    @classmethod
    def generate(cls, provider, model):
        nonce = os.urandom(NONCE_SIZE)
        timestamp_ms = int(time.time() * 1000)
        return cls(nonce, provider, timestamp_ms, model)

    def __eq__(self, other):
        if not isinstance(other, ContentIdentifier):
            return False
        return (
            self.nonce == other.nonce
            and self.provider == other.provider
            and self.timestamp_ms == other.timestamp_ms
            and self.model == other.model
        )

    def __hash__(self):
        return hash((self.nonce, self.provider, self.timestamp_ms, self.model))

    def __repr__(self):
        return (
            "ContentIdentifier(nonce=%s, provider=%s, timestamp_ms=%d, model=%r)"
            % (self.nonce.hex(), format(self.provider, "016b"),
               self.timestamp_ms, self.model)
        )


class ContentIdentifierChunk:
    """A versioned binary identifier chunk. Version 1 has no authentication field."""

    __slots__ = ("identifier", "magic", "version", "length", "payload", "_bytes")

    def __init__(self, identifier, magic=MAGIC, version=VERSION):
        if not isinstance(identifier, ContentIdentifier):
            raise TypeError('identifier must be a ContentIdentifier')

        payload = identifier.to_payload()
        if len(payload) > MAX_PAYLOAD_SIZE:
            raise PayloadTooLargeError(
                'Payload length %d exceeds %d bytes; shorten the model label'
                % (len(payload), MAX_PAYLOAD_SIZE)
            )

        self.identifier = identifier
        self.magic = magic
        self.version = version
        self.length = len(payload)
        self.payload = payload
        self._bytes = None

    def to_bytes(self):
        if self._bytes is None:
            result = bytearray()
            result += self.magic
            result.append(self.version)
            result.append(self.length)
            result += self.payload
            self._bytes = bytes(result)
        return self._bytes

    @classmethod
    def from_bytes(cls, data):
        if len(data) < HEADER_SIZE:
            raise TruncatedChunkError(
                'Input needs a header of at least %d bytes' % HEADER_SIZE
            )

        magic = bytes(data[0:2])
        if magic != MAGIC:
            raise InvalidMagicError(
                'Invalid magic prefix: expected %r, got %r' % (MAGIC, magic)
            )

        version = data[2]
        if version != VERSION:
            raise UnsupportedVersionError(
                'Unsupported version: 0x%02X' % version
            )

        length = data[3]
        end = HEADER_SIZE + length
        if len(data) < end:
            raise TruncatedChunkError(
                'Payload is shorter than the declared length of %d bytes' % length
            )

        payload = bytes(data[HEADER_SIZE:end])
        identifier = ContentIdentifier.from_payload(payload)
        return cls(identifier, magic=magic, version=version)

    def __eq__(self, other):
        if not isinstance(other, ContentIdentifierChunk):
            return False
        return self.to_bytes() == other.to_bytes()

    def __hash__(self):
        return hash(self.to_bytes())

    def __repr__(self):
        return (
            "ContentIdentifierChunk(magic=%r, version=0x%02X, length=%d, identifier=%r)"
            % (self.magic, self.version, self.length, self.identifier)
        )
