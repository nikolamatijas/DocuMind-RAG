# Research: when a page goes to OCR

Date: 24 Dec 2026. The confirmed rules are in the [decisions](DECISIONS.md#pdf-reading). The choice of OCR tool is in [RESEARCH_OCR.md](RESEARCH_OCR.md), and reading text in [RESEARCH_PDF.md](RESEARCH_PDF.md).

> **The choice has changed.** Since 25 Dec 2026 [Docling](DECISIONS.md#pdf-reading) reads the documents instead of our own rule deciding what goes to OCR. This document stays as a record of the earlier choice.

## Conclusion

```text
fewer than 50 characters         → OCR of the whole page
otherwise                        → embedded text
   + images ≥ 50% of the page    → warning (moved to phase 2)
   + invalid characters ≥ 3%     → warning
OCR returned nothing             → warning
```

- Characters are counted without spaces and **before** headers and footers are removed.
- When OCR returns nothing, the page is empty or OCR failed.
- The threshold is part of the processing configuration: when it changes, the document is processed again.
- At the end, `ingest` lists suspicious pages as document ID and page number, and a person looks at them.

On our corpus this gives the same result as the simplest rule, "no characters at all" (rule A below). The difference is in future documents: rule A misses a scan where only the page number was added digitally.

**Why this matters, on an invented example.** A scanned rulebook page is an image. An archiving program added a digital page number at the bottom:

```text
A person sees:       Član 12. Rok za vraćanje knjige je 21 dan. ...            7
                     (Article 12. The deadline for returning a book is 21 days.)
The reader returns:  7
Rule A:              "has text" → no OCR → only "7" goes into the database
```

There is no error, and the whole page has disappeared from search. The two kinds of mistake therefore do not cost the same: **unnecessary OCR** costs a few seconds and an occasional wrong letter, while a **missed scan** loses content without a trace.

## Existing methods

| Method | What it catches | Weakness | Depends on the library? |
|---|---|---|---|
| No characters (A) | Clean scan, text converted to curves | One digital character is enough to fool it | no |
| Fewer than N characters (B) | Also a scan with a page number or a short stamp | A longer header exceeds the threshold | no |
| Text area | Similar to B | Harder to explain, and gives nothing more in our case | a little: needs character positions |
| Image area | A scan with any amount of text | A digital page with a background image looks the same | a little: needs image positions |
| Invisible text | An earlier OCR layer over a scan | Does not say whether the layer is good | **yes**: `pdfplumber` does not single it out, `pypdfium2` does |
| Invalid characters | A font without a valid character map | Does not see wrong but ordinary letters | **yes**, see [below](#measurement) |
| Recognizing meaningless text | Swapped letters | Rules depend on the language | no |
| Traces of ink outside the text | Curves, scans, images with text | Also reacts to photographs; needs the page to be rendered | needs a rendering program |
| OCR of everything, then comparison | Almost all of the above | Slowest; two texts must be compared | no |
| Decision per part of the page | Important text in an image on a digital page | Needs a layout model and joining of two texts | yes |

## How known tools decide

The code or official documentation was read on 24 Dec 2026.

| Tool | Rule | Default threshold |
|---|---|---|
| [OCRmyPDF](https://github.com/ocrmypdf/OCRmyPDF/blob/bb4ae65/src/ocrmypdf/_pipeline.py) (`bb4ae65`) | Any text: stops by default. `--skip-text` skips the page, `--redo-ocr` replaces the old OCR layer, `--force-ocr` runs OCR on everything ([modes](https://github.com/ocrmypdf/OCRmyPDF/blob/bb4ae65/docs/advanced.md)). A page with only drawings goes to OCR | none; one text record is enough |
| [Unstructured](https://github.com/Unstructured-IO/unstructured/blob/6d334c1/unstructured/partition/strategies.py) (`6d334c1`), `auto` | If at least one page has text, the **whole document** goes without OCR, except when tables or images are requested | none |
| [MinerU](https://github.com/opendatalab/MinerU/blob/8cfc1c8/mineru/backend/analysis/pdf/pipeline.py) (`8cfc1c8`), through the [docvortex](https://pypi.org/project/docvortex/) 0.9.2 package | A decision for the **whole document**, on a sample of up to 10 pages: little text, corrupted characters or text not visible under an image | average below **50 characters** per page; corrupted ≥ 3% of at least 300 characters |
| [Marker](https://github.com/datalab-to/marker/blob/7695e4c/marker/builders/line.py) (`7695e4c`) | Per page: no text, meaningless text, poor match with the layout or an unreliable text layer ([thresholds](https://github.com/datalab-to/marker/blob/7695e4c/marker/providers/pdf.py); the invisible text check is in the [indra-ocr](https://pypi.org/project/indra-ocr/) 1.3.1 package) | ≥ 2.5% invalid characters or ≥ 10% suspicious words |
| [Docling](https://github.com/docling-project/docling/blob/a9acd09/docling/models/base_ocr_model.py) (`a9acd09`) | Per part of the page: OCR where there is an image, no visible text or a drawing not explained by text | a [check for corrupted text](https://github.com/docling-project/docling/blob/a9acd09/docling/utils/text_quality.py) exists (3%), but is **turned off** |
| [PyMuPDF4LLM](https://github.com/pymupdf/pymupdf4llm/blob/ee01e69/src/ocr/analyze_page.py) (`ee01e69`) | Accepts an old OCR layer. Then it looks at invalid characters, and a small model decides for pages with images or curves | > 10% invalid; probability ≥ 0.93 |
| [pdf-inspector](https://github.com/firecrawl/pdf-inspector/blob/fb599f2/src/detector.rs) (`fb599f2`) | A large image with little text, an invisible layer, text in curves or a font without a map ([text quality check](https://github.com/firecrawl/pdf-inspector/blob/fb599f2/src/text_quality.rs)) | an image of 500,000 pixels and fewer than 10 text commands |
| [Google Document AI](https://docs.cloud.google.com/document-ai/docs/enterprise-document-ocr) | With `enableNativePdfParsing`: digital text is read, the rest goes to OCR, and the results are joined | not published |
| [Azure Document Intelligence](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/prebuilt/read?view=doc-intel-4.0.0) | The page we read does not say how it treats text the PDF already has | – |

There is no agreed standard. Simple tools only check whether there is text; more complex ones add images and character quality. They do not agree on an old OCR layer either: PyMuPDF4LLM keeps it, and pdf-inspector sends the page to new OCR.

## Measurement

**Corpus:** 11 documents, 225 pages: 77 scanned (scans A–E) and 148 digital. Read with `pdfplumber` 0.11.11 and `pypdfium2` 5.16.0.

| Signal | Scans (77) | Digital (148) |
|---|---|---|
| Characters without spaces | **always 0** | **at least 215**, then 219, 231, 252, 259 and 518 |
| Image area | always 100% | always 0% |
| Invisible and invalid characters | 0 | 0 |
| Text area | 0% | at least 6.4% |

- **The rules do not differ on the corpus.** A, B with any N from 1 to 215, and "images cover at least half the page" give the same result: 77/77 scans and 0/148 digital pages go to OCR. Only N = 300 adds 5 digital pages. They are title pages of the documentation, which was checked by eye.
- **There are no warnings on the corpus.** The additional checks therefore make no noise, but they prove nothing here either.
- **The threshold of 50 is not tuned on this data.** MinerU uses the same number, and it lies in the wide gap between 0 and 215. The limits of 50% and 3% are also taken from the tools as an order of magnitude, not measured.

**What unnecessary OCR costs.** All 148 digital pages were read with Tesseract 5.5 (`srp_latn`, Debian model, 300 dpi) and compared with the embedded text, regardless of word order:

- On five title pages, 178 of 180 words matched.
- In the documentation 99.6% of the words matched, and in the legal text 95.5%.
- **Main error in the legal text:** on 59 pages the standalone "i" was read about 660 times as "ı" (the letter without a dot). The same happened to the words "iz" and "ili". The "i" in the image is normal. On 12 checked pages of scans it occurred 4 times. The Tesseract models are compared on this error [here](RESEARCH_OCR.md#tesseract-model-comparison).
- It took about 4.5 s per page, with 14 pages at the same time.

So "OCR just in case" is not free, and a large image with a lot of text gives a warning, not automatic OCR.

**The same corrupted PDF, two libraries.** On an invented page without a character map, `pdfplumber` returns `(cid:79)(cid:68)`, so all characters are obviously invalid. `pypdfium2` returns `ODQ`, and only 5% looks invalid. The adapter should therefore return the **number of invalid characters**, and the rule must not look for the text `(cid:`.

## Difficult cases

The cases were tried on 19 invented pages. "OCR" means the page goes to OCR, "–" that the rule sees no problem. The last column is the result of the rule from the conclusion, including the large image warning.

| Case | A | B (N = 50) | Large image | Result |
|---|---|---|---|---|
| Clean scan, also when cut into strips | OCR | OCR | OCR | OCR |
| Scan + digital page number | **–** | OCR | OCR | OCR |
| Scan + short stamp (30 characters) | **–** | OCR | OCR | OCR |
| Scan + long header (173 characters) | **–** | **–** | OCR | warning |
| Scan + old OCR layer, good or bad | – | – | OCR | warning |
| Digital page with only a heading | – | OCR, unnecessary | – | OCR, text correct |
| Empty page | OCR | OCR | – | OCR, then warning |
| Digital page with a background image | – | – | OCR, unnecessary | warning |
| Large photograph with a short caption | – | OCR, unnecessary | OCR, unnecessary | OCR, text correct |
| Important table as a smaller image (22% of the page) | – | – | – | **not seen** |
| Font without a map or with private characters | – | – | – | warning |
| Map gives wrong ordinary letters | – | – | – | **not seen** |
| "č, ć, đ" written as "è, æ, ð" | – | – | – | **not seen** |
| Text converted to curves | OCR | OCR | – | OCR |
| Same, with a digital page number | – | OCR | – | OCR |

The image area is calculated as the **union of all images**. In a scan cut into 12 strips the largest single image covers only 9% of the page, and our scans also have 2–6 images per page.

Comparison with OCR reveals two of the three unseen cases: with wrong letters 10% of the words matched, and with wrong diacritics 73%. On correct corpus pages the lowest was 92%. A table in an image is seen this way only if words found by OCR alone are also considered.

## When to introduce a more complex rule

| When | What to add |
|---|---|
| Large image warnings repeat and are almost always scans | Automatic OCR for those pages |
| PDFs with an old OCR layer arrive | An invisible text check and new OCR |
| Important content is in images on digital pages | A decision per part of the page, e.g. Docling |
| A document with wrong letters is found | A check for the letters "è, æ, ð" or comparison with OCR on a sample of pages |
| The first document appears where OCR must be ordered by hand | A field in `source/metadata.yaml` that orders OCR for the document |

## Limitations and unverified points

- **The corpus is easy:** the scans have no characters, and the digital pages have no images. The measurement shows that the rule works on these 225 pages, not how good it is on new documents.
- The invented pages were made to show known cases, one for each. They do not say how common those cases are.
- The known tools were not run; the rules were read from the code. The rule of the model in PyMuPDF4LLM is not visible from the code.
- Not checked: filled form fields, white or hidden text, protected PDFs and photographs of documents.
- Why Tesseract makes mistakes on "i" in particular was not investigated.
