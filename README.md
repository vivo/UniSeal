# UniSeal: Post-hoc Invisible Unicode Watermarking for AI-Generated Text

**Zhimin Gong, Zhiyuan Hu, Huijun Chen, and Jinghui Lu**<sup>*</sup><br>
vivo Mobile Communication Co., Ltd. · ACDSA 2027<br>
<sup>*</sup> Corresponding author

## Overview

AI system operators using black-box models receive generated text without access to the generation process. UniSeal adds a machine-readable provenance identifier after generation, without changing the model or its decoding process. It encodes the identifier in invisible Unicode characters and inserts repeat copies at text boundaries. A verifier can recover the identifier from a fragment that retains an intact block.

<p align="center">
  <img src="assets/uniseal-system-model.png" width="800" alt="UniSeal system model: a model generates text, an operator applies the watermark, and a verifier checks a shared fragment">
</p>

*UniSeal system model. The operator marks generated text before sharing. A verifier can later inspect a fragment without access to the original model or service.*

## Quick Start

From the repository root:

```bash
python -m pip install .
```

```python
from uniseal import embed, extract, gen_mark

text = "This is a public demonstration. " * 20
codec = "vs"
mark = gen_mark(provider=1, model="demo", codec=codec)
marked, spans = embed(text, mark, threshold=200, min_tokens=200)
identifiers = extract(marked, codec=codec)

assert len(spans) > 1
assert identifiers and identifiers[0].model == "demo"
```

Use the same `codec` for embedding and extraction: `zwc`, `vs`, or `ascii_tag`. The core method uses only the Python standard library.

- `min_tokens`: Minimum input length. Shorter text is left unmarked.
- `threshold`: Spacing threshold. A boundary is eligible once the count since the start or last selected boundary exceeds this value. A final copy can be added at the end even if the remaining text is shorter.

### Optional tokenizers

The repository includes four tokenizer assets under [`uniseal/tokenizers/assets/`](uniseal/tokenizers/assets/). Install the optional backends only if you need these adapters:

```bash
python -m pip install ".[gemma4,gemma2,tiktoken]"
```

```python
from uniseal.tokenizers import get_tokenizer

gemma = get_tokenizer("gemma4")
o200k = get_tokenizer("o200k")
```

The other adapter names are `gemma2` and `cl100k`. The default asset lookup works from a checkout or an installed package without a download or API key. See [third-party asset notices](THIRD_PARTY_NOTICES.md), including the separate terms for Gemma 2.

## Evaluation

We evaluated UniSeal on 1,500 samples across five languages. We tested three carriers: zero-width characters (ZWC), variation selectors (VS), and Unicode tag characters (Tag). Each carrier uses a different set of Unicode characters to encode the same identifier.

### Tokenization consistency

Adding the watermark did not change the token boundaries of visible text in any of the 500 medium-length samples tested. Tokenization consistency (TC) was 1.0 for all three carriers with both Gemma 4 and o200k.

<p align="center">
  <img src="assets/tokenization-consistency.png" width="60%" alt="Tokenization consistency of 1.0 for all tested languages and carriers with Gemma 4 and o200k">
</p>

### Detection and recovery

**Detection** means a watermark was found. **Full recovery** means the entire identifier was extracted.

| Operation | Detection | Full recovery |
| --- | ---: | ---: |
| Deletion | 100% | ≈0% at 30% deletion |
| Local edits | ≥99.9% | ≥99.1% |
| Unicode normalization | 100% | 100% |
| Strip default-ignorable characters | 0% | 0% |

Deletion levels ranged from 5% to 30%. The Unicode tests covered all three carriers and four normalization forms (NFC, NFD, NFKC, and NFKD).

### Local timing

On the test desktop, median batch embedding took about 0.17 ms per call for long texts. Median strict extraction took 0.27–0.39 ms on marked text and 0.14–0.20 ms on paired unmarked text. These timings exclude encoding, I/O, and network access.

<p align="center">
  <img src="assets/embed-extract-timing.png" width="60%" alt="Median local time by text length for batch embedding and strict extraction">
</p>

## Citation

Zhimin Gong, Zhiyuan Hu, Huijun Chen, and Jinghui Lu. “UniSeal: Post-hoc Invisible Unicode Watermarking for AI-Generated Text.” *International Conference on Artificial Intelligence, Computer, Data Sciences and Applications (ACDSA)*, 2027.

## License

UniSeal source code is provided under the [MIT License](LICENSE). The bundled tokenizer assets are distributed under their own terms; see [Third-Party Notices](THIRD_PARTY_NOTICES.md).
