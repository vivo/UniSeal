"""Place repeated watermark blocks in generated text without model access."""

from .chunk import ContentIdentifier, ContentIdentifierChunk
from .codecs import resolve_codec, DEFAULT_CODEC
from .tokenizers.base import char_tokenize, DEFAULT_BOUNDARIES


DEFAULT_THRESHOLD = 200

DEFAULT_MIN_TOKENS = 200


_NEWLINE_CHARS = "\n\r"


def _retreat_over_newlines(text, cut):
    if cut > 0 and text[cut - 1] in _NEWLINE_CHARS:
        j = cut - 1
        while j > 0 and text[j - 1] in _NEWLINE_CHARS:
            j -= 1
        return j
    return cut


def _encode_cid_chunk(cid_chunk, codec):
    return codec.encode(cid_chunk.to_bytes())


def gen_mark(provider, model, codec=DEFAULT_CODEC):
    """Encode a version 1 identifier using a selected carrier."""
    cid = ContentIdentifier.generate(provider=provider, model=model)
    cid_chunk = ContentIdentifierChunk(cid)
    return _encode_cid_chunk(cid_chunk, resolve_codec(codec))


def embed(text, mark_str, threshold=DEFAULT_THRESHOLD,
          min_tokens=DEFAULT_MIN_TOKENS,
          tokenizer=None):
    """Return marked text and insertion spans. Thresholds count code points unless a tokenizer is supplied."""
    if threshold <= 0:
        raise ValueError('threshold must be a positive integer')
    if min_tokens < 0:
        raise ValueError('min_tokens must be a nonnegative integer')
    if not text:
        return "", []

    mark_len = len(mark_str)

    insert_after = []

    if tokenizer is None:
        delta = 0
        token_count = 0
        for i, ch in enumerate(text, 1):
            token_count += 1
            delta += 1
            if token_count >= min_tokens and ch in DEFAULT_BOUNDARIES and delta > threshold:
                insert_after.append(_retreat_over_newlines(text, i))
                delta = 0
        if token_count < min_tokens:
            return text, []
        if delta > 0:
            insert_after.append(len(text))
    else:
        orig_pos = 0
        delta = 0
        token_count = 0
        for tok in tokenizer(text):
            orig_pos += len(tok.text)
            token_count += 1
            delta += 1
            if token_count >= min_tokens and tok.is_boundary and delta > threshold:
                insert_after.append(_retreat_over_newlines(text, orig_pos))
                delta = 0
        if token_count < min_tokens:
            return text, []
        if delta > 0:
            insert_after.append(orig_pos)

    parts = []
    positions = []
    prev = 0
    output_pos = 0

    for cut in insert_after:
        if cut <= prev:
            continue
        segment = text[prev:cut]
        parts.append(segment)
        output_pos += len(segment)
        parts.append(mark_str)
        positions.append((output_pos, mark_len))
        output_pos += mark_len
        prev = cut

    if prev < len(text):
        parts.append(text[prev:])

    return "".join(parts), positions


def embed_stream(stream, mark_str, threshold=DEFAULT_THRESHOLD,
                 min_tokens=DEFAULT_MIN_TOKENS,
                 tokenizer=None):
    """Yield portions of marked text and their insertion spans from a text stream."""
    if threshold <= 0:
        raise ValueError('threshold must be a positive integer')
    if min_tokens < 0:
        raise ValueError('min_tokens must be a nonnegative integer')

    mark_len = len(mark_str)

    char_count = 0
    delta = 0
    total_tokens = 0
    nl_buffer = ""
    mark_before_run = False

    for C_j in stream:
        parts = []
        positions = []

        if tokenizer is None:
            for ch in C_j:
                if ch in _NEWLINE_CHARS:
                    total_tokens += 1
                    delta += 1
                    nl_buffer += ch
                    if total_tokens >= min_tokens and delta > threshold:
                        mark_before_run = True
                        delta = 0
                else:
                    if mark_before_run:
                        parts.append(mark_str)
                        positions.append((char_count, mark_len))
                        char_count += mark_len
                        mark_before_run = False
                    if nl_buffer:
                        parts.append(nl_buffer)
                        char_count += len(nl_buffer)
                        nl_buffer = ""
                    total_tokens += 1
                    delta += 1
                    parts.append(ch)
                    char_count += 1
                    if (total_tokens >= min_tokens
                            and ch in DEFAULT_BOUNDARIES and delta > threshold):
                        parts.append(mark_str)
                        positions.append((char_count, mark_len))
                        char_count += mark_len
                        delta = 0
        else:
            for tok in tokenizer(C_j):
                for ch in tok.text:
                    if ch in _NEWLINE_CHARS:
                        nl_buffer += ch
                    else:
                        if mark_before_run:
                            parts.append(mark_str)
                            positions.append((char_count, mark_len))
                            char_count += mark_len
                            mark_before_run = False
                        if nl_buffer:
                            parts.append(nl_buffer)
                            char_count += len(nl_buffer)
                            nl_buffer = ""
                        parts.append(ch)
                        char_count += 1
                total_tokens += 1
                delta += 1
                if (total_tokens >= min_tokens
                        and tok.is_boundary and delta > threshold):
                    if nl_buffer:
                        mark_before_run = True
                    else:
                        parts.append(mark_str)
                        positions.append((char_count, mark_len))
                        char_count += mark_len
                    delta = 0

        yield "".join(parts), positions

    tail_parts = []
    tail_positions = []
    if mark_before_run:
        tail_parts.append(mark_str)
        tail_positions.append((char_count, mark_len))
        char_count += mark_len
        mark_before_run = False
    if nl_buffer:
        tail_parts.append(nl_buffer)
        char_count += len(nl_buffer)
        nl_buffer = ""
    if total_tokens >= min_tokens and delta > 0:
        tail_parts.append(mark_str)
        tail_positions.append((char_count, mark_len))
        char_count += mark_len
    if tail_parts:
        yield "".join(tail_parts), tail_positions
