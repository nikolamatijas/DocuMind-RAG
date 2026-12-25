# Research: reading PDFs that already have text

Date: 23 Dec 2026, with Unstructured added on 24 Dec 2026. The confirmed choices are in the [decisions](DECISIONS.md#pdf-reading). Scans are covered in [RESEARCH_OCR.md](RESEARCH_OCR.md).

> **The choice has changed.** Since 25 Dec 2026 [Docling](DECISIONS.md#pdf-reading) reads the documents instead of `pdfplumber`. This document stays as a record of the earlier choice.

## Conclusion

**`pdfplumber` 0.11.11 for both text and tables** (MIT licence).

- On 7 pages transcribed by hand it gave practically exact text and all 118 cells from 8 tables, with two small rules described [below](#procedure-for-text-and-tables).
- It gives everything we need: the position, font and size of each character, the page number and tables.
- Neither it nor its dependencies are under AGPL or GPL.
- The drawback is speed: about 15–22 s for all 148 pages. Loading is done rarely, so this is not an obstacle.

PyMuPDF is equally accurate and faster, but its AGPL licence is a risk for a closed commercial product.

### Procedure for text and tables

For each page:

1. If the page has no text, it is sent to OCR.
2. The header and footer are separated by position.
3. To find tables, only thin lines are kept (narrower than 2 points), without coloured backgrounds.
4. A table is read by cells. Its text is removed from the plain text, so that it does not appear twice.
5. The rest is read line by line, with font and size for recognizing headings.
6. The parts are put together from top to bottom, with the page number.

Without steps 3 and 4 the error is 3.34%, and with them 0.01%.

`pypdfium2` arrives as a dependency of pdfplumber and can make the page image for OCR, so no new package is needed for that.

### Alternatives

| Option | When to choose it | Cost |
|---|---|---|
| `pymupdf-lite` 2.3 | If we accept AGPL or buy a licence | Same accuracy, roughly twice as fast; legal risk |
| `pypdfium2` for text + `pdfplumber` for tables | If speed becomes a problem | Two sources of positions to reconcile; this combination was not tested |
| `pdf_oxide` | Worth following | Very fast, but the version is still 0.x, and in our case it writes the footer into tables |

## Why reading a PDF is hard

A PDF is closer to instructions for a printer than to a Word document: "draw the letter A at position (72, 540) with this font". It usually has no record of "this is a heading" or "this is a table row". The reader must work it out:

| Task | What can go wrong | Consequence for RAG |
|---|---|---|
| Letters from the font | Wrong character map: `č` becomes another character | The word cannot be found |
| Words and spaces | A space is often not recorded but calculated from the distance | "radniodnos" or "rad ni" instead of "radni odnos" |
| Order | Text is read across columns | Sentences get mixed |
| Tables | Only lines and letters exist | A number is linked to the wrong row |
| Headers and footers | They look like ordinary text | The same line pollutes every chunk |

An invented example of a table row where the text wraps inside the cells (annual leave | at least 20 working days | the request is submitted earlier):

```text
| Godišnji odmor | najmanje 20 | zahtjev se      |
|                | radnih dana | podnosi ranije  |

Reading line by line:  Godišnji odmor najmanje 20 zahtjev se radnih dana podnosi ranije
Reading by cells:      Godišnji odmor | najmanje 20 radnih dana | zahtjev se podnosi ranije
```

All words are correct in both cases, but the first version is meaningless. That is why tables are read separately.

## Test method

- **Documents:** 5 documentation files with tables (89 pages, made from a browser) and 1 legal text (59 pages, Word). One scan of 8 pages was used only to check pages without text.
- **Manual reference:** 7 pages, 2,891 words, 319 letters with diacritics, 8 tables with 118 cells. It was transcribed from page images before looking at the tools' output. One table continues on the next page.
- **Wider table check:** all 86 table parts (a table on two pages counts twice), compared with the structure tags in the PDF itself. Only the rows below the header are compared, 1,442 cells in total, regardless of spaces.
- **Environment:** `python:3.15.3-slim-trixie`, 2 CPUs, 2 GB RAM, no GPU. Default settings, except where stated otherwise.
- **Time:** median of 5 runs for text and 3 for tables. **The machine was loaded** with other jobs, so times are approximate; the same measurement sometimes varied by a factor of two.

**CER** is the share of wrong characters and **WER** the share of wrong words. Lower is better. Both also penalize wrong order.

## Results

### Text

| Package | CER | WER | 148 pages | Memory | Python 3.15 | Licence |
|---|---|---|---|---|---|---|
| **pdfplumber 0.11.11, tables separately** | **0.01%** | **0.14%** | 20.8 s (with tables) | 113 MB | yes | MIT |
| pdfplumber 0.11.11, plain call | 3.34% | 3.52% | 32.8 s* | 50 MB | yes | MIT |
| pypdfium2 5.16.0 | 0.03% | 0.33% | 1.0 s | 24 MB | yes | BSD-3 / Apache-2.0 |
| pymupdf-lite 2.3 | 0.03% | 0.37% | 0.7 s | 63 MB | yes | **AGPL** or paid |
| pdf_oxide 0.3.79 | 0.03% | 0.30% | 1.2 s | 55 MB | yes | MIT or Apache-2.0 |
| pypdf 7.4.2 | 0.03% | 0.37% | 7.3 s | 40 MB | yes | BSD-3 |
| pdftext 0.7.1 | 0.03% | 0.33% | 7.8 s | 69 MB | yes | Apache-2.0 |
| pdftotext 4.0.0 (Poppler) | 0.03% | 0.33% | 0.5 s | 31 MB | only by building | wrapper MIT, **Poppler GPL** |
| kreuzberg 4.10.4 | 0.04% | 0.40% | 1.7 s | 82 MB | yes | MIT |
| Unstructured 0.27.40 `fast`† | 0.06% | 0.48% | 31 s | 601 MB | **no** | Apache-2.0 |
| docling-parse 7.29.1 | 0.29% | 1.99% | 22.4 s | 889 MB | yes | MIT |
| pdf-inspector 1.27.2 (Markdown) | 2.40% | 2.65% | 2.0 s | 40 MB | yes | MIT |
| Unstructured 0.27.40 `hi_res`† | 3.36% | 3.76% | about 19 min (with tables) | 1,972 MB | **no** | Apache-2.0 |
| playa-pdf 1.1.0 | 3.05% | 12.95% | 10.3 s | 41 MB | yes, from source | MIT |
| pdfminer.six 20260107 | 3.45% | 3.68% | 22.7 s | 47 MB | yes | MIT |
| liteparse 2.26.0 | 3.61% | 5.30% | 2.9 s | 47 MB | yes | Apache-2.0 |

\* Measured under a higher load than the first row, so it is slower although it does less work.

† Additional test (24 Dec 2026), on Python 3.13 and with more processor cores (`fast` 3, `hi_res` 5 per process), so the times are not directly comparable. For `hi_res` the time of all documents is added up.

- **Diacritics are not a problem.** Seven checked packages found the same number of letters with diacritics (7,004) on all 148 pages.
- The difference between 0.01% and 0.04% does not matter. It is mostly an extra space next to a comma or at a line break.
- Packages with about 3% **make mistakes in the order, not in the letters**, and in tables (except playa-pdf, which also loses spaces). On the legal text, which has no tables, almost all are without errors.
- The sample has no words split by syllable across lines. The only problem is compounds with a hyphen at the end of a line, such as "ne-" / "formalan". `pypdfium2` returns a special character there instead of the hyphen.
- For a scan, all packages return an empty page without an error. This is a reliable sign that the page needs OCR.

### Tables

| Package | Manually checked cells | Table parts without errors (of 86) | Time | Note |
|---|---|---|---|---|
| **pdfplumber + background filter** | **118/118** | **86** | included above | Chosen |
| pymupdf-lite 2.3 + same filter | 118/118 | 86 | about 12 s with text | AGPL |
| pdfplumber, default | 118/118 | 84 | 16 s | Does not find one table, breaks one up |
| pymupdf-lite 2.3, default | 118/118 | 84 | 10 s | The same two errors |
| Camelot 2.3.0 `lattice` | 118/118 | 83 | 49 s | Mixes the order in some cells |
| tabula-py 2.11.0 `lattice` | 118/118 | 81 | 11 s | Needs Java; some differences are only three dots instead of "…" |
| OpenDataLoader 2.7.0 | 117/118 | 81 | 67 s | Needs Java; deletes the hyphen at a line break |
| pdf_oxide 0.3.79 | 108/118 | 86** | 0.7 s | **Writes the footer into the table header** |
| PyMuPDF4LLM 2.3 (on Python 3.14) | 106/118 | 68 | not recorded | Needs `onnxruntime` |
| Unstructured 0.27.40 `hi_res` | 89/118 | 16 of 83*** | about 19 min | Omits rows and cells, see below |
| pdf-inspector 1.27.2 | 78/118 | 30 | 1.5 s | |
| liteparse 2.26.0 | 71/118 | 19 | 1.9 s | |

\*\* Not an independent confirmation: `pdf_oxide` reads the same tags that are used for the comparison here. Kreuzberg returned no table in our setup.

\*\*\* Counted only on the 83 parts that have at least one row below the header. By the same count, `pdfplumber` with the filter has 83/83 parts and 1,385/1,385 cells, and Unstructured 1,096/1,385.

**Unstructured.** `fast` reads text well but returns tables as plain text. `hi_res` finds where a table is, but an AI model reads its content from the image: in the sample it left out the whole last row of one table and one numeric value in another, without a warning. The tool does not support Python 3.15. On first use it downloads models; without a network `fast` returned an empty list, without an error. By default it sends usage data, which is turned off with `DO_NOT_TRACK=true`.

**Two findings not visible in the packages' documentation:**

1. **The structure tags in these PDFs are not reliable.** The documents are "tagged" (they record what is a heading and what is a cell), but footers and repeated headers are written into the wrong cells. That is why we read by position on the page, not by tags.
2. **Coloured backgrounds confuse table detection.** A grey box behind code in a cell looks like an extra line. When only thin lines are kept, the errors disappear.

### Headings, headers and footers

- All 21 headings from the manually checked pages were found as a separate line, with font and size, in all four checked packages (pdfplumber, pymupdf-lite, pypdfium2, pdf_oxide).
- In the documentation with tables the levels differ by size: 17, 13 and 11 points, bold. All 126 second-level subheadings matched the tags.
- In the legal text an article heading has the **same size** as the text. It is recognized by the bold font and the form "Član N" (Article N): 284 lines, all bold.
- In each document the footer is always at the same height and below the rest of the text, so it can be separated by position.

## Python versions

The tests ran on Python 3.15. The container has since moved to Python 3.14.

- `pip install pymupdf==2.3` fails on 3.15. Since version 2.0 the package always pulls in `onnxruntime`, which has no ready package for Python 3.15.
- Without a given version, `pip` takes the older 1.28.2 **without a warning**. In our test it corrupted identifiers with an underscore in tables: `radni_nalog` becomes `radni nalog _`. 2.3 does not have this error.
- `pymupdf-lite` 2.3 installs and works, but does not have PyMuPDF4LLM. The licence is the same.
- `pdfplumber` works on 3.15 in our test, but its README states testing only up to 3.14.

## Licences

> This is not legal advice. Consult a lawyer before commercial use.

| Licence | Practical meaning | Packages |
|---|---|---|
| MIT, BSD, Apache-2.0 | A closed and commercial product is allowed; the licence text is kept | pdfplumber, pdfminer.six, pypdfium2, pypdf, pdf_oxide, Camelot |
| GPL | Obligations arise when the software is delivered to someone else, e.g. as a Docker image | Poppler (under `pdftotext`) |
| **AGPL** | Obligations can also arise when users only use the software over a network | PyMuPDF (all variants), PyMuPDF4LLM, borb |

**What AGPL means for us.** Now, while the demo runs locally and the repo is public, the risk is small. If the product becomes closed, Artifex (the owner of PyMuPDF) requires either publishing the application's source code or a paid licence. Its FAQ explicitly mentions the case where PDFs are only read for RAG. Section 13 of the licence speaks of a *modified* version of the program, so Artifex's interpretation is broader than that section. A lawyer should assess that difference. The price is not public.

**Under pdfplumber** are: pdfminer.six (MIT), pypdfium2 (BSD-3/Apache-2.0) with Google's PDFium and its libraries, Pillow (MIT-CMU), cryptography (Apache-2.0 or BSD-3), cffi (MIT-0), pycparser (BSD-3) and charset-normalizer (MIT). Their licence texts must also be included when the product is delivered.

## Limitations and unverified points

- 7 of 148 pages were checked by hand. The five documentation files come from the same tool, so the table results are evidence for **such** tables, not for all PDFs.
- The background filter was tuned on the same documents on which it was measured. It should be checked again on new documents.
- The wider table check does not cover the text of column headers, because the tags are wrong there. Headers were checked only on the 8 manual tables.
- Not tested: tables without lines, merged cells, text in several columns, rotated pages, footnotes, protected and damaged PDFs, Cyrillic.
- No package joined tables that span two pages. In 20 cases the header repeats on the next page, which makes joining easier.
- borb was not measured, because it has the same AGPL obstacle.
- Marker and MinerU were not run; their licences and models are covered in the [OCR research](RESEARCH_OCR.md#licences).
- The effect on search quality was not measured. `evaluate` will show that.

## Sources

- PyMuPDF: [changes by version](https://pymupdf.readthedocs.io/en/latest/changes.html), [licence FAQ](https://pymupdf.readthedocs.io/en/latest/faq/), [licence text](https://raw.githubusercontent.com/pymupdf/PyMuPDF/main/COPYING), [pymupdf-lite](https://pypi.org/project/pymupdf-lite/)
- [Artifex: licensing](https://artifex.com/licensing) and [AGPL-3.0, section 13](https://www.gnu.org/licenses/agpl-3.0.html)
- [onnxruntime: published files](https://pypi.org/project/onnxruntime/#files)
- pdfplumber: [README](https://github.com/jsvine/pdfplumber), [structure tags and their limitations](https://github.com/jsvine/pdfplumber/blob/stable/docs/structure.md), [changes](https://github.com/jsvine/pdfplumber/blob/stable/CHANGELOG.md)
- [pdfminer.six: licence](https://raw.githubusercontent.com/pdfminer/pdfminer.six/master/LICENSE)
- [pypdfium2: README and licences](https://pypdfium2.readthedocs.io/en/stable/readme.html)
- [pdf_oxide](https://github.com/yfedoseev/pdf_oxide), [Unstructured](https://pypi.org/project/unstructured/)
- [Marker](https://pypi.org/project/marker-pdf/), [MinerU: licence](https://raw.githubusercontent.com/opendatalab/MinerU/master/LICENSE.md), [MinerU on PyPI](https://pypi.org/project/mineru/)
