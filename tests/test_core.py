"""Check the public API with deterministic synthetic inputs."""

import pytest

from uniseal import (ContentIdentifier, ContentIdentifierChunk, UniSealError, embed,
                     embed_stream, extract, extract_chunks, list_codecs, resolve_codec,
                     strip_watermark)
from uniseal.tokenizers import get_tokenizer, list_tokenizers

CODECS = ("ascii_tag", "vs", "zwc")


@pytest.fixture
def identifier():
    return ContentIdentifier(b"\x00\x01\x02\x03", 1, 1700000000000, "demo")


def test_public_scope():
    assert issubclass(UniSealError, Exception)
    assert tuple(list_codecs()) == CODECS
    assert set(list_tokenizers()) == {"cl100k", "o200k", "gemma2", "gemma4"}
    with pytest.raises(FileNotFoundError):
        get_tokenizer("gemma4", "absent/tokenizer.json")


@pytest.mark.parametrize("codec", CODECS)
def test_embed_extract(codec, identifier):
    original = "A public example.\n\n" * 50
    chunk = ContentIdentifierChunk(identifier)
    mark = resolve_codec(codec).encode(chunk.to_bytes())
    marked, positions = embed(original, mark)

    assert positions and all(marked[start:start + length] == mark for start, length in positions)
    assert extract(marked, codec=codec) == [identifier]
    assert len(extract_chunks(marked, codec=codec)) == 1
    assert extract(original, codec=codec) == []
    assert strip_watermark(marked, codec=codec) == original
    assert embed("Short.", mark) == ("Short.", [])
    assert "".join(piece for piece, _ in embed_stream([original[:43], original[43:]], mark)) == marked
