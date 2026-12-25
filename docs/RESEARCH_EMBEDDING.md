# Choosing an embedding model

As of 23 Dec 2026. The research is based on public sources; no model was run or tried on our documents. The models are compared in Serbian and English, and paid models are included because content may go to the cloud for now.

**What applies:** phase 1 uses local BGE-M3 through **Ollama**, not through TEI as this research recommends. The [decision](DECISIONS.md#embeddings) also states the condition for moving to TEI; the precautions are in the [phase 1 plan](PHASE_1.md#3-chunking-and-loading). The comparison with other models [through OpenRouter](#comparison-through-openrouter-for-later) is an option for later.

## Conclusion

**Local BGE-M3 stays in phase 1. The main candidate for a later replacement is Qwen3-Embedding-8B**, through DeepInfra or OpenRouter. Whether it changes is decided by measuring on our questions.

| Model | Role | Serbian | English | Average | Price per 1M tokens |
|---|---|---|---|---|---|
| **Qwen3-Embedding-8B** (DeepInfra) | Main candidate | 0.609 | 0.704 | 0.656 | 0.01 USD |
| **BGE-M3** (local) | Starting point, current choice | 0.555 | 0.607 | 0.581 | – |
| Gemini Embedding 2 | Second round, if Qwen3-8B is not good enough | 0.589 | 0.669 | 0.629 | 0.20 USD |
| Voyage 4 Large | Second round; best on English tasks, no results for Serbian | – | – | – | 0.12 USD |

The numbers are nDCG@10 on the NanoBEIR sets; higher is better.

Why Qwen3-8B through DeepInfra:

- **Quality in both languages.** It has the best average among the models in the comparison, and the advantage over BGE-M3 is reliable: +0.075 [+0.05, +0.10].
- **Search between languages.** Serbian query and English text: 0.990; the other way round: 0.981. BGE-M3 has 0.916 and 0.908.
- **Hardware is not an obstacle.** In full precision it does not fit on our card, but through DeepInfra it does not run on our side.
- **Price.** [0.01 USD per 1M tokens](https://deepinfra.com/Qwen/Qwen3-Embedding-8B), so 225 pages cost less than one cent.
- **A path to privacy.** The model is open (Apache 2.0) and can later run on our own server with a stronger GPU. DeepInfra [states](https://deepinfra.com/docs/data) that it does not write input to disk and does not train on it.

What to watch for:

- **Dimensions.** The full vector has 4096 dimensions, which exceeds the limit for HNSW. The proposal is 1024, through the `dimensions` parameter. The quality lost by shortening the 8B model was not checked.
- **The provider's version.** The public results were not measured through DeepInfra, and the precision of its version was not checked.
- **Moving to our own server.** Before mixing old and new vectors, check that they are the same; otherwise the corpus is reindexed.
- **Network.** Every query depends on DeepInfra being available.

Reserves: **Qwen3-Embedding-4B** for local work on a GPU (quantized, it fits on our card), **Snowflake Arctic Embed L v2.0** for a server without a GPU and **OpenAI text-embedding-3-large**.

### When the choice would change

| Condition | Choice |
|---|---|
| Qwen3-8B does not pass the threshold in the [comparison plan](#comparison-plan) | BGE-M3 |
| Neither Qwen3-8B nor BGE-M3 is good enough, and semantic search is the cause | Measure Gemini Embedding 2 and Voyage 4 Large |
| The cloud is no longer allowed, and the server has a GPU with 16 GB or more | Qwen3-8B on our own server |
| The cloud is no longer allowed, and the GPU is smaller | Qwen3-4B, quantized |
| The cloud is no longer allowed, and the server has no GPU | Arctic or BGE-M3 |

## Comparison table

The **sr** and **en** columns are the average nDCG@10 on the same 13 tasks, in Serbian (NanoBEIR-sr) and English (NanoBEIR-en). Higher is better. "Difference" is the difference of the two-language average from BGE-M3, with a 95% interval. If the interval contains zero, the advantage is not reliable.

### Local models under consideration

| Model | Released | Licence | Parameters | Dimensions (MRL) | Max tokens | Query prefix | Ollama | sr | en | Average | Difference |
|---|---|---|---|---|---|---|---|---|---|---|---|
| [Qwen3-Embedding-8B](https://huggingface.co/Qwen/Qwen3-Embedding-8B) | 06/2025 | Apache 2.0 | 7.6B | 4096 (32–4096) | 32K | Instruction | `qwen3-embedding:8b` (4.7 GB) | 0.609 | 0.704 | 0.656 | +0.075 [+0.05, +0.10] |
| [pplx-embed-v1-4B](https://huggingface.co/perplexity-ai/pplx-embed-v1-4b) | 01/2026 | MIT | 4.0B | 2560 (yes) | 32K | No | None | 0.599 | 0.688 | 0.644 | +0.062 [+0.04, +0.09] |
| **[Qwen3-Embedding-4B](https://huggingface.co/Qwen/Qwen3-Embedding-4B)** | 06/2025 | Apache 2.0 | 4.0B | 2560 (32–2560) | 32K | Instruction | `qwen3-embedding:4b` (2.5 GB) | 0.585 | 0.689 | 0.637 | +0.056 [+0.03, +0.09] |
| [pplx-embed-v1-0.6B](https://huggingface.co/perplexity-ai/pplx-embed-v1-0.6b) | 01/2026 | MIT | 0.6B | 1024 (yes) | 32K | No | None | 0.568 | 0.665 | 0.617 | +0.035 [+0.01, +0.06] |
| **[Arctic Embed L v2.0](https://huggingface.co/Snowflake/snowflake-arctic-embed-l-v2.0)** | 11/2024 | Apache 2.0 | 568M | 1024 (256) | 8192 | `query: ` | `snowflake-arctic-embed2` (1.2 GB) | 0.567 | 0.652 | 0.609 | +0.028 [+0.01, +0.05] |
| [Harrier OSS v1 0.6B](https://huggingface.co/microsoft/harrier-oss-v1-0.6b) | 03/2026 | MIT | 0.6B | 1024 (not stated) | 32K | Instruction | None | 0.540 | 0.665 | 0.602 | +0.021 [−0.01, +0.05] |
| [voyage-4-nano](https://huggingface.co/MongoDB/voyage-4-nano) | 01/2026 | Apache 2.0 | 340M | 2048 (256–2048) | 32K | Yes, also for the document | Only [GGUF from HF](https://huggingface.co/MongoDB/voyage-4-nano-GGUF) | 0.547 | 0.638 | 0.592 | +0.011 [−0.03, +0.05] |
| [Nomic v2 MoE](https://huggingface.co/nomic-ai/nomic-embed-text-v2-moe) | 02/2025 | Apache 2.0 | 475M | 768 (256) | **512** | Yes, also for the document | `nomic-embed-text-v2-moe` (958 MB) | 0.540 | 0.629 | 0.585 | +0.004 [−0.02, +0.03] |
| [EmbeddingGemma 2](https://huggingface.co/google/embeddinggemma-2) | 09/2026 | Apache 2.0 | 270M (text) | 768 (128–512) | 8192 | Yes, also for the document | `embeddinggemma-2:270m` (304–378 MB) | 0.531 | 0.635 | 0.583 | +0.002 [−0.04, +0.04] |
| **[BGE-M3](https://huggingface.co/BAAI/bge-m3)** | 01/2024 | MIT | 568M | 1024 (not stated) | 8192 | No | `bge-m3` (1.2 GB) | 0.555 | 0.607 | 0.581 | – |
| [multilingual-e5-large](https://huggingface.co/intfloat/multilingual-e5-large) | 06/2023 | MIT | 560M | 1024 (no) | **512** | Yes, also for the document | No official one | 0.522 | 0.628 | 0.575 | −0.006 [−0.03, +0.02] |
| [Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) | 06/2025 | Apache 2.0 | 0.6B | 1024 (32–1024) | 32K | Instruction | `qwen3-embedding:0.6b` (639 MB) | 0.494 | 0.648 | 0.571 | −0.010 [−0.04, +0.02] |
| [GTE multilingual base](https://huggingface.co/Alibaba-NLP/gte-multilingual-base) | 07/2024 | Apache 2.0 | 305M | 768 (128–768) | 8192 | No | None | 0.508 | 0.625 | 0.566 | −0.015 [−0.04, 0.00] |
| [Granite 311M R2](https://huggingface.co/ibm-granite/granite-embedding-311m-multilingual-r2) | 04/2026 | Apache 2.0 | 311M | 768 (128–512) | 32K | No | Not this version | 0.508 | 0.613 | 0.560 | −0.021 [−0.05, +0.01] |

The dates are mostly the publication dates of the Hugging Face repositories, so the official announcement may differ by a few weeks. Tags and sizes are from the [Ollama library](https://ollama.com/search?c=embedding).

### Excluded

| Model | Reason |
|---|---|
| [Jina v3](https://huggingface.co/jinaai/jina-embeddings-v3) and [v5-text-small](https://huggingface.co/jinaai/jina-embeddings-v5-text-small) | The CC BY-NC 4.0 licence does not allow commercial use without a separate agreement. v5-small has a good result (sr 0.571, en 0.673) |
| [Jina v4](https://huggingface.co/jinaai/jina-embeddings-v4) | Qwen Research License |
| [Nemotron-3-Embed-1B](https://huggingface.co/nvidia/Nemotron-3-Embed-1B-BF16) and 3.5-1B | Good in English (0.656 and 0.657) but weak in Serbian (0.419 and 0.420) |
| [Nemotron-3.5-Embed-8B](https://huggingface.co/nvidia/Nemotron-3.5-Embed-8B-BF16) (10/2026) | Best result (sr 0.635, en 0.697), but 8.4B parameters need a stronger GPU. OpenMDW 1.1 licence |
| [Harrier 27B](https://huggingface.co/microsoft/harrier-oss-v1-27b) | sr 0.625, en 0.693, but too large for our hardware |

### Memory and CPU

An estimate of the model weights alone (parameters × bytes per parameter), without working memory:

| Model | float16 | Quantized | On 8 GB VRAM |
|---|---|---|---|
| BGE-M3, Arctic | about 1.1 GB | – | Yes |
| Qwen3-4B | [8.05 GB](https://huggingface.co/Qwen/Qwen3-Embedding-4B-GGUF/tree/main) | Q8: 4.3 GB; Q4: 2.5 GB | Only quantized |
| Qwen3-8B | about 15 GB | Q4: 4.7 GB; Q8: 8.0 GB | Only Q4 |

All these models can also run on a CPU; the speed was not measured. In use, only one short query is processed at a time; the expensive part is indexing documents.

## Evidence for Serbian and English

### 1. NanoBEIR: the same tasks in both languages

- [NanoBEIR-sr](https://huggingface.co/datasets/Serbian-AI-Society/NanoBEIR-sr) is a Serbian translation of 13 English retrieval tasks, with about 50 queries each. The reviewed samples are in **Latin script, ekavica**. NanoBEIR-en is the same set in English.
- The measurements are from the [HAKARI-Bench](https://huggingface.co/datasets/hakari-bench/results) project, which tests all models with the same code. The averages and intervals were calculated for this research from its raw results.
- BGE-M3 is furthest behind in English: Arctic is better by 0.045 and Qwen3-4B by 0.082, and both intervals are above zero.
- For BGE-M3 (0.555), Arctic (0.567) and mE5-large (0.522) the same results, up to rounding, are also published in the [Bekko models paper](https://arxiv.org/html/2607.25180v1). The author of the paper is also the author of HAKARI-Bench.
- BM25 has 0.396 in Serbian and 0.572 in English, much less than most dense models. This does not mean keyword search is unnecessary, because this set does not measure identifiers.

Limitations: the translation is by machine, the domain is neither legal nor software, and the intervals are calculated on only 13 tasks. Differences below about 0.03 should not be read as a real advantage.

### 2. MTEB: Serbian, English and search between them

nDCG@10 from the [official repository of MTEB results](https://github.com/embeddings-benchmark/results). The first two columns are Wikipedia, the others Belebele (there Serbian is in Cyrillic):

| Model | Wikipedia, sr | Wikipedia, en | Serbian → Serbian | English → English | Serbian query → English text | English query → Serbian text |
|---|---|---|---|---|---|---|
| **Qwen3-Embedding-8B** | 0.920 | 0.951 | 0.983 | 0.994 | 0.990 | 0.981 |
| gemini-embedding-001 (paid, older version) | 0.945 | 0.958 | 0.964 | 0.969 | 0.964 | 0.951 |
| **Qwen3-Embedding-4B** | 0.913 | 0.947 | 0.940 | 0.965 | 0.953 | 0.924 |
| voyage-3.5 (paid, older version) | 0.926 | 0.953 | 0.940 | 0.967 | 0.943 | 0.886 |
| text-embedding-3-large (paid) | 0.888 | 0.949 | 0.914 | 0.965 | 0.953 | 0.898 |
| Arctic L v2.0 | 0.914 | 0.932 | 0.935 | 0.945 | 0.900 | 0.888 |
| **BGE-M3** | 0.902 | 0.926 | 0.935 | 0.956 | 0.916 | 0.908 |
| pplx-embed-v1-0.6B | 0.907 | 0.943 | 0.922 | 0.964 | 0.930 | 0.838 |
| text-embedding-3-small (paid) | – | – | 0.788 | 0.954 | 0.847 | 0.628 |

- A question in one language can find a document in the other. Qwen3-8B is the best at this in the table, and `gemini-embedding-001` is second.
- `text-embedding-3-small` is poor when the question is in English and the document in Serbian, so it is ruled out despite its low price.
- For **Gemini Embedding 2, Voyage 4 and Cohere Embed 5** there are no such results. The results of older versions are only a hint.
- The results are high and close together, so they separate the best models poorly. Vendors themselves can also submit them to MTEB.

### 3. Models made for Serbian

| Model | Based on | Note |
|---|---|---|
| [Embedić](https://huggingface.co/djovak/embedic-base) (07/2024, MIT) | multilingual-e5 | Access requires signing in to Hugging Face |
| [SRBedding-base-v1](https://huggingface.co/smartcat/SRBedding-base-v1) (10/2024, MIT) | multilingual-e5-base | At most 512 tokens, 768 dimensions |

On three Serbian sets, the authors of SRBedding measured that Embedić-base is better than mE5-large (e.g. SQuAD: 0.859 against 0.816). No source was found that compares either model with BGE-M3. The limit of 512 tokens is too tight for our chunks with added context, so for now they are not in the comparison.

### 4. What is not direct evidence for Serbian

- **A general multilingual result:** Harrier 0.6B has 69.0 on MTEB v2 [according to the vendor](https://huggingface.co/microsoft/harrier-oss-v1-0.6b), but in Serbian it is behind BGE-M3. The same applies to Qwen3-0.6B. A general ranking is therefore not enough for our choice.
- **Bosnian and ijekavica, legal texts and OCR errors in Serbian:** no retrieval result was found.
- A [paper on Slavic languages](https://arxiv.org/html/2608.24477v2) confirms the problem: there are only two sets for Serbian retrieval, one for Croatian and none for Bosnian.

## Paid models

### Price and capabilities

| Model | Price per 1M tokens | Dimensions | Max tokens | sr | en | Average |
|---|---|---|---|---|---|---|
| **Gemini Embedding 2** | 0.20 USD; batch 0.10 | 3072, can be 128–3072 | 8192 | 0.589 | 0.669 | 0.629 |
| **Qwen3-Embedding-8B, DeepInfra** | 0.01 USD | 4096, can be 32–4096 | 32K | 0.609 | 0.704 | 0.656 |
| OpenAI text-embedding-3-large | 0.13 USD | 3072, can be fewer | 8192 | 0.569 | 0.667 | 0.618 |
| OpenAI text-embedding-3-small | 0.02 USD | 1536, can be fewer | 8192 | 0.491 | 0.621 | 0.556 |
| **Voyage 4 Large** | 0.12 USD | 1024, can be 256–2048 | 32K | – | – | – |
| Voyage 4 / 4 Lite | 0.06 / 0.02 USD | 1024, can be 256–2048 | 32K | – | – | – |
| [Cohere Embed 5](https://docs.cohere.com/docs/cohere-embed) Pro / Fast | 0.12 / 0.08 USD | 2048, can be 256–2048 | 128K | – | – | – |
| Mistral Embed | 0.10 USD | Not checked | Not checked | – | – | – |

Price sources: [Google](https://aistudio.google.com/docs/pricing), [OpenAI](https://developers.openai.com/api/docs/pricing), [Voyage](https://docs.voyageai.com/docs/pricing), [Mistral](https://docs.mistral.ai/inference/pricing), [DeepInfra](https://deepinfra.com/Qwen/Qwen3-Embedding-8B). The Cohere price is from a [third-party page](https://www.eesel.ai/blog/cohere-embed-5-pricing) and is not confirmed on the official one.

Difference of the average from BGE-M3: Gemini 2 +0.048 [−0.01, +0.10], OpenAI large +0.037 [+0.02, +0.06], OpenAI small −0.025 [−0.05, 0.00].

### English: business and professional texts

NanoBEIR does not have Voyage 4 or Cohere 5, so here are two additional comparisons, both without Serbian:

| Model | MTEB, 9 tasks | AIMultiple |
|---|---|---|
| Voyage 4 Large | **0.697** | **0.851** |
| Voyage 4 | 0.672 | 0.829 |
| Voyage 4 Lite | 0.643 | – |
| gemini-embedding-001 (older version) | 0.640 | – |
| Qwen3-Embedding-4B (local) | 0.636 | – |
| Cohere Embed 5 Pro | 0.628 | 0.850 |
| Cohere Embed 5 Fast | 0.597 | 0.839 |
| OpenAI text-embedding-3-large | 0.575 | 0.704 |
| Arctic L v2.0 (local) | 0.512 | – |
| OpenAI text-embedding-3-small | 0.505 | 0.657 |
| BGE-M3 (local) | 0.491 | 0.614 |
| Gemini Embedding 2 | – | 0.830 |

- **MTEB, 9 tasks** is our average of nDCG@10 on English sets from law, finance, medicine and technical support: AILACasedocs, AILAStatutes, LegalSummarization, FinanceBench, HC3Finance, FinQA, ChatDoctor, CUREv1 and FreshStack. They were chosen because all models with a value in the column have a result for them.
- **[AIMultiple](https://aimultiple.com/embedding-models)** is nDCG@10 on 200 questions from finance, law, technical support and medicine. The sources are English, and the page does not state the language explicitly. The differences among the first five models are within the interval.
- The advantage of paid models over BGE-M3 is much larger here than on NanoBEIR, and on texts more similar to business documents.

### Serbian in paid models

- **Cohere** explicitly lists Serbian and English in its [list of supported languages](https://docs.cohere.com/docs/supported-languages), but no result for Serbian was found.
- **Google** states [over 100 languages](https://aistudio.google.com/docs/embeddings), and Gemini 2 is measured on NanoBEIR-sr.
- **Voyage** claims to be multilingual, but the [documentation](https://docs.voyageai.com/docs/embeddings) has no list of languages. The older version 3.5 is ahead of BGE-M3 on Serbian Wikipedia (0.926 against 0.902).

### What to know before use

- **Price is not decisive.** Assuming 1000 tokens per page, 225 pages are about 225,000 tokens, or about 0.05 USD even at the highest price. Voyage gives the first 200 million tokens free.
- **Data.** Google uses data from the free tier to improve its products, but not data from the paid tier. Voyage can use it for training until this is [turned off in the account settings](https://docs.voyageai.com/docs/faq). The terms of OpenAI, Cohere and Mistral were not checked.
- **Dependence.** Every query goes over the network, and if a model is shut down the corpus must be reindexed. The models of the Voyage 4 series are compatible with each other, including the local voyage-4-nano, so moving to local running could be possible without reindexing the documents.

## Serving

### Known problems with BGE-M3 in Ollama

- **`NaN` errors.** There are reports that some texts return HTTP 500 with `NaN` for `bge-m3`, among them a [Czech sentence with diacritics](https://github.com/ollama/ollama/issues/16625) and a [confirmation on an RTX 4060](https://github.com/ollama/ollama/issues/15582) (see also [13572](https://github.com/ollama/ollama/issues/13572)). The first two were open when first viewed. One invalid text brings down the whole batch. According to the reports, the error occurs on the GPU and not on the CPU.
- Newer versions may no longer have it: one user could not repeat the Czech example on 0.30.4, and another the error on 0.40.3. No official confirmation of a fix was found.
- **Possible difference in vectors.** An [open report](https://github.com/ollama/ollama/issues/11856) says that `bge-m3` vectors from Ollama change after 512 tokens, unlike TEI and vLLM. It is not confirmed, but our chunks with context can exceed that limit.
- **Silent truncation.** `truncate` is `true` by default, so a text that is too long is shortened without an error.
- **Context length.** For cards below 24 GB the default is [4K tokens](https://github.com/ollama/ollama/blob/main/docs/context-length.mdx). That is enough for our chunks.
- **Only dense vectors.** The [API](https://docs.ollama.com/api/embed) does not return the sparse and ColBERT vectors of BGE-M3. For us this is not a loss now, because PostgreSQL FTS does the keyword part.
- **Prefixes.** For Qwen3, Arctic, EmbeddingGemma and Nomic they must be added in our code.

**Precautions with Ollama:** pin the version, send `truncate: false`, check that no chunk returns an error and, if needed, run `bge-m3` on the CPU (`num_gpu: 0`).

### TEI

[Text Embeddings Inference](https://github.com/huggingface/text-embeddings-inference) (Apache 2.0, v1.10.1, 12/2026) is the recommended alternative because of these problems: it does only embeddings and has a ready Docker image, `89-1.10` for the RTX 4000 series and `cpu-1.10` for a server without a GPU.

- **BGE-M3** is not in the list of examples in the README, but its architecture (XLM-RoBERTa) is. The [author of the sparse change](https://github.com/huggingface/text-embeddings-inference/pull/899) states that dense already works with `--pooling cls`. This must be confirmed on the first run.
- **Truncation** is on by default here too, so `AUTO_TRUNCATE=false` must be set.
- **Qwen3-4B** in TEI does not fit on our card: TEI offers float16 and float32, and the model in float16 takes about 8 GB.

### pgvector

| Type | Max dimensions in a column | Max dimensions with HNSW |
|---|---|---|
| `vector` | 16,000 | 2,000 |
| `halfvec` | 16,000 | 4,000 |

Source: [pgvector README](https://github.com/pgvector/pgvector).

- 1024 dimensions (BGE-M3, Arctic, Voyage 4) fit into an ordinary `vector` and can get an HNSW index later.
- Qwen3-4B with 2560 dimensions needs `halfvec` or shortening. Shortened to 1024 it loses nothing in Serbian: 0.585 in both cases.
- Models with 4096 dimensions (Qwen3-8B, Nemotron 8B) exceed the limit for `halfvec` too, so they must be shortened.
- Phase 1 does not need an index, so the limit has no effect yet. A `vector(1024)` column suits BGE-M3, Qwen3 (8B and 4B, shortened) and Voyage 4 Large. Gemini 2 allows 1024, but Google recommends 768, 1536 or 3072; 1536 still fits into `vector` with HNSW.

## Comparison through OpenRouter, for later

[OpenRouter](https://openrouter.ai/qwen/qwen3-embedding-8b) is an intermediary: one API key gives access to models from several providers, so it is convenient for comparing quality. The prices were checked on 23 Dec 2026, and the cost is for one indexing of about 300,000 tokens (an estimate for 225 pages, with overlap and context).

| Model | Price per 1M tokens | Cost |
|---|---|---|
| Qwen3-Embedding-8B | 0.01 USD | 0.003 USD |
| BGE-M3 | 0.01 USD; local in our case | 0.003 USD |
| Qwen3-Embedding-4B | 0.02 USD | 0.006 USD |
| OpenAI text-embedding-3-large | 0.13 USD | 0.039 USD |
| Gemini Embedding 2 | 0.20 USD | 0.060 USD |

All five together cost about 0.11 USD per round, without the commission and minimum payment, which were not checked. Whether Voyage 4 Large is available on OpenRouter was not checked; directly it costs 0.12 USD per 1M tokens.

- **Lock one provider** and turn off automatic switching to another. For Qwen3-8B, Nebius and PrimeIntellect state bf16, SiliconFlow fp8, and DeepInfra does not state the precision, so the vectors can differ.
- **Questions go the same way as documents:** the same model, provider and number of dimensions. So every question also leaves the machine.
- **Before starting, check** whether OpenRouter supports shortening to 1024 dimensions and under which terms it processes data.
- **Privacy:** if content may no longer go to the cloud by then, only models that can run locally are compared.
- **For permanent use** it is better to go directly to one provider, with reindexing at the switch.

## Comparison plan

1. The same chunks, questions and keyword search for all models. BGE-M3 and Qwen3-8B are compared first, and Gemini 2 and Voyage 4 Large only if needed. Only the embedding changes.
2. Use the prescribed format for each model:
   - BGE-M3: no prefix.
   - Qwen3-8B: 1024 dimensions (proposal) and `Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:` before the question; the document without a prefix.
   - Gemini 2: `task: search result | query: ` for the question, `title: ... | text: ...` for the document.
   - Voyage 4 Large: `input_type` `query` or `document`.
3. Measure Recall@5 and MRR, separately for semantic and hybrid. Hybrid can cancel out the difference between models.
4. **Show the results separately by language:** Serbian question and Serbian document, English and English, and both crossed directions if needed. A joint average would hide a model that is good in only one language.
5. Look separately at questions from OCR documents and those with ijekavica forms.
6. Record the duration of indexing and of one query, and the price for paid models.
7. **Decision rule (proposal):** BGE-M3 is replaced only if the other model is better on at least 3 questions in hybrid search and is not worse in either language.

The planned set of 35 questions has no division by language. A comparison in English needs English questions, and a full test also needs English documents.

The model name, dimension and prefix format should be stored with each chunk. Vectors of different models must not be mixed.

## Limitations and unverified points

- No model was run on our hardware, so VRAM and CPU operation are estimates.
- Qwen3-8B through DeepInfra was not tried: quality with 1024 dimensions, speed and availability were not measured.
- The quality of quantized Qwen3-4B (Q4, Q8) in Serbian was not checked. The results 0.585 (sr) and 0.689 (en) are for the full version.
- It is not confirmed whether the NaN error is present in the latest Ollama (0.40.25). It was also not checked whether it affects Arctic, which has the same base.
- **It is not defined what support for English means:** English documents, English questions, or a question in one language and a document in the other. Cross-language search is only in phase 8 in the [main plan](PLAN.md).
- For Voyage 4, Cohere Embed 5 and Mistral Embed no results for Serbian were found. Voyage's best English result therefore says nothing about Serbian.
- German was not checked separately.
