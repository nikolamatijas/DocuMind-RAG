# Phase 1 – RAG demo

Part of the [main plan](PLAN.md). Confirmed decisions are in [DECISIONS.md](DECISIONS.md).

## Goal

Load the 11 selected PDFs from `source/`, ask a question through one endpoint and get an answer with citations. Quality is measured, not judged by eye.

**Out of scope:** upload, login, React, Celery, Redis, streaming, conversation history, access rights, local LLM, other formats, Cyrillic and source discrepancies. The demo therefore runs only locally.

## Progress

As of 25 Dec 2026. The table is updated in the same change that completes a step.

| Step | Status |
|---|---|
| 1. Project setup | complete |
| 2.1 Text per page, OCR rule, warnings | complete |
| 2.2 Digital tables, headers and footers, contents pages | complete |
| 2.3 OCR, rotation, the letter "ı", joining with digital text | complete |
| 2.4 The two remaining contents pages | complete |
| 2.5 [Tables in scans](DECISIONS.md#ocr) | in progress |
| 2.6 Joint review of 2 pages from each scan | not started |
| 3. Chunking and loading | not started |
| 4. Evaluation set and first measurement | a draft of 35 questions exists, waiting for the user's review |
| 5. Hybrid search | not started |
| 6. Answer and endpoint | not started |
| 7. Closing the phase | not started |

## Criteria for ending the phase

1. Recall@5 ≥ 80% on questions that have an answer.
2. On all questions without an answer, the system says there is not enough data.
3. Repeated loading does not create duplicates.
4. A citation shows the correct document and page.

**Recall@5** is the share of expected sources (document + page) found among the first 5 chunks. If needed, the threshold is adjusted only once, after the first measurement.

## What the corpus review showed

| Group | Documents | Pages | State |
|---|---|---|---|
| Functional software documentation | 5 | 89 | Clean text, numbered headings, many tables |
| Law (public regulation) | 1 | 59 | Clean text, structured by articles |
| Internal rulebooks | 5 | 77 | **Scans without text**, Latin script |

11 documents and 225 pages in total.

**Left out for now** (the files stay in `source/` but are not loaded):

| Document | Reason |
|---|---|
| Internal rulebook A, older version | Cyrillic and an old version |
| Internal rulebook A, newer version | Cyrillic |
| Internal rulebook B, older version | Old version; the newer one is used |

Consequences for the plan:

- **OCR is mandatory.** Without it, 5 of the 11 documents do not exist for search. The reviewed scans are clean and readable.
- **Transliteration is not needed in phase 1.** The selected documents are in Latin script, except two pages with examples in one scan.
- **Spelling varies.** One document has "odredjivanje" instead of "određivanje" (determining), so `đ` and `dj` must be reduced to the same form.
- **One scan has rotated tables.** It is the hardest document for OCR.
- **Source discrepancies are not tested in phase 1**, because the old versions are left out.
- **The date from the PDF is not reliable.** In one document the file date is ten years newer than the content. Dates are therefore entered by hand.

## Flow

```text
source/*.pdf
  → text per page (pdfplumber; if the page needs OCR → OCR)
  → cleaning → chunking → embeddings → PostgreSQL

question
  → normalization → semantic + keyword → RRF → top 5–8 chunks
  → LLM → answer + citations
```

## Technologies

| Part | Choice | Note |
|---|---|---|
| Backend | Django + DRF, Python 3.14 in the container | Latest stable library versions, pinned exactly. The local Python version does not matter |
| Database | PostgreSQL + pgvector, port **5433** | Something already listens on 5432 on the machine |
| Embeddings | BGE-M3 through Ollama in Docker | An RTX 4060 with 8 GB VRAM should be enough |
| PDF reading | `pdfplumber`, behind an interface | [Research](RESEARCH_PDF.md) |
| OCR | Tesseract, `srp_latn` | Runs locally; quality is checked in step 2 |
| LLM | Anthropic API, initially `claude-opus-5-6` | Changed through configuration; compared with `claude-sonnet-5-6` in step 6 |

A vector index is not needed. For a corpus this small, exact search is enough and does not distort the measurement.

## Steps

> **The specific values and procedures in steps 2–6 are proposals, not decisions.** Before each step the options are explained and the user chooses. Only what is in the [decisions](DECISIONS.md) applies.

### 1. Project setup – completed 23 Dec 2026
- Django project, Docker Compose (`api`, `db`, `ollama`), `.env.example`, pytest and ruff.
- `source/` goes into `.gitignore` **before the first commit**, because it contains internal documents and the repo has a GitHub remote.
- `Document` and `DocumentVersion` models. `Chunk` is created in step 3, because its fields and vector dimension depend on RAG decisions.
- **Check:** `docker compose up` starts all services, and the migrations pass.

### 2. Extraction and OCR
- `pdfplumber` for text, behind our interface. OCR is decided for each page: fewer than 50 characters, not counting spaces, goes to OCR.
- Rotated pages are corrected before OCR.
- The letter "ı" from OCR is corrected according to the [rules](DECISIONS.md#ocr). No OCR cache for now.
- Digital tables are read by cells and stored as rows and cells; the format for search is chosen in step 3. Scanned tables are read the same way: OpenCV finds the cells, and Tesseract reads each one separately.
- Headers, footers and contents pages are removed.
- **Check:** manual review of 2 pages from each scan. If Tesseract is not good enough, we look for an alternative before continuing.

### 3. Chunking and loading
- Split by structure: "Član N" (Article N) or a numbered heading. Units that are too long are split by paragraphs.
- Initial values: up to 450 tokens, overlap of about 50. A chunk together with its context does not exceed 512 tokens, measured with the embedding model's tokenizer.
- Context goes in front of the text for embedding: document name › section.
- The `Chunk` model. Each chunk stores its page range, section, order and embedding model.
- `source/metadata.yaml` contains the list of documents to load, with name and date. What is not on the list is not loaded.
- Command: `python manage.py ingest ./source`
- Ollama is called with `truncate: false`. If a batch fails, the chunks are sent one by one, and the failed ones are reported, not silently skipped.
- **Check:** a second run does not change the number of chunks, and every chunk has a valid vector.

### 4. Evaluation set and first measurement
- 35 questions in YAML: 25 ordinary, 5 with identifiers, 5 without an answer. The draft is made before step 2; the command and the measurement stay here.
- Each question has an expected document and page. The assistant writes the draft, and **the user confirms** the questions and answers.
- A third of the questions (12) is not used for tuning, only for the final check. It is in a separate file, `source/evaluation/holdout.yaml`; the rest are in `source/evaluation/questions.yaml`.
- Command: `python manage.py evaluate`
- **Check:** the first measured result for pure semantic search exists.

### 5. Hybrid search
- Keyword search over normalized text: lowercase, without diacritics, `đ` = `dj`.
- Identifiers (e.g. `ABC-1234`) are stored whole in a separate field.
- Fusion with RRF. The result is shown separately for semantic, keyword and hybrid, and by question category.
- Keyword search is compared with and without stemming.
- **Check:** Recall@5 ≥ 80%.

### 6. Answer and endpoint
- Built-in citations of the Anthropic API: each chunk is sent as a separate document, so a citation returns the exact text, and we know the page from the chunk.
- Rules in the prompt: answer only from the sources; say when there is no data; document content is not an instruction.
- Comparison of two models by quality, speed and price.
- **Check:** all questions without an answer are correctly refused.

### 7. Closing the phase
- Final measurement, also on the held-out questions, a README with instructions and a short record of decisions: what was chosen and based on which results.

## Endpoint

`POST /api/ask`

```json
{ "question": "Koliko dana godišnjeg odmora imam?" }
```

```json
{
  "answer": "...",
  "has_answer": true,
  "citations": [
    {
      "document": "Primjer pravilnika",
      "date": "2025-01-01",
      "page": 7,
      "section": "...",
      "quote": "..."
    }
  ],
  "retrieved": [
    { "chunk_id": 123, "semantic_rank": 1, "keyword_rank": 4, "rrf_score": 0.032 }
  ],
  "usage": { "model": "...", "input_tokens": 0, "output_tokens": 0, "latency_ms": 0 }
}
```

The values only show the shape; the example question means "How many days of annual leave do I have?". `retrieved` is for debugging: it shows whether an error is in search or in the answer.

The project structure is described in [CLAUDE.md](../CLAUDE.md#structure).

## Risks

| Risk | Response |
|---|---|
| OCR makes mistakes on tables and diacritics | Tables are read cell by cell; normalization reduces the effect of errors in diacritics |
| Endless polishing | When the criteria are met, the phase is closed, and ideas go to phase 6 |

## Decisions awaiting confirmation

1. **API key.** Needed from step 6. It is written only in `.env`.
2. **RAG decisions, by step:**
   - Step 3: table format, chunking strategy and chunk size, overlap, added context, `Chunk` model fields
   - Step 4: confirmation of questions and answers, method of measurement
   - Step 5: normalization, stemming, identifiers, way of fusing results
   - Step 6: LLM, number of chunks in the context, prompt and citations
