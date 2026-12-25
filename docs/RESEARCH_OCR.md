# Research: OCR for scanned documents

Main test: 23 Dec 2026. Tesseract model comparison: 24 Dec 2026. Trial of table cells: 25 Dec 2026. The confirmed choices are in the [decisions](DECISIONS.md#ocr). PDFs that already have text are covered in [RESEARCH_PDF.md](RESEARCH_PDF.md).

> **The choice has changed.** Since 25 Dec 2026 Docling reads the documents, and Tesseract only finds the angle of scanned pages. The conclusion below applied before that; the reason is in the [decisions](DECISIONS.md#pdf-reading) and the measurement is [here](#docling-on-the-whole-corpus).

## Conclusion

**Tesseract, with two additions:** correcting the page rotation and reading tables **cell by cell**.

- On plain text it gets about 1 in 900 characters wrong, and it got no diacritic wrong.
- Columns got mixed up because the whole table was read at once. When the table lines are found first and each cell is read separately, the number was next to the right row in 32 of 32 cases.
- It runs on the CPU, is installed in the existing container and has the Apache 2.0 licence.
- Drawback: reading by cells is our own code (about 60 lines in the first trial) and works only for tables with **ruled lines**. It was tried on one document.

**If this is not enough later:** PaddleOCR-VL 1.8 is the best local candidate for more complex tables with a clean licence, but it makes mistakes in diacritics. Surya 2.5 was the most accurate on upright pages, but its licence is a problem for a commercial product.

## Types of tools

| Type | What it does | Examples |
|---|---|---|
| **1. OCR engine** | Image → text. Knows letters, mostly does not know what a table is | Tesseract, PaddleOCR, RapidOCR, EasyOCR, docTR |
| **2. Whole-document tool** | Finds headings, paragraphs and tables, and **calls an OCR engine** for the letters | Docling, Marker, MinerU, PP-StructureV3, Unstructured |
| **3. PDF reader** | Extracts text that already exists in the file. **It is not OCR** and returns nothing for a scan | pdfplumber, pypdfium2, pypdf, PyMuPDF |
| **4. Vision-language model (VLM)** | One model looks at the image and *writes* the text together with the tables. Understands layout well, but writes what seems likely to it, so it can change the original unnoticed | PaddleOCR-VL, Surya 2, Claude |

So "Docling or Tesseract?" is not a real choice: Docling can use Tesseract inside.

## Test method

- **Sample:** 4 pages of plain text from 4 different scans (A–D) and 2 pages from the "scan with tables", where the tables are rotated by 90°.
- **Reference:** all 6 pages were transcribed by hand from the images, before looking at the tools' output: about 10,800 characters and 1,538 words. The plain text has 188 letters with diacritics, and the tables have 23 filled cells.
- **Wider table check:** 32 pairs "name → number in the last column" were read by hand on all 18 pages with a table. The check is whether the number stayed in the right row.
- **Input:** the same PNG, 300 dpi. Tables were tried both rotated and corrected beforehand.
- **Machine:** Docker, RTX 4060 Laptop 8 GB. Other jobs ran at the same time, so **times are approximate**. Model loading is not included.

**CER** is the share of wrong characters and **WER** the share of wrong words. Lower is better.

## Results

### Plain text (4 pages)

| Tool | CER | WER | Wrong diacritics | s/page | Device |
|---|---|---|---|---|---|
| Surya 2.5 (llama.cpp) | 0.00% | 0.00% | 0/188 | 8.4 | GPU |
| Indra OCR 1.3.1 | 0.00% | 0.00% | 0/188 | 1.6 | CPU |
| Indra Tiny | 0.04% | 0.28% | 2/188 | 1.0 | CPU |
| PaddleOCR 3.8 (PP-OCRv6 medium) | 0.07% | 0.57% | 0/188 | 1.6 | GPU |
| RapidOCR 3.10.1 (default model) | 0.08% | 0.76% | 0/188 | 3.2 | CPU |
| **Tesseract 5.5 `srp_latn`, "best" model** | **0.08%** | **0.76%** | **0/188** | **2.3** | **CPU** |
| Tesseract 5.5 `srp_latn`, Debian model | 0.11% | 0.95% | 0/188 | 2.7 | CPU |
| Docling 2.159 + Tesseract | 0.10% | 0.76% | 0/188 | 5.0 | GPU |
| PP-StructureV3 (PP-OCRv6) | 0.26% | 2.55% | 0/188 | 1.5 | GPU |
| Docling 2.159 + RapidOCR | 0.33% | 1.04% | 0/188 | 3.2 | GPU |
| PP-StructureV3 (set to Serbian: PP-OCRv5) | 0.43% | 3.78% | 8/188 | 3.4 | GPU |
| PaddleOCR-VL 1.8 (llama.cpp) | 0.47% | 2.65% | **17/188** | 3.5 | GPU |
| EasyOCR 1.7.2 | 1.59% | 8.03% | 0/188 | 4.4 | GPU |
| docTR 1.2 (default model) | 2.98% | 19.57% | **188/188** | 0.6 | GPU |
| Docling 2.159 + EasyOCR | 10.31% | 14.65% | 5/188 | 6.0 | GPU |

- **The first eight are practically equal.** On a sample this small, a difference of 0.1% is a few characters.
- Typical errors are small, e.g. (invented examples) `rad i odmor` → `radi odmor` or `Plan` → `Pian`. PaddleOCR-VL regularly changes `šć` to `šč` and sometimes `ž` to `z`.
- docTR with the default model does not know č, ć, š, ž and đ, so it is ruled out.
- EasyOCR confuses zero, the letter O and one, which is bad for amounts and dates. On its own it kept whole numbers on the text pages but added zeros that do not exist; inside Docling it got several numbers wrong on one page.
- Docling with RapidOCR put one line of text in the wrong place in each of the two tests. The letters were correct, but the order was not.

### Tables

"Cells" are filled cells with at least 90% correct text in the right row and column. The check on 18 pages was done on pages corrected beforehand.

| Tool | Cells, rotated page | Cells, corrected page | Number next to the right row (18 pages) | s/page |
|---|---|---|---|---|
| **Tesseract by cells (our trial)** | **22/23** | **22/23** | **32/32** | 3.9 |
| PaddleOCR-VL 1.8 | **23/23** | **23/23** | **32/32** | 3.9 |
| Surya 2.5 | 6/23 | **23/23** | **32/32** | 8.1 |
| Docling + RapidOCR | 2/23 | **23/23** | 27/32 | 4.0 |
| Docling + EasyOCR | 0/23 | 20/23 | not measured | 4.8 |
| Docling + Tesseract | 2/23 | 18/23 | not measured | 4.6 |
| PP-StructureV3 (PP-OCRv6) | 16/23 | 16/23 | 12/32 | 1.5 |
| Indra OCR | 6/23 | 6/23 | 0/32 | 3.0 |
| Tesseract, whole page | 0/23 | 0/23 | – | 2.6 |

- **Rotation is solved before everything else.** Docling and Surya make mistakes on a rotated page and not on a corrected one. Tesseract's orientation check (OSD) was correct on all 77 scanned pages.
- **Good text does not mean a good table.** Indra reads 99% of the words in a table but does not link the numbers to the right row.
- **A small sample can mislead.** Docling had 23/23 on two pages, but on all 18 the number did not stay in its column in 5 cases.
- **Tesseract on a whole table loses single digits.** The numbers in the last column simply disappeared. By cells it found them all.
- **A VLM "corrects" the original.** Surya replaced words mistyped in the source with correct ones, and on one rotated page it skipped part of the text without warning. For citations this is a risk.

### Memory

| Tool | RAM | Video memory |
|---|---|---|
| Tesseract | about 0.2 GB | – |
| Indra / RapidOCR | 0.65 / 0.7 GB | – |
| Docling + RapidOCR | 2.5–3 GB | 0.8 GB; also works without a GPU (3.8 s/page of text) |
| PaddleOCR (PP-OCRv6 medium) | 2.2 GB | 4.9 GB |
| Surya / PaddleOCR-VL through llama.cpp | not measured exactly | roughly 2–3 GB |

Surya works without a GPU, but needs about 55 s per page.

## Tesseract model comparison

24 Dec 2026. Tesseract 5.5.0, 300 dpi: 59 digital pages of legal text, where the correct text is known, and 75 Latin-script pages of scans.

| | Debian | "best" |
|---|---|---|
| "i" read as "ı" in the legal text (of 9,354) | 616 | 591 |
| Same on the scans | 3 | 3 |
| CER of the legal text | 0.69% | 0.68% |
| CER when "ı" is replaced with "i" | 0.29% | 0.30% |
| Time per scanned page, 10 in parallel | 3.5 s | 5.1 s |

- **"best" does not solve the error with the letter "i".** The differences between the models are within noise, so the earlier recommendation of the "best" model (based on 4 pages) no longer applies.
- **Banning the character "ı" in Tesseract is not good:** in about a quarter of the cases the whole word disappears, and some become "1" or "I".
- Both models read "j" as "J" about 290 times in the legal text. This was not found on the scans.
- The scans have no correct text to compare with, so an error that both models make is not visible.

## Trial: cells of scanned tables

25 Dec 2026. Python 3.14, OpenCV 5.1.0, Tesseract 5.5.0, 300 dpi. The cells are found from the ruled lines, without an AI model, and Tesseract reads each cell separately. Tried on all 108 scanned pages from `source/`; tables are on 18, and they contain 32 pairs "name → number".

| How the cells are found | Number next to the right row |
|---|---|
| `Pillow` + `pdfplumber` | 27/32; another setting 23/32 |
| **OpenCV** | **32/32** |

- **All 18 pages with a table were found**, with all 5 columns, including empty columns and a table with a single row.
- **One false table:** a stamp. The condition that a table is at least a third of the page wide solves it.
- **`--psm 6` is decisive.** Tesseract's default mode loses all single digits.
- In empty cells Tesseract sometimes sees "|", so such cells are not sent to OCR.
- Time per page is about the same as for reading the whole page. OpenCV and NumPy take about 240 MB.
- **Weaknesses on invented tables:** with 8-pixel breaks in the lines the table is not found; with 4-pixel breaks, lines of 6 pixels and thicker, and a skew of 0.7° or more, some of the cells are wrong. Additional tuning made the result worse and gave two false tables on real pages, so it was dropped.
- All tables are from one document. The text in the cells was compared only with the reading of the whole page, not with a manual transcription.

## Docling on the whole corpus

25 Dec 2026. `docling-serve` 1.43.0 on the CPU, RapidOCR, all 11 documents (225 pages). Compared with the code that was in use until then: `pdfplumber` for digital text, OpenCV and Tesseract for scans. That code is the reference for the tables, because it had 32 of 32 numbers right.

| | Docling | Code before |
|---|---|---|
| Digital tables with the same cells | 86 of 86 | reference |
| Number next to the right row, 18 scanned pages | **28 of 32** | 32 of 32 |
| Same, with `table_cell_matching` off | 26 of 32 | – |
| Word "o" read as zero on 5 scans (of about 200) | about 12–14 | 1–2 |
| Lost headings of articles | 1 | 0 found |
| Time for all documents | about 17.5 min | about 3 min |

- **In the 4 wrong rows the last column was not found**, and the number ended up in the text of another cell.
- **Rows that continue on the next page mostly lose their name.** Docling gives the parts of one table a different number of columns on different pages (from 2 to 5), and our rule compares the columns. Only 3 of 13 continuations got the name, and in those 3 a part of the text from the previous page was copied with it. The rule was then removed.
- **The lost heading** was at the top of a page, and Docling took it for a page header. Headers are now removed only when they repeat, which brought it back.
- **Turned pages:** on 8 invented scans the order of text and the tables were wrong at 90°, 180° and 270°. With the angle corrected first, all were the same as the upright page.
- **Heading labels are not reliable:** in one document nearly all headings of articles had the label, in another about a fifth. Sometimes a heading and the number of the article below it are joined into one line.
- **A few page numbers stay in the text of scans** (8 on 5 scans), because their height differs too much from page to page.
- The times are approximate: Docling ran in three containers at once. The better result expected on other kinds of documents was seen only on invented pages: a table without lines and text in two columns.

## Licences

| Tool | Code | Model weights | Closed product |
|---|---|---|---|
| Tesseract | Apache 2.0 | Apache 2.0 | yes |
| PaddleOCR, PaddleOCR-VL | Apache 2.0 | Apache 2.0 | yes |
| RapidOCR | Apache 2.0 | Apache 2.0 | yes |
| Docling | MIT | Apache 2.0 / CDLA-Permissive | yes |
| Indra Tiny | Apache 2.0 | Apache 2.0 | yes |
| **Surya, Marker, Indra (full model)** | Apache 2.0 | **OpenRAIL-M, modified** | **conditionally** |
| MinerU | Apache 2.0 + additional terms | depends on the model | yes, with attribution; paid above 20 million USD per month |
| EasyOCR, docTR | Apache 2.0 | not checked | – |

**Surya:** the [licence](https://huggingface.co/datalab-to/surya-ocr-2.5/raw/main/LICENSE) does not allow business use by companies with more than 5 million USD of annual revenue or raised capital, or by companies whose product competes with Datalab's. Section 8 requires the same licence to be applied to the model's **output** too. Use in a product needs legal advice or a paid licence first.

**Python:** of these tools, only Tesseract (and the Surya client, with the model as a separate service) could be installed from ready packages on Python 3.15. The most common reason is `onnxruntime`, which [has no package for 3.15](https://pypi.org/project/onnxruntime/#files). The container has since moved to Python 3.14, for which `onnxruntime` 1.32.0 has a package. Tools such as RapidOCR and Indra Tiny may therefore install in it now, but this has not been tried. A tool can also run as a **separate container**; Docling has an [official one](https://github.com/docling-project/docling-serve) (the CPU version is about 4.4 GB).

## Other options (not tested)

### Local

| Tool | Type | Licence | Note |
|---|---|---|---|
| Marker 2.2 | whole document | OpenRAIL-M weights | Uses Surya and Indra inside, so the same licence applies |
| MinerU 4.4 | whole document | see above | Requires Python below 3.15 |
| Unstructured 0.27 | whole document | Apache 2.0 | Requires Python below 3.15 |
| olmOCR 2 | VLM, 8.3 billion parameters | Apache 2.0 | Too large for our card without quantization; the model card lists only English |
| dots.ocr | VLM | MIT | Multilingual; Serbian not confirmed |
| DeepSeek-OCR 2 | VLM, 3.4 billion | Apache 2.0 | Serbian not confirmed |
| GLM-OCR | VLM, 1.3 billion | MIT | Lists 8 languages |
| LightOnOCR 3 | VLM, 4.5 billion | Apache 2.0 | Serbian not confirmed |
| Qwen3.5 (4B, 9B) | general VLM | Apache 2.0 | Not specialized for OCR |
| Pleias-OCR | small OCR, CPU | MIT | Released in December 2026, worth following |

### Cloud (data from documentation only)

Prices are in USD per 1,000 pages, without free quotas and discounts.

| Service | Serbian Latin | Plain text | With tables |
|---|---|---|---|
| Azure Document Intelligence | **listed** | 1.50 | 10 |
| AWS Textract | **listed**, for printed text | 1.50 | 15 |
| Google Document AI | only Cyrillic listed; Croatian is | 1.50 | 10 (Layout Parser) |
| Mistral OCR 4.1 | not stated | 4 | not stated separately |
| Claude (Sonnet 5.6) | no separate list for OCR | about 20–25, **our estimate** | same |

Estimate for Claude: a page is at most 4,784 input tokens (2 USD per million) and 1,000–1,500 output tokens (10 USD per million). Anthropic states that Claude can make mistakes or invent content on rotated images and does not recommend it for tasks that need perfect precision.

Our 77 pages would cost about 2 USD or less with any of the services. **Price is therefore not a criterion**; accuracy, privacy and dependence on the network are.

## When to change the choice

A stronger tool brings a separate container, more memory and a new dependency, and on our scans it did not show a benefit that justifies this.

| When | Move to |
|---|---|
| Scanned tables without lines or with merged cells appear | PaddleOCR-VL 1.8, with a check of diacritics |
| One tool is needed for PDF, Word and Excel | Docling + RapidOCR in a separate container, **never with EasyOCR** |
| Poor scans or handwriting | Compare Azure and Surya 2.5 (with the licence resolved) |

## Limitations and unverified points

- The sample is small and the scans are clean. The results do not apply to photographs, faded copies, handwriting or Cyrillic.
- Stamps and signatures were not measured.
- All scanned tables are from one document. The code for the cells was made while looking at exactly those pages, so its result is optimistic.
- One examiner (an AI model) transcribed the reference. On the 4 text pages two tools independently gave identical text, which is good confirmation; there is no such confirmation for the tables.
- Surya and PaddleOCR-VL were run through llama.cpp, not vLLM. PaddleOCR-VL through Paddle did not finish even the first page in several minutes, probably because it filled the video memory.
- PaddleOCR did not work on the CPU (a bug in the `paddlepaddle` 3.3.1 library). The same type of model was measured on the CPU through RapidOCR.
- Docling with the larger RapidOCR model on the CPU was stopped because it took more than a minute per page.
- It was not measured how much OCR errors really affect search. Evaluation will show that.
- The format of a table for RAG was not measured here; it is a separate decision.
- The licences were read, but this is not legal advice.

## Sources

Viewed 23 Dec 2026.

- Tesseract: [code](https://github.com/tesseract-ocr/tesseract), ["best" models](https://github.com/tesseract-ocr/tessdata_best)
- PaddleOCR: [README](https://github.com/PaddlePaddle/PaddleOCR), [PP-OCRv6](https://github.com/PaddlePaddle/PaddleOCR/blob/main/docs/version3.x/algorithm/PP-OCRv6/PP-OCRv6.en.md), [PaddleOCR-VL 1.8](https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.8)
- RapidOCR: [README](https://github.com/RapidAI/RapidOCR)
- Docling: [models and OCR engines](https://docling-project.github.io/docling/usage/model_catalog/), [docling-serve](https://github.com/docling-project/docling-serve)
- Datalab: [Surya](https://github.com/datalab-to/surya), [Marker](https://github.com/datalab-to/marker), [Indra OCR](https://huggingface.co/datalab-to/indra-ocr), [Indra Tiny](https://huggingface.co/datalab-to/indra-tiny)
- MinerU: [licence](https://github.com/opendatalab/MinerU/blob/master/LICENSE.md)
- VLM models: [olmOCR 2](https://huggingface.co/allenai/olmOCR-2-7B-1025), [dots.ocr](https://huggingface.co/dots-studio/dots.ocr), [DeepSeek-OCR 2](https://huggingface.co/deepseek-ai/DeepSeek-OCR-2), [GLM-OCR](https://huggingface.co/zai-org/GLM-OCR), [LightOnOCR 3](https://huggingface.co/lightonai/LightOnOCR-3-4B), [Pleias-OCR](https://huggingface.co/PleIAs/Pleias-OCR)
- Azure: [languages](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/language-support/ocr?view=doc-intel-4.0.0), prices from the [public price API](https://prices.azure.com/api/retail/prices) for the West Europe region
- AWS Textract: [languages](https://aws.amazon.com/textract/faqs/), [prices](https://aws.amazon.com/textract/pricing/) for the US West (Oregon) region
- Google Document AI: [languages](https://docs.cloud.google.com/document-ai/docs/languages), [prices](https://cloud.google.com/document-ai/pricing)
- Mistral OCR: [model and price](https://docs.mistral.ai/models/model-cards/ocr-4-1)
- Claude: [vision](https://platform.claude.com/docs/en/build-with-claude/vision), [prices](https://platform.claude.com/docs/en/about-claude/pricing)
