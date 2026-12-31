# Search measurements

Results of `python manage.py evaluate`. The newest is at the top. "Regular" and "identifier" are Recall@5 of these two categories; [what counts as found](DECISIONS.md#evaluation) is a separate decision. Only numbers and question IDs belong here, because the repository is public.

## 70 questions, 61 with an answer

47 regular and 14 with an identifier. 11 documents.

| Date | Settings | Chunks | Recall@5 | Regular | Identifier | Recall@20 | MRR | Page@5 | Accepted |
|---|---|---|---|---|---|---|---|---|---|
| 30 Dec 2026 | Semantic search, BGE-M3, chunks of up to **200** tokens and 50 for the context | 1,056 | 83% | 84% | 81% | 90% | 0.77 | 86% | Not decided |
| 30 Dec 2026 | Semantic search, BGE-M3, chunks of up to **450** tokens and 50 for the context | 747 | 79% | 82% | 70% | 91% | 0.73 | 83% | Not decided |

### Comparison of 200 and 450 tokens

- **Questions with a different Recall@5:** 200 is better for q11, q12, q30, q59 and q70, and 450 for q17. With 6 such questions, this can still be chance.
- **Missed by both:** q09, q11 (source 1), q13, q18 (source 2), q24 (source 1), q42, q46, q51, q55 and q60.
- **Missed only with 200:** q17, q18 (source 3) and q29 (source 2).
- **Missed only with 450:** q11 (source 2), q12, q18 (source 1), q29 (source 1), q30 (source 2), q59 and q70 (source 2).
- **No quote is divided between two chunks of 200 tokens**, so none is missed for that reason. This was calculated from the chunks of 450 tokens.
- **The first 5 chunks of 200 tokens have less text than the first 5 of 450**, so the LLM would get less with the same number of chunks.
