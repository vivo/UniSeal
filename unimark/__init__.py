"""UniSeal reference implementation for post-hoc text watermarking."""

from .chunk import ContentIdentifier, ContentIdentifierChunk
from .codecs import (
    AsciiTagCodec,
    Codec,
    DEFAULT_CODEC,
    Segment,
    VSCodec,
    ZWCCodec,
    list_codecs,
    resolve_codec,
)
from .embed import (
    DEFAULT_MIN_TOKENS,
    DEFAULT_THRESHOLD,
    embed,
    embed_stream,
    gen_mark,
)
from .tokenizers.base import Token, char_tokenize, DEFAULT_BOUNDARIES
from .exceptions import (
    InvalidMagicError,
    InvalidVSCodepointError,
    PayloadTooLargeError,
    TruncatedChunkError,
    UnimarkError,
    UnsupportedVersionError,
)
from .extract import (
    ExtractionResult,
    count_chunks,
    extract,
    extract_chunks,
    extract_lenient,
    find_candidate_segments,
    parse_chunk_lenient,
    strip_watermark,
)


__version__ = "0.3.0"

__all__ = [
    "ContentIdentifier",
    "ContentIdentifierChunk",
    "embed",
    "embed_stream",
    "gen_mark",
    "DEFAULT_THRESHOLD",
    "DEFAULT_MIN_TOKENS",
    "Token",
    "char_tokenize",
    "DEFAULT_BOUNDARIES",
    "extract",
    "extract_lenient",
    "strip_watermark",
    "ExtractionResult",
    "extract_chunks",
    "count_chunks",
    "find_candidate_segments",
    "parse_chunk_lenient",
    "Codec",
    "Segment",
    "AsciiTagCodec",
    "ZWCCodec",
    "resolve_codec",
    "list_codecs",
    "DEFAULT_CODEC",
    "UnimarkError",
    "InvalidVSCodepointError",
    "InvalidMagicError",
    "UnsupportedVersionError",
    "TruncatedChunkError",
    "PayloadTooLargeError",
    "__version__",
]
