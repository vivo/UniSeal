"""Find watermark blocks and recover identifiers from marked text."""

import base64

from .chunk import (
    ContentIdentifier,
    ContentIdentifierChunk,
    HEADER_SIZE,
    MAGIC,
    NONCE_SIZE,
    PAYLOAD_FIXED_SIZE,
    PROVIDER_SIZE,
    TIMESTAMP_SIZE,
    VERSION,
)
from .codecs import resolve_codec, DEFAULT_CODEC
from .codecs.base import Segment
from .exceptions import UnimarkError


class ExtractionResult:
    """A complete or damaged candidate and the fields recovered from it. Validity is structural."""

    __slots__ = ("status", "codec", "offset", "length", "errors",
                 "nonce", "provider", "timestamp_ms", "model",
                 "raw_bytes", "identifier")

    def __init__(self, status, codec, offset, length, errors=None,
                 nonce=None, provider=None, timestamp_ms=None, model=None,
                 raw_bytes=None, identifier=None):
        self.status = status
        self.codec = codec
        self.offset = offset
        self.length = length
        self.errors = errors or []
        self.nonce = nonce
        self.provider = provider
        self.timestamp_ms = timestamp_ms
        self.model = model
        self.raw_bytes = raw_bytes
        self.identifier = identifier

    @property
    def valid(self):
        return self.status == "valid"

    def __repr__(self):
        if self.valid and self.identifier:
            return ("ExtractionResult(valid, codec=%s, offset=%d, "
                    "provider=0x%04X, model=%r)"
                    % (self.codec, self.offset,
                       self.identifier.provider, self.identifier.model))
        return ("ExtractionResult(%s, codec=%s, offset=%d, errors=%d)"
                % (self.status, self.codec, self.offset, len(self.errors)))


def _vs_decode_lenient(carrier):
    from .codecs.vs import _vs_to_byte
    out = bytearray()
    for ch in carrier:
        b = _vs_to_byte(ord(ch))
        if b is not None:
            out.append(b)
    return bytes(out) if out else None


def _ascii_tag_decode_lenient(carrier):
    from .codecs.ascii_tag import _tag_to_ascii
    chars = []
    for ch in carrier:
        a = _tag_to_ascii(ch)
        if a is None:
            break
        chars.append(a)
    ascii_str = "".join(chars)
    valid_len = (len(ascii_str) // 4) * 4
    if valid_len == 0:
        return None
    truncated = ascii_str[:valid_len]
    try:
        return base64.b64decode(truncated, validate=True)
    except Exception:
        return None


def _zwc_decode_lenient(carrier):
    from .codecs.zwc import _ZWC_INDEX
    valid_len = (len(carrier) // 4) * 4
    if valid_len == 0:
        return None
    out = bytearray()
    for i in range(0, valid_len, 4):
        b = 0
        ok = True
        for k in range(4):
            idx = _ZWC_INDEX.get(carrier[i + k])
            if idx is None:
                ok = False
                break
            b = (b << 2) | idx
        if not ok:
            break
        out.append(b)
    return bytes(out) if out else None


_LENIENT_DECODERS = {
    "vs": _vs_decode_lenient,
    "ascii_tag": _ascii_tag_decode_lenient,
    "zwc": _zwc_decode_lenient,
}


def _read_big_uint(data, offset, size):
    v = 0
    for i in range(size):
        v = (v << 8) | data[offset + i]
    return v


def parse_chunk_lenient(data):
    """Parse as many identifier fields as the input contains."""
    errors = []
    fields = {}
    fields["raw_hex"] = data.hex()
    fields["raw_len"] = len(data)

    if len(data) < HEADER_SIZE:
        errors.append(("HEADER_TRUNCATED",
                       'Header needs %d bytes; got %d' % (HEADER_SIZE, len(data))))
    
    if len(data) >= 2:
        if data[0] == MAGIC[0] and data[1] == MAGIC[1]:
            fields["magic"] = "CI"
        else:
            fields["magic_raw"] = data[:2].hex()
            errors.append(("MAGIC_MISMATCH",
                           'Invalid magic prefix: expected "CI" (0x4349), got 0x%s'
                           % fields["magic_raw"]))

    if len(data) >= 3:
        if data[2] == VERSION:
            fields["version"] = data[2]
        else:
            fields["version_raw"] = data[2]
            errors.append(("VERSION_UNSUPPORTED",
                           'Unsupported version: 0x%02X' % data[2]))

    if len(data) >= 4:
        length_declared = data[3]
        fields["length_declared"] = length_declared
        actual_payload = len(data) - HEADER_SIZE
        if actual_payload < length_declared:
            errors.append(("LENGTH_TRUNCATED",
                           'Declared payload length is %d bytes; got %d'
                           % (length_declared, actual_payload)))
        usable_len = min(length_declared, actual_payload)
        payload = data[HEADER_SIZE:HEADER_SIZE + usable_len]
        if usable_len > 0:
            fields["length_usable"] = usable_len

        if len(payload) >= NONCE_SIZE:
            fields["nonce"] = bytes(payload[:NONCE_SIZE])
        elif len(payload) > 0:
            fields["nonce_partial"] = bytes(payload[:len(payload)])
            errors.append(("NONCE_TRUNCATED",
                           'Nonce has %d of %d bytes' % (len(payload), NONCE_SIZE)))

        if len(payload) >= NONCE_SIZE + PROVIDER_SIZE:
            fields["provider"] = _read_big_uint(payload, NONCE_SIZE, PROVIDER_SIZE)
        elif len(payload) > NONCE_SIZE:
            partial = len(payload) - NONCE_SIZE
            errors.append(("PROVIDER_TRUNCATED",
                           'Provider ID has %d of %d bytes' % (partial, PROVIDER_SIZE)))

        if len(payload) >= PAYLOAD_FIXED_SIZE:
            ts = _read_big_uint(payload, NONCE_SIZE + PROVIDER_SIZE, TIMESTAMP_SIZE)
            fields["timestamp_ms"] = ts
            try:
                from datetime import datetime, timezone
                dt = datetime.fromtimestamp(ts / 1000, tz=timezone.utc)
                fields["timestamp_iso"] = dt.isoformat()
            except (OSError, ValueError, OverflowError):
                errors.append(("TIMESTAMP_INVALID",
                               'Timestamp out of range: %d' % ts))
        elif len(payload) > NONCE_SIZE + PROVIDER_SIZE:
            partial = len(payload) - (NONCE_SIZE + PROVIDER_SIZE)
            errors.append(("TIMESTAMP_TRUNCATED",
                           'Timestamp has %d of %d bytes' % (partial, TIMESTAMP_SIZE)))

        if len(payload) > PAYLOAD_FIXED_SIZE:
            model_bytes = payload[PAYLOAD_FIXED_SIZE:]
            try:
                fields["model"] = model_bytes.decode("utf-8")
            except UnicodeDecodeError:
                fields["model_raw_hex"] = model_bytes.hex()
                errors.append(("MODEL_UTF8_INVALID",
                               'Model label is not valid UTF-8'))

    status = "valid" if not errors else "corrupted"
    return status, errors, fields


class _IntervalSet:

    __slots__ = ('_intervals',)

    def __init__(self):
        self._intervals = []

    def add(self, start, end):
        new = []
        inserted = False
        for s, e in self._intervals:
            if not inserted and start <= e and end >= s:
                start = min(start, s)
                end = max(end, e)
                continue
            if not inserted and end < s:
                new.append((start, end))
                inserted = True
            new.append((s, e))
        if not inserted:
            new.append((start, end))
        self._intervals = new

    def contains(self, pos):
        for s, e in self._intervals:
            if s <= pos < e:
                return True
            if s > pos:
                break
        return False

    def overlaps(self, start, end):
        for s, e in self._intervals:
            if s < end and e > start:
                return True
            if s >= end:
                break
        return False


_MIN_ORPHAN_CHARS = {"vs": 2, "ascii_tag": 4, "zwc": 4}
_MAX_SHIFT_CHARS = {"vs": 16, "ascii_tag": 24, "zwc": 32}


def _find_orphan_runs(text, codec_name, known_segments):
    codec = resolve_codec(codec_name)
    covered = _IntervalSet()
    for seg in known_segments:
        covered.add(seg.offset, seg.offset + len(seg.carrier))

    is_carrier = codec.is_carrier_char
    min_chars = _MIN_ORPHAN_CHARS.get(codec_name, 4)
    out = []
    n = len(text)
    i = 0
    while i < n:
        if covered.contains(i) or not is_carrier(text[i]):
            i += 1
            continue
        j = i
        while j < n and not covered.contains(j) and is_carrier(text[j]):
            j += 1
        run_len = j - i
        if run_len >= min_chars:
            out.append(Segment(offset=i, carrier=text[i:j], orphan=True))
        i = j
    return out


def _try_shifted_magic(text, codec_name, orphan_offset, orphan_len,
                       covered_offsets):
    codec = resolve_codec(codec_name)
    max_shift = min(_MAX_SHIFT_CHARS.get(codec_name, 16),
                    orphan_len - _MIN_ORPHAN_CHARS.get(codec_name, 4))
    if max_shift <= 0:
        return []

    found = []
    for shift in range(1, max_shift + 1):
        shifted_text = text[orphan_offset + shift:orphan_offset + orphan_len]
        segs = codec.find_segments_ex(shifted_text)
        for seg in segs:
            abs_offset = orphan_offset + shift + seg.offset
            if covered_offsets.overlaps(abs_offset, abs_offset + len(seg.carrier)):
                continue
            found.append(Segment(
                offset=abs_offset,
                carrier=seg.carrier,
                truncated=seg.truncated,
                expected_length=seg.expected_length,
                shifted=shift,
            ))
        if found:
            break
    return found


def _build_result(seg, codec_name):
    codec = resolve_codec(codec_name)
    lenient_decode = _LENIENT_DECODERS.get(codec_name)

    raw_bytes = None
    decode_error = None
    try:
        raw_bytes = codec.decode(seg.carrier)
    except (UnimarkError, ValueError) as e:
        decode_error = str(e)

    if raw_bytes is None and lenient_decode:
        raw_bytes = lenient_decode(seg.carrier)

    if raw_bytes is not None:
        status, errors, fields = parse_chunk_lenient(raw_bytes)
    else:
        status = "corrupted"
        errors = [("DECODE_ERROR", 'Carrier decoding failed: %s' % decode_error)]
        fields = {"raw_len": len(seg.carrier)}

    if seg.truncated:
        errors.insert(0, ("CARRIER_TRUNCATED",
                          'Truncated carrier: found %d characters, expected %s'
                          % (len(seg.carrier),
                             str(seg.expected_length) if seg.expected_length else 'more')))
        status = "corrupted"

    if seg.shifted:
        errors.append(("SHIFTED_OFFSET",
                       'Found a valid prefix %d characters after the start of the span' % seg.shifted))

    if seg.orphan:
        errors.append(("ORPHAN_RUN",
                       'Carrier span without a magic prefix (%d characters)' % len(seg.carrier)))
        status = "corrupted"

    identifier = None
    if status == "valid":
        try:
            cid_chunk = ContentIdentifierChunk.from_bytes(raw_bytes)
            identifier = cid_chunk.identifier
        except (UnimarkError, ValueError):
            status = "corrupted"
            errors.append(("PARSE_ERROR", 'Could not build a ContentIdentifier'))

    return ExtractionResult(
        status=status,
        codec=codec_name,
        offset=seg.offset,
        length=len(seg.carrier),
        errors=errors,
        nonce=fields.get("nonce"),
        provider=fields.get("provider"),
        timestamp_ms=fields.get("timestamp_ms"),
        model=fields.get("model"),
        raw_bytes=raw_bytes,
        identifier=identifier,
    )


def find_candidate_segments(text, codec=DEFAULT_CODEC):
    """Return spans that may contain a mark."""
    return resolve_codec(codec).find_segments(text)


def extract_chunks(text, codec=DEFAULT_CODEC):
    """Return unique structurally valid chunks for the selected carrier."""
    codec_obj = resolve_codec(codec)
    seen = set()
    result = []

    for seg in codec_obj.find_segments_ex(text):
        try:
            data = codec_obj.decode(seg.carrier)
            cid_chunk = ContentIdentifierChunk.from_bytes(data)
        except (UnimarkError, ValueError):
            continue

        if cid_chunk in seen:
            continue
        seen.add(cid_chunk)
        result.append(cid_chunk)

    return result


def count_chunks(text, codec=DEFAULT_CODEC):
    """Count structurally valid chunks."""
    codec_obj = resolve_codec(codec)
    counts = {}
    order = []

    for seg in codec_obj.find_segments_ex(text):
        try:
            data = codec_obj.decode(seg.carrier)
            cid_chunk = ContentIdentifierChunk.from_bytes(data)
        except (UnimarkError, ValueError):
            continue

        if cid_chunk in counts:
            counts[cid_chunk] += 1
        else:
            counts[cid_chunk] = 1
            order.append(cid_chunk)

    return [(c, counts[c]) for c in order]


def extract(text, codec=DEFAULT_CODEC):
    """Return unique complete identifiers in first-seen order for the selected carrier."""
    return [c.identifier for c in extract_chunks(text, codec=codec)]


_STRIP_RUN_THRESHOLD = 2


def strip_watermark(text, codec=DEFAULT_CODEC):
    """Remove recognized carrier spans from the text."""
    codec_objs = ([resolve_codec(c) for c in ("vs", "ascii_tag", "zwc")]
                  if codec is None else [resolve_codec(codec)])

    remove_set = set()

    for codec_obj in codec_objs:
        segments = codec_obj.find_segments_ex(text)
        for seg in segments:
            for i in range(seg.offset, seg.offset + len(seg.carrier)):
                remove_set.add(i)

    def _is_any_carrier(ch):
        for codec_obj in codec_objs:
            if codec_obj.is_carrier_char(ch):
                return True
        return False

    n = len(text)
    i = 0
    while i < n:
        if i in remove_set:
            i += 1
            continue
        if _is_any_carrier(text[i]):
            j = i
            while j < n and j not in remove_set and _is_any_carrier(text[j]):
                j += 1
            run_len = j - i
            if run_len >= _STRIP_RUN_THRESHOLD:
                for k in range(i, j):
                    remove_set.add(k)
            i = j
        else:
            i += 1

    return "".join(ch for idx, ch in enumerate(text) if idx not in remove_set)


def extract_lenient(text, codec=DEFAULT_CODEC):
    """Return complete and partially recovered candidates without authenticating them."""
    codec_obj = resolve_codec(codec)
    codec_name = codec_obj.name
    results = []

    known_segments = codec_obj.find_segments_ex(text)
    covered_offsets = _IntervalSet()

    for seg in known_segments:
        result = _build_result(seg, codec_name)
        results.append(result)
        covered_offsets.add(seg.offset, seg.offset + len(seg.carrier))

    orphans = _find_orphan_runs(text, codec_name, known_segments)

    for orphan in orphans:
        shifted_segs = _try_shifted_magic(
            text, codec_name, orphan.offset, len(orphan.carrier),
            covered_offsets,
        )
        shifted_found = False
        for s_seg in shifted_segs:
            result = _build_result(s_seg, codec_name)
            if result.status == "valid":
                result.status = "corrupted"
            results.append(result)
            covered_offsets.add(s_seg.offset, s_seg.offset + len(s_seg.carrier))
            shifted_found = True

        if not shifted_found:
            result = _build_result(orphan, codec_name)
            if result.status == "valid":
                result.status = "corrupted"
            results.append(result)

    results.sort(key=lambda r: (r.offset, r.codec))
    return results
