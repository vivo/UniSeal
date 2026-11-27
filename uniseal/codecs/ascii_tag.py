"""Encode Base64 characters using their Unicode tag counterparts."""

import base64

from ._tag_common import (
  TAG_OFFSET, TAG_MIN, TAG_MAX, ASCII_MIN, ASCII_MAX,
  B64_TAG_CODEPOINTS,
)
from .base import Codec, Segment, register


def is_carrier_char(ch):
    return ord(ch) in B64_TAG_CODEPOINTS


def _ascii_to_tag(ch):
    c = ord(ch)
    if not (ASCII_MIN <= c <= ASCII_MAX):
        raise ValueError('Not a printable ASCII character: U+%04X' % c)
    return chr(c + TAG_OFFSET)


def _tag_to_ascii(ch):
    cp = ord(ch)
    if not (TAG_MIN <= cp <= TAG_MAX):
        return None
    return chr(cp - TAG_OFFSET)


def encode_bytes(data):
    ascii_str = base64.b64encode(data).decode("ascii")
    return "".join(_ascii_to_tag(ch) for ch in ascii_str)


def decode_bytes(s):
    chars = []
    for idx, ch in enumerate(s):
        a = _tag_to_ascii(ch)
        if a is None:
            raise ValueError(
                'Invalid tag character: U+%04X at position %d' % (ord(ch), idx)
            )
        chars.append(a)
    ascii_str = "".join(chars)
    try:
        return base64.b64decode(ascii_str, validate=True)
    except Exception as e:
        raise ValueError('Base64 decoding failed: %s' % e)


_FIXED_PREFIX_TAG = None


def _get_fixed_prefix_tag():
    global _FIXED_PREFIX_TAG
    if _FIXED_PREFIX_TAG is None:
        from ..chunk import MAGIC, VERSION
        fixed_prefix_b64 = base64.b64encode(MAGIC + bytes([VERSION])).decode("ascii")
        _FIXED_PREFIX_TAG = "".join(_ascii_to_tag(c) for c in fixed_prefix_b64)
    return _FIXED_PREFIX_TAG


def find_segments_ex(text):
    from ..chunk import MAGIC, VERSION

    fixed_prefix_tag = _get_fixed_prefix_tag()

    out = []
    n = len(text)
    i = 0
    while i < n:
        if not is_carrier_char(text[i]):
            i += 1
            continue

        j = i
        while j < n and is_carrier_char(text[j]):
            j += 1

        k = i
        while k < j:
            run_left = j - k
            emitted = False
            if run_left >= 8 and text[k:k + 4] == fixed_prefix_tag:
                try:
                    head = decode_bytes(text[k:k + 8])
                except ValueError:
                    head = None
                if (head is not None
                        and len(head) >= 4
                        and head[:2] == MAGIC
                        and head[2] == VERSION):
                    length = head[3]
                    total_bytes = 4 + length
                    total_chars = ((total_bytes + 2) // 3) * 4
                    if total_chars <= run_left:
                        out.append(Segment(offset=k, carrier=text[k:k + total_chars]))
                        k += total_chars
                        emitted = True
                    else:
                        out.append(Segment(
                            offset=k, carrier=text[k:j],
                            truncated=True, expected_length=total_chars,
                        ))
                        k = j
                        emitted = True
            if not emitted:
                k += 1

        i = j
    return out


def find_segments(text):
    return [(s.offset, s.carrier) for s in find_segments_ex(text)]


@register
class AsciiTagCodec(Codec):

    name = "ascii_tag"

    def encode(self, data):
        return encode_bytes(data)

    def decode(self, s):
        return decode_bytes(s)

    def is_carrier_char(self, ch):
        return is_carrier_char(ch)

    def find_segments(self, text):
        return [seg for _, seg in find_segments(text)]

    def find_segments_ex(self, text):
        return find_segments_ex(text)
