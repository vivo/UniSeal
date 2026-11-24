"""Code-point tokenization and sentence-boundary handling."""

from collections import namedtuple


Token = namedtuple("Token", ["text", "is_boundary"])


DEFAULT_BOUNDARIES = frozenset('\u3002\uff01\uff1f.!?\n\r')


def split_at_boundaries(piece, boundaries=DEFAULT_BOUNDARIES):
    """Split a token around configured sentence boundaries."""
    if not piece:
        return []

    result = []
    start = 0
    for i, ch in enumerate(piece):
        if ch in boundaries:
            result.append(Token(piece[start:i + 1], True))
            start = i + 1

    if start < len(piece):
        result.append(Token(piece[start:], False))

    if not result:
        result.append(Token(piece, False))

    return result


def char_tokenize(text, boundaries=DEFAULT_BOUNDARIES):
    """Tokenize by Unicode code point and flag sentence boundaries."""
    return [Token(ch, ch in boundaries) for ch in text]
