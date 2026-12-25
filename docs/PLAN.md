# DocuMind – main plan

The source of the requirements is `DocuMind_Tehnicka_specifikacija_v9.docx`. This plan changes the **order** from chapter 12 of the specification: RAG is built and measured first, and the rest of the platform comes later. Where the order differs, this document applies.

## Why RAG first

The quality of answers over real documents is the biggest risk of the project. Checking it does not need login, upload or a frontend, so it is checked before them.

## Phases

| Phase | Scope | Done when |
|---|---|---|
| **1. RAG demo** | Project setup, loading PDFs from the file system, basic OCR, hybrid search, one endpoint for questions, evaluation | Recall@5 ≥ 80% and a correct "not enough data" on questions without an answer |
| **2. Application around RAG** | Upload, Celery + Redis, processing statuses and retry, warning for pages with a large image ([decision](DECISIONS.md#pdf-reading)), checking how scanned tables are read on users' documents ([decision](DECISIONS.md#ocr)), login, basic React interface, streaming, CI | A user adds a PDF through the interface and gets an answer with citations |
| **3. DMS and access rights** | Folders, tags, versions, archive, duplicates, roles, rights per folder | Tests confirm that content does not leak through the API, search or RAG |
| **4. Assistant and reliability** | Conversation history, question rephrasing, DOCX/MD/HTML/TXT, Cyrillic and transliteration, showing source discrepancies, local LLM, answer ratings, audit, rate limiting, cost tracking | The MVP acceptance criteria are met (chapter 10.1 of the specification) |
| **5. Deployment** | Server, backup and tested restore, upgrades, reindexing | The system runs on a server, and restoring from backup has been tried out |
| **6. Search quality** | Real questions and user ratings, BM25 prototype, parent-child retrieval, [comparison of several embedding models through OpenRouter](RESEARCH_EMBEDDING.md#comparison-through-openrouter-for-later) in Serbian and English | Every change has a measured effect |
| **7. Connectors** | First connector: Confluence, SharePoint or Google Drive | Changes and deletions are synchronized, with rights mapping |
| **8. Technical documentation** | Profile for manuals, complex tables, advanced OCR, cross-language search | A separate evaluation set passes the agreed threshold |

Phases 1–4 make up the MVP. Only the phase that is next is worked out in detail: [phase 1 plan](PHASE_1.md).

## Differences from the specification

- **Hybrid search** (keyword + RRF, identifiers) is moved from phase 4 to phase 1. Transliteration stays in phase 4.
- **Basic OCR** is moved to phase 1, because 5 of the 11 documents in the initial corpus are scanned.
- **Login, Celery, Redis and React** are moved from phases 1–2 to phase 2.

## Rules from day one

1. RAG logic is a separate module that does not know where a document came from. The phase 1 command and the phase 2 upload call the same code.
2. From the start, the database has `Document` → `DocumentVersion` → `Chunk`.
3. The set of documents available to search is determined in one place. In phase 1 it lets everything through; in phase 3 access rights go in there.
4. PDF reading, OCR, embeddings and LLM are behind an interface and are chosen through configuration.
5. A change to chunking, the model or search is accepted only after a measurement.
6. Advanced features are not built in advance.
7. For now, document content may go to cloud providers. Privacy is introduced in later phases; the exact phase and scope are not yet set.
