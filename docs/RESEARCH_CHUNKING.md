# Research: chunking strategy

As of 25 Dec 2026. The research covers combinations of several chunking techniques. It is based on published studies and on trying the splitting rules on our 11 documents. **Search quality was not measured on our documents**; that is possible from [step 4](PHASE_1.md#4-evaluation-set-and-first-measurement).

> **Everything here is a proposal.** What applies is only what is in the [decisions](DECISIONS.md), where so far the [rules for headings, for splitting text and tables, and for the added context](DECISIONS.md#chunking) are confirmed.

## Conclusion

**Proposal for the first version: split by headings, split further only what is too long, and put the heading path in front of the text.** No merging of short sections and no overlap.

```text
document
  → sections, by headings
  → a section that fits the limit        → one chunk
  → a section that is too long           → whole paragraphs and table rows, packed up to the limit
  → text for embedding                   = document name › heading path + chunk text
  → text for the citation                = chunk text only, as in the document
```

Compare in step 4, because the studies do not agree on them:

1. The same, with sections shorter than about 50 tokens merged with a neighbour.
2. The same, with chunks of about 200 tokens. This is the search half of parent-child.

The values 50 and 200 are proposals, not measured optima.

## Candidates

| Combination | How it fits here | Proposal |
|---|---|---|
| Headings + recursive splitting | Simple, repeatable, exact section in the citation | Base |
| **The same + heading path** | Costs almost nothing, and gives context to short chunks | **First version** |
| The same + merging of short sections | Fewer tiny chunks, but one chunk has several sections, so the citation is less exact | Compare in step 4 |
| Parent-child: search small chunks, give the LLM the section | Needs a second level and a limit for the parent. Planned for [phase 6](PLAN.md#phases) | Compare only small chunks now |
| Headings + context written by an LLM | One LLM call for each chunk at every indexing, and the text is not always the same | Not now |
| Headings + semantic splitting | Needs an embedding for every sentence and a threshold | Not now |
| Late chunking | Needs a vector for each token. The [Ollama API](https://github.com/ollama/ollama/blob/main/docs/api.md) documents one vector for each input | Not possible with Ollama |
| `HybridChunker` from Docling | See below | Not now |

**`HybridChunker`** was read in the code of `docling-core` 2.110.0 and in the API description of `docling-serve`; it was not run.

- It works on Docling's own format, and our cleaning works on our `Page`. The cleaned text would have to be turned back into Docling's format.
- It joins only pieces with the same heading, so it does not solve short neighbouring sections.
- In our 11 documents Docling gives every heading level 1, so its path would contain only the last heading.
- Its default tokenizer is not the one from BGE-M3.

## What the studies say

The numbers were checked in the text of the papers. Most papers are preprints and most data is in English. **No measurement for Serbian was found.**

| Topic | Result | What to keep in mind |
|---|---|---|
| Splitting by headings | [Study A](https://arxiv.org/abs/2610.10170), nDCG@10 on two sets: from 0.362 to 0.403 and from 0.098 to 0.117 against fixed size | Small effect |
| | [Study B](https://arxiv.org/abs/2603.23533), hybrid search: +7.5 points on scientific papers. On technical documentation +3.1 against windows of 512 characters, but −2.9 against windows of 256 tokens with overlap | The gain depends on the documents and on what it is compared with |
| Heading path | Study A: from 0.403 to 0.413 and from 0.117 to 0.125. Study B: no measurable effect when the search is inside one document | Study B assumes that the path helps mostly to tell documents apart. We search over many documents |
| Context from an LLM | Study A: below plain splitting by headings. Study B: LLM additions are 5.5 points better than the path with hybrid search on scientific papers, but not measurably better with a stronger retriever. [Anthropic](https://www.anthropic.com/news/contextual-retrieval) reports fewer failed searches, from 5.7% to 3.7% | Mixed. The last one is a vendor, and its number was not checked again |
| Semantic splitting | [The cost is not justified by consistent gains](https://arxiv.org/abs/2410.13070) | – |
| Late chunking with BGE-M3 | nDCG@10 fell from 0.459 to 0.361 in [study C](https://arxiv.org/abs/2610.29722). It was also worse in a [second study](https://arxiv.org/abs/2504.19754) | With some other models it helped |
| Parent-child | Study C: 0.475 against 0.465 without a parent. Study B: giving the whole section was worse for the same number of tokens, 44.3 against 48.1. Study A: choosing the section first and then the chunk was worse on both sets | Contradictory, and the three did not test the same thing |
| Chunk size | [Depends on the data](https://arxiv.org/abs/2505.21700): 64 tokens for short facts, 512–1024 for long explanations | No universal value |
| Overlap | [No measurable benefit](https://arxiv.org/abs/2601.14123) from 10–20% | Tested only with sparse search |
| Merging of similar chunks | Study B: recall fell from 48.1 to 46.0, but a correct chunk was among the first 5 more often, 81.1 against 77.2 | It merged by similarity, not only short sections |
| Table format, BGE-M3 | [Recall@5](https://arxiv.org/abs/2607.17742): row as a sentence 0.483, CSV 0.388, Markdown 0.344 | Whole tables. With the Qwen3 models the sentence was not better, so check this again if the model changes |
| Splitting of tables | [Between rows](https://arxiv.org/abs/2605.00318): MRR 0.595, ordinary recursive splitting 0.358, "column: value" cut without regard to rows 0.330 | Relevance was decided by matching text |

## Headings in our documents

Measured on saved answers from Docling, after our cleaning.

**Confirmed: a heading is what Docling labels as a heading, and nothing else.** The rule is the same for every document and does not depend on numbering, language or the kind of document.

| Documents | What the labels give |
|---|---|
| Functional documentation (5) | All 194 labelled numbered headings follow each other without a gap, and numbered lists are not labelled as headings. Outside the title pages, 3 introductions that end with a colon are labelled wrongly, and 1 case is unclear |
| Law | All 274 article headings are labelled, but 86 titles of topics above the articles are not. See the [improvements](DECISIONS.md#improvements-for-later) |
| Code of conduct, without articles and numbering | The labels are the only sign of where a section starts |
| Rulebooks (4) | In three, 86 of 94 article headings are labelled. In the fourth only 22 of 103 are, but its 60 other headings are labelled and still divide the text |

**Considered and left out: a rule for "Član N" (Article N).** It would recognise an article heading without a label. Of the 89 headings that it adds, 81 are in one document, and the platform is meant for any business document. The price is that in that document several articles can end up in one chunk, so the citation names the section but not always the article. The page stays correct.

A rule that a line ending with a colon is not a heading was left out too: it changes almost nothing in the chunks.

The reading step keeps the label as a level, in `TextLine.heading_level`.

### Other ways to find the structure

| Way | Works on scans | What is known | Proposal |
|---|---|---|---|
| Docling labels | Yes | Good in 10 of 11 documents | Base |
| **Labels + repeated shape**: when at least 3 labelled headings are the same apart from the numbers, other lines of that shape are headings too | Yes | Tried: adds 87 headings in 4 scanned rulebooks, all of them article headings, and nothing in the other 7 documents. 79 of the 87 are in one document. No word is written in the rule | Not now; an [improvement for later](DECISIONS.md#improvements-for-later) |
| Font size and bold text | No | Needs a second PDF reader next to Docling | Not now |
| Bookmarks in the PDF | If someone added them | None of our PDFs has any | Not now |
| LLM marks which lines are headings, and their level | Yes | Not tried. Also gives the levels, but it is one more call for each document and the result can differ between runs | Only if the levels turn out to be needed |

With the default settings Docling gives every heading level 1. The levels are an option, [tried later](#heading-levels-from-docling).

## Trying the rules on our documents

**This shows only the shape of the chunks, not the quality of search.** The limit is 450 tokens of text, or 512 with the path. Tokens are estimated as 3 characters each, because the BGE-M3 tokenizer was not available. A heading is what Docling labels. Table rows are written as "column: value".

| Documents | Rules | Chunks | Median tokens | 90th percentile | Under 50 tokens | On 2 or more pages |
|---|---|---|---|---|---|---|
| Functional documentation (5) | Paragraphs only, without headings | 182 | 417 | 446 | 0 | 67 |
| | **Headings + path** | 274 | 260 | 431 | 20 | 45 |
| | + merging under 50 | 265 | 275 | 432 | 8 | 45 |
| | Chunks of about 200 | 512 | 151 | 191 | 37 | 31 |
| Law, rulebooks and code of conduct (6) | Paragraphs only, without headings | 244 | 415 | 445 | 4 | 97 |
| | **Headings + path** | 552 | 139 | 348 | 81 | 64 |
| | + merging under 50 | 477 | 169 | 378 | 5 | 69 |
| | Chunks of about 200 | 774 | 123 | 191 | 116 | 51 |

- **Split tables**, with headings + path: 28 of 86 in the functional documentation, 16 of 18 in the others.
- **Headings without text below them:** 19 and 70. They must not be lost.
- **Whole section as a parent:** up to about 1,350 tokens in the functional documentation, but one annex with tables has about 11,600.
- **The rulebook with the most tables:** 11 of 29 rows are longer than 450 tokens, and 13 of 18 tables have an empty cell in the header.

## Proposed rules

| Case | Rule |
|---|---|
| Section too long | Pack whole paragraphs up to the limit. Split a paragraph by sentences only when it does not fit alone |
| Short section | Stays a separate chunk; the path gives it context |
| Heading without text | Goes into the path of the next section |
| Heading path | From the [levels given by Docling](#heading-levels-from-docling); before, from the numbering. A path that is too long is shortened |
| Table | Stays in its section, next to the text that explains it. If it does not fit there but fits alone, it starts a new chunk |
| Table too long | Split between rows, with the column names in every row. A row that is too long is split between cells, and its first cell is repeated |
| Overlap | None; the path and the column names are repeated instead |
| Section across pages | One chunk with `page_start` and `page_end`. Keeping the page of each part was [left out for now](DECISIONS.md#chunking) |
| Document without headings | Paragraphs packed up to the limit; the path is the document name |
| Text before the first heading | A separate chunk; the path is the document name |

One of these was not tried on our documents: a table that starts a new chunk to stay whole.

**Size.** The confirmed 450 tokens and 50 more for the path are our choice, not a limit of the model: BGE-M3 accepts 8192 tokens. It avoids a [reported problem](RESEARCH_EMBEDDING.md) with vectors from Ollama after 512 tokens, which was not checked in our use. Before comparing larger chunks, that has to be checked.

## What has to be settled first

- **Order of text: solved.** Docling sometimes read a heading after the text below it, so the text would go into the wrong section. The blocks are now [sorted from top to bottom](DECISIONS.md#pdf-reading), and the numbers above were measured with that correction. It stays wrong on 6 scanned pages with blocks side by side, mostly signatures.
- **Real token counts: solved.** The counts above are estimates; the exact ones are in the next section.

## Real token counts

Measured with the BGE-M3 tokenizer and the confirmed rules, on the same saved answers from Docling. The document names were written by hand, because the final ones come with `ingest`.

| | Estimate, 3 characters for a token | Exact |
|---|---|---|
| Chunks | 818 | 766 |
| Longest chunk | 422 tokens | 450 tokens |
| Chunks under 50 tokens | – | 134 |
| Chunks on 2 or more pages | – | 107 |

- **Characters for a token:** 3.5–3.6 in the functional documentation, 4.0–4.2 in the others.
- **Median chunk:** 128 tokens.
- **Context in front of the text:** at most 50 tokens, and no context had to be shortened.
- **The longest chunk with its context:** 478 tokens.

## Heading levels from Docling

Docling can find the level of a heading, but the option is off by default (`do_pdf_heading_hierarchy`). It uses the bookmarks of the PDF first, then the numbering, then the look of the letters. It changes the level of a heading and does not decide what a heading is; only a bookmark can turn a list item into a heading.

Tried on all 11 documents, with and without "glava" (chapter) and "član" (article) added to the words for numbering. The headings and the text of the 747 chunks are the same in both cases; only the levels differ, and with them the context of the chunks. The words are [not used for now](DECISIONS.md#chunking).

| Documents | With the words | Without them (used now) |
|---|---|---|
| Functional documentation (5) | All 126 numbered subheadings have the same parent as by our own rule | The same |
| Law, 65 pages, with bookmarks | Every article of the law gets its chapter | 35 articles lose their chapter, because topic titles that are not in the bookmarks get level 1 |
| Law, the same PDF without bookmarks | Every article gets its chapter | Everything on level 1 |
| Code of conduct | From the look of the letters, only partly right | The same |
| Four scanned rulebooks | Almost everything on level 1, with 3 wrong levels | From the look of the letters. In two of them the title of the document is above almost every heading, which only repeats its name. In the other two there are 6 levels: some articles get the right topic above them, others a wrong one |

The topic titles between the chapters and the articles of the law are still not recognised as headings, see the [improvements](DECISIONS.md#improvements-for-later).
