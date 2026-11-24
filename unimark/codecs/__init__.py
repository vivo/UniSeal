"""Register the tag, variation-selector, and zero-width codecs."""

from . import ascii_tag, vs, zwc  # noqa: F401
from .ascii_tag import AsciiTagCodec
from .base import Codec, DEFAULT_CODEC, Segment, list_codecs, register, resolve_codec
from .vs import VSCodec
from .zwc import ZWCCodec


__all__ = [
    "Codec",
    "Segment",
    "register",
    "resolve_codec",
    "list_codecs",
    "DEFAULT_CODEC",
    "VSCodec",
    "AsciiTagCodec",
    "ZWCCodec",
]
