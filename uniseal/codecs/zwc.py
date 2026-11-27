"""Map each two-bit group to a zero-width character."""

from .base import Codec, Segment, register


ZWC_CHARS = ("\u200B", "\u200C", "\u200D", "\u2060")

_ZWC_INDEX = {ch: i for i, ch in enumerate(ZWC_CHARS)}

_ZWC_SET = frozenset(ZWC_CHARS)


def is_carrier_char(ch):
    return ch in _ZWC_SET


def _byte_to_zwcs(b):
    if not 0 <= b <= 255:
        raise ValueError('byte must be between 0 and 255; got %r' % b)
    return (
        ZWC_CHARS[(b >> 6) & 0x3]
        + ZWC_CHARS[(b >> 4) & 0x3]
        + ZWC_CHARS[(b >> 2) & 0x3]
        + ZWC_CHARS[b & 0x3]
    )


def _zwcs_to_byte(s4):
    b = 0
    for ch in s4:
        idx = _ZWC_INDEX.get(ch)
        if idx is None:
            raise ValueError('Invalid zero-width carrier character: U+%04X' % ord(ch))
        b = (b << 2) | idx
    return b


def encode_bytes(data):
    return "".join(_byte_to_zwcs(b) for b in data)


def decode_bytes(s):
    if len(s) % 4 != 0:
        raise ValueError('Zero-width carrier length %d is not divisible by 4' % len(s))
    out = bytearray()
    for i in range(0, len(s), 4):
        out.append(_zwcs_to_byte(s[i:i + 4]))
    return bytes(out)


def find_segments_ex(text):
    out = []
    n = len(text)
    i = 0
    while i < n:
        if text[i] in _ZWC_SET:
            j = i
            while j < n and text[j] in _ZWC_SET:
                j += 1
            out.append(Segment(offset=i, carrier=text[i:j]))
            i = j
        else:
            i += 1
    return out


def find_segments(text):
    return [(s.offset, s.carrier) for s in find_segments_ex(text)]


@register
class ZWCCodec(Codec):

    name = "zwc"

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
