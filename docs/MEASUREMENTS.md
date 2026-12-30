# Search measurements

Results of `python manage.py evaluate`, and what was changed between them. The newest measurement is at the top of its table. The reasons for decisions are in [DECISIONS.md](DECISIONS.md); this file has only the numbers they are based on.

## How to add a measurement

1. Change one thing at a time. Otherwise it is not known what the result comes from.
2. Measure before and after the change, on the same documents and the same questions.
3. Add a row to the table of that question set. When the questions or the documents change, start a new table with a new measurement of the old settings, because results on different sets cannot be compared.
4. Record worse results too, and changes that were not accepted.
5. Write only numbers and question IDs. The repository is public, so names of documents, questions and answers do not belong here.

## What the numbers mean

| Measure | Meaning |
|---|---|
| **Recall@5** | Share of expected sources whose sentence is in the first 5 chunks. **The goal is at least 80%** |
| **Recall@20** | The same for the first 20 chunks: whether a missed source is at least close |
| **MRR** | How high the first correct chunk is: 1 for the first place, 0.5 for the second, 0.2 for the fifth |
| **Page@5** | Share of expected sources whose page is among the first 5 chunks, even if the chunk is a wrong one |

"Regular" and "identifier" are Recall@5 of these two categories. How a hit is counted is described in [DECISIONS.md](DECISIONS.md#evaluation).

## Question set 2: 47 tuning questions, 41 with an answer

In use from 30 Dec 2026. 32 regular and 9 with an identifier. 11 documents.

| Date | Change | Recall@5 | Regular | Identifier | Recall@20 | MRR | Page@5 | Accepted |
|---|---|---|---|---|---|---|---|---|
| 30 Dec 2026 | **First measurement on this set**: semantic search, BGE-M3, chunks of up to 450 tokens and 50 for the context (747 chunks) | 78% | 81% | 65% | 91% | 0.70 | 83% | Starting point |

**Missed sources:** the same as on set 1 (q09, q11 both, q12, q13, two of three for q18), and of the new questions q46, q51, q59, q60 and one of two for q70. The new ones were not yet checked for unlisted sources with a whole answer.

## Question set 1: 23 tuning questions, 20 with an answer

Used until 30 Dec 2026. 17 regular and 3 with an identifier. 11 documents. One question changes the result by 5 percentage points.

| Date | Change | Recall@5 | Regular | Identifier | Recall@20 | MRR | Page@5 | Accepted |
|---|---|---|---|---|---|---|---|---|
| 30 Dec 2026 | Chunks of up to 200 tokens instead of 450 (1,056 chunks) | 79% | 79% | 78% | 88% | 0.71 | 79% | Not decided: the difference is half a question. To be repeated on set 2 |
| 30 Dec 2026 | **First measurement**: semantic search, BGE-M3, chunks of up to 450 tokens and 50 for the context (747 chunks) | 77% | 76% | 78% | 88% | 0.65 | 82% | Starting point |

**Missed sources in the first measurement:** q09, q11 (both), q12, q13, and two of three for q18. No unlisted source with a whole answer was found for them.

**Comparison of 450 and 200 tokens:** made outside of the database, from the same pages. With 200 tokens, q12 moved from place 13 to 2 and one source of q11 from 9 to 4, but q17 fell from 5 to 73. When both may use at most 1,500 tokens of text, recall is 77% with 450 and 83% with 200. No quote was divided between two chunks.

## Known problems that affect the results

| Problem | Found | Status |
|---|---|---|
| In the law, 215 of 291 chunks have a wrong outer heading in the context, because Docling gives some topic titles a wider level than chapters. The context is a part of the text for embedding. The text, the article and the page in a citation are correct | 30 Dec 2026 | Not corrected. Its effect on the results is not known |
