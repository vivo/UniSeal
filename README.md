# UniSeal: Post-hoc Invisible Unicode Watermarking for AI-Generated Text

**Zhimin Gong, Zhiyuan Hu, Huijun Chen, and Jinghui Lu †**\
vivo Mobile Communication Co., Ltd. · ACDSA 2027\
† Corresponding author

## Overview

**When AI-generated text is copied and shared, what remains of its provenance?**

Large language models have brought machine-generated text into widespread use, but distinguishing such text from human writing remains difficult. When users copy and share generated text, source information may not carry over.

[Article 50(2) of the EU AI Act](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-50) generally requires AI-generated text to carry a machine-readable mark that allows the text to be identified as artificially generated or manipulated. For AI system operators relying on external model APIs, embedding watermarks during generation is often beyond their control.

UniSeal embeds self-describing provenance identifiers directly into generated text using invisible Unicode characters. Each identifier contains a provider ID, model name, timestamp, and random nonce.

AI system operators can mark responses without access to model internals and without rewriting the visible text. UniSeal embeds multiple copies so recipients can recover the identifier from a copied fragment that retains an intact watermark block.

<p align="center">
  <img src="assets/uniseal-system-model.png" width="100%" alt="An AI service embeds repeated watermark blocks in generated text. A verifier extracts provenance information from a shared fragment.">
</p>

UniSeal has been deployed in commercial chat, writing-assistance, and agent-based AI services, with rollout underway in additional international markets.

**Try the online watermark detector:** [ai-detect-eu.vivo.com](https://ai-detect-eu.vivo.com/)

## Evaluation

We evaluated UniSeal on 1,500 samples across 5 languages using three invisible Unicode carriers: zero-width characters (ZWC), variation selectors (VS), and tag characters (Tag).

**Tokenization consistency.** The visible text retained the original token boundaries in all 3,000 measurements across 500 medium-length samples, 3 carriers, and 2 tokenizers (Gemma 4 and o200k).

<p align="center">
  <img src="assets/tokenization-consistency.png" width="60%" alt="Tokenization consistency reached 1.0 for all tested languages and carriers with Gemma 4 and o200k.">
</p>

**Robustness.** Detection means finding a watermark. Complete recovery means reading the entire identifier.

| Transformation | Key findings |
| --- | --- |
| Random deletion (5%–30%) | 100% detection |
| Localized editing (5%–30%) | ≥99.1% complete recovery |
| Unicode normalization | 100% complete recovery |
| Removal of default-ignorable characters | 0% detection |

At 30% deletion, complete recovery dropped to nearly zero despite 100% watermark detection.

**Cross-platform sharing.** All three carriers remained detectable after posting and copying text through the Android apps of all four tested platforms.

| Platform | ZWC | VS | Tag |
| --- | :---: | :---: | :---: |
| Facebook | ✓ | ✓ | ✓ |
| Instagram | ✓ | ✓ | ✓ |
| X | ✓ | ✓ | ✓ |
| WeChat | ✓ | ✓ | ✓ |

**Efficiency.** For long texts, median embedding and strict extraction times remained below **0.4 ms per call** on an Intel Core i5-13500 desktop, excluding watermark encoding, I/O, and network access.

<p align="center">
  <img src="assets/embed-extract-timing.png" width="60%" alt="Median local time by text length for embedding and strict extraction.">
</p>


## Quick Start

UniSeal requires Python 3.8 or later. The core implementation uses only the Python standard library.

```bash
git clone https://github.com/vivo/UniSeal.git
cd UniSeal
python -m pip install .
```

### Embed and extract

Watermark a two-paragraph response, then recover the identifier from the first paragraph alone.

```python
from uniseal import gen_mark, embed, extract

text = (
    "Why is the sky blue? Sunlight contains many colors. "
    "As sunlight passes through the atmosphere, air molecules "
    "scatter shorter wavelengths more strongly than longer ones. "
    "Blue light reaches our eyes from every direction.\n\n"
    "At sunset, sunlight travels farther through the atmosphere. "
    "Much of the blue light scatters away, leaving shades of red and orange."
)

mark = gen_mark(provider=1, model="example-chat", codec="vs")
marked, spans = embed(text, mark, threshold=200, min_tokens=200)

# Copy only the first paragraph.
fragment = marked.splitlines()[0]
identifiers = extract(fragment, codec="vs")

for identifier in identifiers:
    print("Provider:", identifier.provider)
    print("Model:", identifier.model)
    print("Timestamp (ms):", identifier.timestamp_ms)
    print("Nonce:", identifier.nonce.hex())
```

Example output (timestamp and nonce vary):

```text
Provider: 1
Model: example-chat
Timestamp (ms): 1797404569504
Nonce: 26ccc450
```

| Parameter | Description |
| --- | --- |
| `codec` | Use the same carrier for encoding and extraction: `zwc`, `vs`, or `ascii_tag`. |
| `threshold` | Spacing threshold for selecting embedding boundaries, in Unicode code points by default. |
| `min_tokens` | Minimum input length for watermarking, in Unicode code points by default. |

### Streaming embedding

In real-world AI services, generated text is usually streamed to users as the model generates a response. UniSeal supports incremental watermark embedding without waiting for the complete response.

```python
from uniseal import embed_stream

# Simulate a streaming API response
chunks = text.splitlines(keepends=True)
for piece, spans in embed_stream(chunks, mark, threshold=200, min_tokens=200):
    print(piece, end="")
```

### Optional tokenizers

UniSeal supports optional tokenizers to align watermark placement with model-specific token boundaries and control embedding intervals by token count. The [bundled tokenizer assets](uniseal/tokenizers/assets/) support `gemma4`, `gemma2`, `o200k`, and `cl100k`. Install the optional backends from the repository root:

```bash
python -m pip install ".[gemma4,gemma2,tiktoken]"
```

```python
from uniseal.tokenizers import get_tokenizer

tokenizer = get_tokenizer("gemma4")
marked, spans = embed(text, mark, tokenizer=tokenizer, threshold=32, min_tokens=32)
```

## Citation

```bibtex
@inproceedings{gong2027uniseal,
  title = {{UniSeal: Post-hoc Invisible Unicode Watermarking for AI-Generated Text}},
  author = {Gong, Zhimin and Hu, Zhiyuan and Chen, Huijun and Lu, Jinghui},
  booktitle = {International Conference on Artificial Intelligence, Computer, Data Sciences and Applications (ACDSA)},
  year = {2027}
}
```

## License

UniSeal source code is released under the [MIT License](LICENSE). Bundled tokenizer assets are subject to their respective licenses. See [Third-Party Notices](THIRD_PARTY_NOTICES.md).
