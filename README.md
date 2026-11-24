# UniSeal: Post-hoc Invisible Unicode Watermarking for AI-Generated Text

**Zhimin Gong, Zhiyuan Hu, Huijun Chen, and Jinghui Lu**  
vivo Mobile Communication Co., Ltd. · ACDSA 2027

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
from unimark import embed, extract, gen_mark

text = "This is a public demonstration. " * 20
codec = "vs"
mark = gen_mark(provider=1, model="demo", codec=codec)
marked, _ = embed(text, mark)
identifiers = extract(marked, codec=codec)

assert identifiers and identifiers[0].model == "demo"
```

Use the same `codec` for embedding and extraction: `zwc`, `vs`, or `ascii_tag`. The core method uses only the Python standard library. By default, the minimum length and insertion spacing thresholds are both 200 Unicode code points. Version 1 validates the identifier structure; it does not authenticate the text that contains it.

### Optional tokenizers

The repository includes four tokenizer assets under [`unimark/tokenizers/assets/`](unimark/tokenizers/assets/). Install the optional backends only if you need these adapters:

```bash
python -m pip install ".[gemma4,gemma2,tiktoken]"
```

```python
from unimark.tokenizers import get_tokenizer

gemma = get_tokenizer("gemma4")
o200k = get_tokenizer("o200k")
```

The other adapter names are `gemma2` and `cl100k`. The default asset lookup works from a checkout or an installed package without a download or API key. See [third-party asset notices](THIRD_PARTY_NOTICES.md), including the separate terms for Gemma 2.

## Evaluation

We evaluated UniSeal on 1,500 samples across five languages. We tested three carriers: zero-width characters (ZWC), variation selectors (VS), and Unicode tag characters (Tag). Each carrier uses a different set of Unicode characters to encode the same identifier.

Finding a watermark does not mean the identifier is intact. We report **detection** when a recognizable watermark segment survives and **complete recovery** when the expected identifier is extracted in full.

| Tested condition | Watermark detection | Complete identifier recovery |
| --- | --- | --- |
| Deletion | 100% at the tested deletion levels | Near zero at 30% deletion |
| Localized editing | At least 99.9% | At least 99.1% |
| Unicode normalization (NFC, NFD, NFKC, NFKD) | 100% for all three carriers | 100% for all three carriers |
| Removal of default-ignorable code points | 0% for all three carriers | 0% for all three carriers |

![Complete recovery rates under deletion and when excerpts from two marked texts are concatenated](assets/complete-recovery.png)

*Complete recovery under deletion (left) and after concatenating excerpts from two marked texts (right).*

This repository contains the reference implementation, not the evaluation datasets or experiment runners.

## Citation

Zhimin Gong, Zhiyuan Hu, Huijun Chen, and Jinghui Lu. “UniSeal: Post-hoc Invisible Unicode Watermarking for AI-Generated Text.” *International Conference on Artificial Intelligence, Computer, Data Sciences and Applications (ACDSA)*, 2027.

## License

UniSeal source code is provided under the [MIT License](LICENSE). The bundled tokenizer assets are distributed under their own terms; see [Third-Party Notices](THIRD_PARTY_NOTICES.md).
