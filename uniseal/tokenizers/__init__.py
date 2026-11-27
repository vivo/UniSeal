"""Use the built-in or caller-supplied local tokenizers."""

from base64 import b64decode
from pathlib import Path

from .base import DEFAULT_BOUNDARIES, Token, char_tokenize, split_at_boundaries

_NAMES = ("cl100k", "o200k", "gemma2", "gemma4")
_ASSETS = {
    "cl100k": "tiktoken/cl100k_base.tiktoken",
    "o200k": "tiktoken/o200k_base.tiktoken",
    "gemma2": "gemma2/tokenizer.model",
    "gemma4": "gemma4/tokenizer.json",
}


def list_tokenizers():
    """Return the names of the optional local adapters."""
    return list(_NAMES)


def _split_pieces(pieces):
    return [token for piece in pieces for token in split_at_boundaries(piece)]


def _tiktoken_adapter(name, path):
    import tiktoken
    from . import _encoding_config as config

    ranks = {}
    for line in path.read_bytes().splitlines():
        if not line.strip():
            continue
        key, rank = line.split()
        ranks[b64decode(key, validate=True)] = int(rank)

    encoding = tiktoken.Encoding(
        name=name + "_base",
        pat_str=getattr(config, name.upper() + "_PAT_STR"),
        mergeable_ranks=ranks,
        special_tokens=getattr(config, name.upper() + "_SPECIAL_TOKENS"),
    )

    def tokenize(text):
        chunks = []
        pending = bytearray()
        for token_id in encoding.encode(text):
            pending.extend(encoding.decode_single_token_bytes(token_id))
            try:
                piece = pending.decode("utf-8")
            except UnicodeDecodeError:
                continue
            chunks.extend(split_at_boundaries(piece))
            pending.clear()
        return chunks

    return tokenize


def get_tokenizer(name, asset_path=None):
    """Load the bundled tokenizer asset, or use an explicitly supplied file."""
    if name not in _NAMES:
        raise ValueError("Unknown tokenizer: " + str(name))
    path = Path(__file__).resolve().parent / "assets" / _ASSETS[name] if asset_path is None else Path(asset_path)
    if not path.is_file():
        raise FileNotFoundError(path)
    if name in ("cl100k", "o200k"):
        return _tiktoken_adapter(name, path)
    if name == "gemma4":
        from tokenizers import Tokenizer

        engine = Tokenizer.from_file(str(path))
        return lambda text: _split_pieces(engine.encode(text).tokens)
    from sentencepiece import SentencePieceProcessor

    engine = SentencePieceProcessor(model_file=str(path))
    return lambda text: _split_pieces(engine.encode(text, out_type=str))
