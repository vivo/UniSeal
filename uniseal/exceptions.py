"""Exceptions raised by the reference implementation."""


class UniSealError(Exception):
    """Base exception for UniSeal errors."""
    pass


class InvalidVSCodepointError(UniSealError):
    """A variation selector falls outside the carrier alphabet."""
    pass


class InvalidMagicError(UniSealError):
    """The identifier chunk has an invalid magic prefix."""
    pass


class UnsupportedVersionError(UniSealError):
    """The identifier chunk version is unsupported."""
    pass


class TruncatedChunkError(UniSealError):
    """The input does not contain a complete identifier chunk."""
    pass


class PayloadTooLargeError(UniSealError):
    """The payload is longer than the one-byte length field can represent."""
    pass
