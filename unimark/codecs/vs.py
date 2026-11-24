"""Map each payload byte to a Unicode variation selector."""

from ..exceptions import InvalidVSCodepointError
from .base import Codec, Segment, register


VS_LOW_START = 0xFE00
VS_LOW_END = 0xFE0F

VS_HIGH_START = 0xE0100
VS_HIGH_END = 0xE01EF


def _byte_to_vs(b):
    if b < 0 or b > 255:
        raise ValueError('byte must be between 0 and 255; got %r' % b)
    if b <= 15:
        return chr(VS_LOW_START + b)
    return chr(VS_HIGH_START + (b - 16))


def _vs_to_byte(cp):
    if VS_LOW_START <= cp <= VS_LOW_END:
        return cp - VS_LOW_START
    if VS_HIGH_START <= cp <= VS_HIGH_END:
        return cp - VS_HIGH_START + 16
    return None


def is_carrier_char(ch):
    return _vs_to_byte(ord(ch)) is not None


def encode_bytes(data):
    return "".join(_byte_to_vs(b) for b in data)


def decode_bytes(s):
    out = bytearray()
    for ch in s:
        b = _vs_to_byte(ord(ch))
        if b is None:
            raise InvalidVSCodepointError('Invalid variation selector: U+%04X' % ord(ch))
        out.append(b)
    return bytes(out)


_MAGIC_CP_C = None
_MAGIC_CP_I = None


def _get_magic_codepoints():
    global _MAGIC_CP_C, _MAGIC_CP_I
    if _MAGIC_CP_C is None:
        from ..chunk import MAGIC
        _MAGIC_CP_C = ord(_byte_to_vs(MAGIC[0]))
        _MAGIC_CP_I = ord(_byte_to_vs(MAGIC[1]))
    return _MAGIC_CP_C, _MAGIC_CP_I


def find_segments_ex(text):
    m_c, m_i = _get_magic_codepoints()

    out = []
    n = len(text)
    i = 0
    while i < n - 1:
        if ord(text[i]) == m_c and ord(text[i + 1]) == m_i:
            j = i + 2
            while j < n and is_carrier_char(text[j]):
                j += 1
            run_len = j - i

            emitted = False
            if run_len >= 4:
                length_byte = _vs_to_byte(ord(text[i + 3]))
                if length_byte is not None:
                    total = 4 + length_byte
                    if total <= run_len:
                        out.append(Segment(offset=i, carrier=text[i:i + total]))
                        i += total
                        emitted = True
                    else:
                        out.append(Segment(
                            offset=i, carrier=text[i:j],
                            truncated=True, expected_length=total,
                        ))
                        i = j
                        emitted = True

            if not emitted:
                out.append(Segment(offset=i, carrier=text[i:j]))
                i += 2
        else:
            i += 1
    return out


def find_segments(text):
    return [(s.offset, s.carrier) for s in find_segments_ex(text)]


@register
class VSCodec(Codec):

    name = "vs"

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
