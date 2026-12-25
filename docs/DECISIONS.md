# Decisions

All decisions about how the system behaves and what it is built with. They are recorded only after the user confirms them. What is still waiting for an answer is in the [phase plan](PHASE_1.md#decisions-awaiting-confirmation); measurements and alternatives are in the research documents.

When a decision changes, its text and date change here, and the reason states what applied before.

## General

| Decision | Reason | Date |
|---|---|---|
| **Content may go to the cloud** for LLM, embeddings and OCR, including whole documents | Privacy is introduced later, and the local LLM stays in phase 4. This alone does not change the chosen tools | 23 Dec 2026 |
| **Replaceable tools go behind our interface**: PDF reading, OCR, embeddings, LLM | A replacement is a new adapter and a configuration change. The rest of the code does not import the library directly. A second adapter is not written in advance | 24 Dec 2026 |

## Documents and corpus

| Decision | Reason | Date |
|---|---|---|
| **The initial corpus has 11 documents**, without Cyrillic documents and old versions | They return in phase 4, with transliteration and the display of source discrepancies | 23 Dec 2026 |
| **Document versions are sequential numbers: 1, 2, 3...** | The number can be assigned automatically. Major.minor needs someone to judge how big a change is | 24 Dec 2026 |

## PDF reading

| Decision | Reason | Date |
|---|---|---|
| **`pdfplumber` to start with** | As accurate as PyMuPDF, and the MIT licence does not restrict a closed product. [Research](RESEARCH_PDF.md) | 24 Dec 2026 |
| **OCR is decided for each page separately**: a page with fewer than 50 characters, not counting spaces, goes to OCR | The threshold protects against scans with a digitally added page number. On the corpus it gives the same result as "no characters at all". [Research](RESEARCH_OCR_DETECTION.md) | 24 Dec 2026 |
| **A suspicious page is loaded and reported**: at least 3% of its characters are invalid, or OCR returned nothing | Automatic OCR would also affect correct pages | 24 Dec 2026 |
| **The check for large images is moved to [phase 2](PLAN.md#phases)**: a warning when images cover at least 50% of the page, because it may be a scan with wrongly recognized hidden text | The initial corpus has no such page among its 225 pages, and the risk comes with upload. The code was written and tested, so it can be taken from commit `856e25a`. [Research](RESEARCH_OCR_DETECTION.md) | 24 Dec 2026 |
| **Tables are read cell by cell**, and their text is not repeated in the plain text | Reading line by line mixes the text of neighbouring cells | 24 Dec 2026 |
| **A table across two pages stays in two parts** | The page in the citation stays correct. See the note below | 24 Dec 2026 |
| **A row that continues on the next page gets its name copied from the previous page**, and also the group before it if it is written there. The name column is the first one that is filled in all complete rows of the table | Without the name it is not known what the continuation refers to, and joining into one row would make the page in the citation wrong. On the corpus all 13 continuations without a name got one, and nothing changed in the digital documents. When the name itself is split, only its second part remains; in the corpus this is one row | 25 Dec 2026 |
| **A line that repeats at the same height on at least half of the pages is removed**; numbers are ignored in the comparison. Only pages with text count, and the line must be on at least 3 | Headers and footers would end up in many chunks. The threshold of half the pages preserves article headings, which appear at the same height on 27% of the pages of the law | 24 Dec 2026 |
| **A contents page is left out: at least half of its lines repeat on later pages**, and it has at least 5 lines. Numbering, dots and the page number are ignored in the comparison | It mentions every topic but contains no answer. The rule does not depend on the word "Sadržaj" (contents), the language or links. On the corpus, 83–93% of the lines repeat on contents pages, and at most 28% on other pages | 24 Dec 2026 |
| **A line also counts as part of the contents when it only begins with some later line** of at least 8 characters. Before, it had to be identical | OCR reads the dots between the heading and the page number as letters. On two scanned contents pages the share rose from 0% and 20% to 80%, and on other pages with at least 5 lines it is at most 37% | 24 Dec 2026 |

**Note on table headers.** It had also been agreed to copy the column header to the continuation of a table when it is missing. A review showed that digital documents have no such case: of 22 pairs, 20 repeat the header, and in 2 a different table starts on the next page. Copying would give those two wrong column names, so it is not introduced. In scanned tables the continuation does not repeat the row name, so only that is copied.

## OCR

| Decision | Reason | Date |
|---|---|---|
| **Tesseract**, behind our interface | It gets about 0.1% of characters wrong on 4 scanned pages of plain text. On 59 pages of legal text it is 0.69%, or about 0.29% once "ı" is replaced with "i". It runs on the CPU in the existing container and has the Apache 2.0 licence. [Research](RESEARCH_OCR.md) | 24 Dec 2026 |
| **The page angle is detected and corrected before OCR**, on every page that goes to OCR | Rotated tables cannot be read otherwise. Tesseract's check determined the angle correctly on all 77 scanned pages | 24 Dec 2026 |
| **Cyrillic is not supported for now**; OCR uses only the Serbian Latin model | The corpus has only two such pages, with examples of labels and no rules. Their Cyrillic text will be read incorrectly. Cyrillic comes in phase 4 | 24 Dec 2026 |
| **The `srp_latn` model from Debian** | Accuracy is the same as with the "best" model, and it is about 1.5 times faster and is installed together with Tesseract. [Comparison](RESEARCH_OCR.md#tesseract-model-comparison) | 24 Dec 2026 |
| **If reading one page fails, the whole document has failed**, and the error states the page number | Otherwise the document would be in search without that page, and nobody would notice | 24 Dec 2026 |
| **The page image is made at 300 dpi**; it is changed with the `OCR_DPI` variable | All OCR measurements were done at 300 dpi. A change means processing the scans again | 24 Dec 2026 |
| **For now OCR reads only one language**; more languages come when multilingual support is worked on | All scans in phase 1 are in Serbian. Proposal for later: the language is stored with the document, with Serbian Latin as the default. Correcting "ı" must then also depend on the language, because it would corrupt Turkish text | 24 Dec 2026 |
| **"ı" is corrected to "i" only when the rest of the word shows it**, and only in text from OCR. The rules are below | Tesseract often misreads "i", and blind replacement could change a number or a foreign name. On 59 pages of the law, 787 letters were corrected, 786 of those words are fully correct, and 2 letters were left | 24 Dec 2026 |
| **The digit "1" is not corrected to "i"** | A wrong article number, deadline or amount is worse than a wrong letter | 24 Dec 2026 |
| **The corrected text is stored, not the raw OCR text as well** | The original is the PDF, and the raw text can be obtained from it again | 24 Dec 2026 |
| **No OCR cache for now**; it is reconsidered in phase 4 | It only saves time, and adds the risk of using outdated text. OCR of 77 pages takes a few minutes. It is introduced earlier only if waiting starts to get in the way when tuning chunking | 24 Dec 2026 |
| **Scanned tables are read already in phase 1: OpenCV finds the cells from the ruled lines, and Tesseract reads each cell separately** (`--psm 6`). Before, it was agreed to read them as plain text in phase 1 | As plain text, some numbers disappear or are not next to the right row, and at least 2 of the 23 development questions depend on those tables. The trial found all 18 pages with a table and 32 of 32 numbers next to the right row. The choice is checked again in phase 2, because the code is sensitive to broken lines and skewed scans. [Research](RESEARCH_OCR.md#trial-cells-of-scanned-tables) | 25 Dec 2026 |

**Rules for "ı"**, in order:

1. Next to a digit (`2ı`, `1.ı`): stays.
2. A word with letters that Serbian does not have (`Yıldız`): stays.
3. The other letters are lowercase, except possibly the first (`ılı`, `Članovı`): becomes "i".
4. The other letters are uppercase, at least two (`ČLANOVı`): becomes "I".
5. It stands alone and the line has other words (`prava ı obaveze`): becomes "i".
6. Everything else: stays.

Both corrected and left letters are counted. A foreign name made of letters that also exist in Serbian (`Altın`) will be corrected wrongly.

## Embeddings

| Decision | Reason | Date |
|---|---|---|
| **Local BGE-M3 through Ollama** | Confirmed also after the research was revised for Serbian and English. Comparing several models through OpenRouter, with Qwen3-Embedding-8B as the main candidate, is left for [phase 6](PLAN.md#phases). [Research](RESEARCH_EMBEDDING.md) | 23 Dec 2026 |
| **We move to TEI if `NaN` errors or a change of vectors after 512 tokens appear in our use**, and a newer Ollama does not solve it | The research recommends TEI because of these reported problems | 23 Dec 2026 |

## Evaluation

| Decision | Reason | Date |
|---|---|---|
| **35 questions, drafted before step 2** | The questions do not depend on chunking or the model. They are valid only once the user confirms them | 24 Dec 2026 |
