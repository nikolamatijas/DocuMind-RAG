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
| **Docling reads the documents**: digital text, tables and OCR. It runs in its own container (`docling-serve`), on the CPU | Users will add documents that are not like the initial corpus, and our own code read only tables with ruled lines. Before: `pdfplumber`, Tesseract and OpenCV. On the initial corpus Docling is not better, and it is slower. [Measurement](RESEARCH_OCR.md#docling-on-the-whole-corpus) | 25 Dec 2026 |
| **Docling decides what goes to OCR** | It also reads images on pages that have digital text. Before: a page with fewer than 50 characters went to OCR. That threshold now only chooses the pages whose rotation is checked | 25 Dec 2026 |
| **A suspicious page is loaded and reported**: at least 3% of its characters are invalid, or nothing was found on it | Automatic OCR would also affect correct pages. Before, the second condition was that OCR returned nothing | 25 Dec 2026 |
| **The check for large images is moved to [phase 2](PLAN.md#phases)**: a warning when images cover at least 50% of the page, because it may be a scan with wrongly recognized hidden text | The initial corpus has no such page among its 225 pages, and the risk comes with upload. The code was written and tested, so it can be taken from commit `6070c50`. [Research](RESEARCH_OCR_DETECTION.md) | 24 Dec 2026 |
| **Tables are kept as rows and cells**, and their text is not repeated in the plain text | Reading line by line mixes the text of neighbouring cells. Before, our code found the cells; now Docling does | 25 Dec 2026 |
| **A table or a paragraph across two pages stays in two parts** | The page in the citation stays correct. Docling joins such a paragraph, so the adapter splits it again. See the note below | 25 Dec 2026 |
| **Text inside pictures is kept** | Docling can take a part of a scan for a picture, and its text would be lost. The price is that text from stamps is kept too | 25 Dec 2026 |
| **Blocks on a page are sorted from top to bottom, only when no two blocks are side by side**. Otherwise the order from Docling stays | Docling sometimes reads a heading after the text below it, and with splitting by headings that text would end up under the wrong one. Sorting a page with columns would mix them. Pages where a text comes after one that is lower on the page: law 14 → 0, scans 12 → 6, functional documentation 5 → 5 (title pages). All that remain have blocks side by side, mostly signatures. The 6 changed pages of the scans were checked by reading, and all are now in the right order. Before, this was left out for now | 25 Dec 2026 |
| **A row that continues on the next page does not get its name there** | Before, the name was copied from the previous page. With Docling only 3 of 13 continuations got it, and in those 3 a part of the text from the previous page was copied too, so a citation could show the wrong page. The rule was removed; a better one is left as an [improvement](#improvements-for-later) | 25 Dec 2026 |
| **A line that repeats at the same height on at least half of the pages is removed**; numbers are ignored in the comparison. Only pages with text count, and the line must be on at least 3 | Headers and footers would end up in many chunks. The threshold of half the pages preserves article headings, which appear at the same height on 27% of the pages of the law. The header and footer labels from Docling are not used, because it took the heading of an article at the top of a page for a header | 25 Dec 2026 |
| **A contents page is left out: at least half of its lines repeat on later pages**, and it has at least 5 lines. Numbering, dots and the page number are ignored in the comparison | It mentions every topic but contains no answer. The rule does not depend on the word "Sadržaj" (contents), the language or links. On the corpus, 83–93% of the lines repeat on contents pages, and at most 28% on other pages. What Docling itself recognises as a table of contents is left out as well | 25 Dec 2026 |
| **A line also counts as part of the contents when it only begins with some later line** of at least 8 characters. Before, it had to be identical | OCR reads the dots between the heading and the page number as letters. On two scanned contents pages the share rose from 0% and 20% to 80%, and on other pages with at least 5 lines it is at most 37% | 24 Dec 2026 |

**Note on table headers.** It had also been agreed to copy the column header to the continuation of a table when it is missing. A review showed that digital documents have no such case: of 22 pairs, 20 repeat the header, and in 2 a different table starts on the next page. Copying would give those two wrong column names, so it is not introduced.

## OCR

| Decision | Reason | Date |
|---|---|---|
| **RapidOCR, inside Docling** | It gave the best results with Docling. It sometimes reads the word "o" as zero: about 12–14 of 200 on the scans. Before: Tesseract. [Measurement](RESEARCH_OCR.md#docling-on-the-whole-corpus) | 25 Dec 2026 |
| **Tesseract finds the angle of scanned pages, and turned pages are marked as turned before Docling reads them**. Tesseract does not read the text | On a turned page Docling mixes up the order of the text and the rows and columns of tables, and its confidence stays at 0.99. Its own option for this did not help. Tesseract determined the angle correctly on all 77 scanned pages | 25 Dec 2026 |
| **Cyrillic is not supported for now** | The corpus has only two such pages, with examples of labels and no rules. Their Cyrillic text will be read incorrectly. Cyrillic comes in phase 4 | 24 Dec 2026 |
| **If reading one page fails, the whole document has failed**, and the error states the page number | Otherwise the document would be in search without that page, and nobody would notice | 24 Dec 2026 |
| **The page image for finding the angle is made at 300 dpi** | The angle was checked on the scans at 300 dpi. The `OCR_DPI` variable is removed, because Docling makes its own images for OCR | 25 Dec 2026 |
| **No OCR cache for now**; it is reconsidered in phase 4 | It only saves time, and adds the risk of using outdated text. It is introduced earlier only if waiting starts to get in the way when tuning chunking, which is more likely since Docling is slower than the code before it | 25 Dec 2026 |
| **Scanned tables are read by Docling, like digital ones** | Before: OpenCV found the cells and Tesseract read each one, with 32 of 32 numbers next to the right row. Docling has 28 of 32, which is accepted because it should also read tables without ruled lines. The choice is checked again in phase 2, on users' documents | 25 Dec 2026 |
| **The letter "ı" is no longer corrected** | The error came from Tesseract. RapidOCR did not return a single "ı" on the 5 scans | 25 Dec 2026 |

## Embeddings

| Decision | Reason | Date |
|---|---|---|
| **Local BGE-M3 through Ollama** | Confirmed also after the research was revised for Serbian and English. Comparing several models through OpenRouter, with Qwen3-Embedding-8B as the main candidate, is left for [phase 6](PLAN.md#phases). [Research](RESEARCH_EMBEDDING.md) | 23 Dec 2026 |
| **We move to TEI if `NaN` errors or a change of vectors after 512 tokens appear in our use**, and a newer Ollama does not solve it | The research recommends TEI because of these reported problems | 23 Dec 2026 |

## Evaluation

| Decision | Reason | Date |
|---|---|---|
| **35 questions, drafted before step 2** | The questions do not depend on chunking or the model. They are valid only once the user confirms them | 24 Dec 2026 |

## Improvements for later

Known weaknesses that are accepted for now. When one is taken up, the decision goes into the tables above.

| Improvement | Why it is needed | What is known | Added |
|---|---|---|---|
| **Names of table rows that continue on the next page of a scan** | Docling leaves out a column that is empty on a page, so the other columns move by one place. The part of a row on the next page has no name, so search does not know what it is about. There are 13 such rows in the corpus | Aligning the columns by their position on the page was tried: 13 of 13 names, and all digital tables stayed the same. It was left out for now. Copying the first cell of the previous row gives 10 of 13, and in 3 cases it takes the group for the name. All examples are from one document. [Measurement](RESEARCH_OCR.md#docling-on-the-whole-corpus) | 25 Dec 2026 |
