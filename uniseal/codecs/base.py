"""Define the common codec interface and registry."""


class Segment:
    """A candidate carrier span with its location in the original text."""

    __slots__ = ("offset", "carrier", "truncated", "expected_length",
                 "orphan", "shifted")

    def __init__(self, offset, carrier, truncated=False,
                 expected_length=0, orphan=False, shifted=0):
        self.offset = offset
        self.carrier = carrier
        self.truncated = truncated
        self.expected_length = expected_length
        self.orphan = orphan
        self.shifted = shifted

    def __repr__(self):
        parts = ["offset=%d" % self.offset, "len=%d" % len(self.carrier)]
        if self.truncated:
            parts.append("truncated")
        if self.orphan:
            parts.append("orphan")
        if self.shifted:
            parts.append("shifted=%d" % self.shifted)
        return "Segment(%s)" % ", ".join(parts)

    def __eq__(self, other):
        if not isinstance(other, Segment):
            return False
        return (self.offset == other.offset
                and self.carrier == other.carrier
                and self.truncated == other.truncated
                and self.orphan == other.orphan
                and self.shifted == other.shifted)

    def __hash__(self):
        return hash((self.offset, self.carrier, self.truncated,
                     self.orphan, self.shifted))


class Codec:
    """Interface for encoding bytes and locating candidate carrier spans."""

    name = ""

    def encode(self, data):
        raise NotImplementedError

    def decode(self, s):
        raise NotImplementedError

    def find_segments(self, text):
        raise NotImplementedError

    def is_carrier_char(self, ch):
        raise NotImplementedError

    def find_segments_ex(self, text):
        return [Segment(offset=start, carrier=seg)
                for start, seg in self.find_segments(text)]

    def __repr__(self):
        return "%s()" % type(self).__name__


_REGISTRY = {}

_INSTANCES = {}

DEFAULT_CODEC = "vs"


def register(codec_cls):
    if not issubclass(codec_cls, Codec):
        raise TypeError('register expects a Codec subclass')
    if not codec_cls.name:
        raise ValueError('Codec subclasses must define a name')
    _REGISTRY[codec_cls.name] = codec_cls
    return codec_cls


def resolve_codec(codec):
    if codec is None:
        codec = DEFAULT_CODEC
    if isinstance(codec, str):
        cls = _REGISTRY.get(codec)
        if cls is None:
            raise ValueError(
                'Unknown codec %r; available codecs: %s' % (codec, sorted(_REGISTRY))
            )
        inst = _INSTANCES.get(cls)
        if inst is None:
            inst = cls()
            _INSTANCES[cls] = inst
        return inst
    if isinstance(codec, Codec):
        return codec
    raise TypeError('codec must be a name or a Codec instance; got %r' % type(codec))


def list_codecs():
    return sorted(_REGISTRY)
