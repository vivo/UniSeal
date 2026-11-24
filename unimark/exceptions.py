"""Exceptions raised by the reference implementation."""


class UnimarkError(Exception):
    """Base exception for UniSeal errors."""
    pass


class InvalidVSCodepointError(UnimarkError):
    """A variation selector falls outside the carrier alphabet."""
    pass


class InvalidMagicError(UnimarkError):
    """The identifier chunk has an invalid magic prefix."""
    pass


class UnsupportedVersionError(UnimarkError):
    """The identifier chunk version is unsupported."""
    pass


class TruncatedChunkError(UnimarkError):
    """The input does not contain a complete identifier chunk."""
    pass


class PayloadTooLargeError(UnimarkError):
    """The payload is longer than the one-byte length field can represent."""
    pass
