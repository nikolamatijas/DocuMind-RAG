# Istraživanje: kada stranica ide na OCR

Datum: 24. 12. 2026. Status: **prijedlog, odluku donosi korisnik.** Izbor OCR alata je u [ISTRAZIVANJE_OCR.md](ISTRAZIVANJE_OCR.md), a čitanje teksta u [ISTRAZIVANJE_PDF.md](ISTRAZIVANJE_PDF.md).

## Kratka preporuka

1. **OCR ako stranica ima manje od 50 znakova**, ne računajući razmake. To je opcija B sa N = 50.
2. **Upozorenje, bez automatske odluke**, ako stranica ima 50 ili više znakova, a uz to:
   - slike pokrivaju bar pola stranice, ili
   - bar 3% znakova je neispravno.
3. **Upozorenje i kad OCR ne vrati ništa.** Tada je stranica prazna ili OCR nije uspio.

`ingest` na kraju ispisuje sumnjive stranice kao ID dokumenta i broj stranice, a čovjek ih pogleda.

Na našem korpusu ovo daje isti rezultat kao najprostije pravilo A („nema nijednog znaka“). Razlika je u budućim dokumentima: pravilo A propušta sken na kojem je digitalno dodat samo broj strane.

## Problem na izmišljenom primjeru

Skenirana stranica pravilnika je slika. Program za arhiviranje joj je na dno dodao digitalni broj strane:

```text
Čovjek vidi:   Član 12. Rok za vraćanje knjige je 21 dan. ...            7
Čitač vraća:   7
Pravilo A:     „ima teksta“ → bez OCR-a → u bazu ulazi samo „7“
```

Greške nema, a cijela stranica je nestala iz pretrage. Zato dvije vrste greške nisu jednako skupe: **nepotreban OCR** košta nekoliko sekundi i poneko pogrešno slovo, a **propušten sken** gubi sadržaj bez traga.

## Koje metode postoje

| Metoda | Šta hvata | Slabost | Zavisi od biblioteke? |
|---|---|---|---|
| Nema znakova (A) | Čist sken, tekst pretvoren u krive | Jedan digitalni znak je dovoljan da prevari | ne |
| Manje od N znakova (B) | I sken sa brojem strane ili kratkim pečatom | Duže zaglavlje prelazi prag | ne |
| Površina teksta | Slično kao B | Teže se objašnjava, a kod nas ne daje više | malo: treba položaj znakova |
| Površina slika | Sken sa bilo kojom količinom teksta | Isto izgleda i digitalna stranica sa slikom u pozadini | malo: treba položaj slika |
| Nevidljiv tekst | Raniji OCR sloj preko skena | Ne govori da li je sloj dobar | **da**: `pdfplumber` ga ne izdvaja, `pypdfium2` da |
| Neispravni znakovi | Font bez ispravne mape znakova | Ne vidi pogrešna, a obična slova | **da**, vidi [ispod](#mjerenje) |
| Prepoznavanje besmislenog teksta | Zamijenjena slova | Pravila zavise od jezika | ne |
| Trag mastila van teksta | Krive, skenove, slike sa tekstom | Reaguje i na fotografije; traži crtanje stranice | treba program za crtanje |
| OCR svega, pa poređenje | Skoro sve navedeno | Najsporije; dva teksta treba uporediti | ne |
| Odluka po dijelu stranice | Važan tekst u slici na digitalnoj stranici | Treba model rasporeda i spajanje dva teksta | da |

## Kako odlučuju poznati alati

Pročitani su kod ili zvanična dokumentacija, 24. 12. 2026.

| Alat | Pravilo | Podrazumijevani prag |
|---|---|---|
| [OCRmyPDF](https://github.com/ocrmypdf/OCRmyPDF/blob/bb4ae65/src/ocrmypdf/_pipeline.py) (`bb4ae65`) | Bilo kakav tekst: podrazumijevano prekida rad. `--skip-text` preskače stranicu, `--redo-ocr` mijenja stari OCR sloj, `--force-ocr` radi OCR svega. Stranicu samo sa crtežima šalje na OCR | nema; dovoljan je jedan tekstualni zapis |
| [Unstructured](https://github.com/Unstructured-IO/unstructured/blob/6d334c1/unstructured/partition/strategies.py) (`6d334c1`), `auto` | Ako bar jedna stranica ima tekst, **cijeli dokument** ide bez OCR-a, osim kad se traže tabele ili slike | nema |
| [MinerU](https://github.com/opendatalab/MinerU/blob/8cfc1c8/mineru/backend/analysis/pdf/pipeline.py) (`8cfc1c8`), kroz paket [docvortex](https://pypi.org/project/docvortex/) 0.9.2 | Odluka za **cijeli dokument**, na uzorku do 10 stranica: malo teksta, pokvareni znakovi ili tekst koji se ispod slike ne vidi | prosjek ispod **50 znakova** po stranici; pokvareno ≥ 3% od bar 300 znakova |
| [Marker](https://github.com/datalab-to/marker/blob/7695e4c/marker/builders/line.py) (`7695e4c`) | Po stranici: nema teksta, besmislen tekst, loše poklapanje sa rasporedom ili nepouzdan tekstualni sloj | ≥ 2,5% neispravnih znakova ili ≥ 10% sumnjivih riječi |
| [Docling](https://github.com/docling-project/docling/blob/a9acd09/docling/models/base_ocr_model.py) (`a9acd09`) | Po dijelu stranice: OCR gdje je slika, gdje nema vidljivog teksta ili gdje crtež nije objašnjen tekstom | [provjera pokvarenog teksta](https://github.com/docling-project/docling/blob/a9acd09/docling/utils/text_quality.py) postoji (3%), ali je **isključena** |
| [PyMuPDF4LLM](https://github.com/pymupdf/pymupdf4llm/blob/ee01e69/src/ocr/analyze_page.py) (`ee01e69`) | Stari OCR sloj prihvata. Zatim gleda neispravne znakove, a za stranice sa slikama ili krivama odlučuje mali model | > 10% neispravnih; vjerovatnoća ≥ 0,93 |
| [pdf-inspector](https://github.com/firecrawl/pdf-inspector/blob/fb599f2/src/detector.rs) (`fb599f2`) | Velika slika uz malo teksta, nevidljiv sloj, tekst u krivama ili font bez mape | slika od 500.000 piksela i manje od 10 naredbi za tekst |
| [Google Document AI](https://docs.cloud.google.com/document-ai/docs/enterprise-document-ocr) | Uz `enableNativePdfParsing`: digitalni tekst se čita, ostalo ide na OCR, a rezultati se spajaju | nije objavljen |
| [Azure Document Intelligence](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/prebuilt/read?view=doc-intel-4.0.0) | Na pročitanoj stranici ne piše kako postupa sa tekstom koji PDF već ima | – |

Dogovorenog standarda nema. Jednostavni alati gledaju samo ima li teksta, a složeniji dodaju slike i kvalitet znakova. Ne slažu se ni oko starog OCR sloja: PyMuPDF4LLM ga čuva, a pdf-inspector stranicu šalje na novi OCR.

## Mjerenje

**Korpus:** 11 dokumenata, 225 stranica: 77 skeniranih (skenovi A–E) i 148 digitalnih. Čitano sa `pdfplumber` 0.11.11 i `pypdfium2` 5.16.0.

| Signal | Skenovi (77) | Digitalne (148) |
|---|---|---|
| Znakovi bez razmaka | **uvijek 0** | **najmanje 215**, zatim 219, 231, 252, 259 i 518 |
| Površina slika | uvijek 100% | uvijek 0% |
| Nevidljivi i neispravni znakovi | 0 | 0 |
| Površina teksta | 0% | najmanje 6,4% |

- **Pravila se na korpusu ne razilaze.** A, B sa svakim N od 1 do 215 i „slike pokrivaju bar pola stranice“ daju isto: na OCR ide 77/77 skenova i 0/148 digitalnih. Tek N = 300 dodaje 5 digitalnih stranica. To su naslovne strane dokumentacija, što je provjereno pogledom.
- **Upozorenja na korpusu nema.** Dodatne provjere zato ne prave šum, ali ovdje ništa i ne dokazuju.
- **Prag 50 nije podešen na ovim podacima.** Isti broj koristi MinerU, a nalazi se u širokoj praznini između 0 i 215. Granice od 50% i 3% su takođe preuzete kao red veličine iz alata, a ne izmjerene.

**Koliko košta nepotreban OCR.** Svih 148 digitalnih stranica pročitano je Tesseractom 5.5 (`srp_latn`, model iz Debiana, 300 dpi) i upoređeno sa ugrađenim tekstom, bez obzira na redoslijed riječi:

- Na pet naslovnih strana poklopilo se 178 od 180 riječi.
- U dokumentacijama se poklopilo 99,6% riječi, a u pravnom tekstu 95,5%.
- **Glavna greška u pravnom tekstu:** samostalno „i“ je na 59 stranica oko 660 puta pročitano kao „ı“ (slovo bez tačke). Isto se desilo riječima „iz“ i „ili“. Na slici je „i“ normalno. Na 12 provjerenih stranica skenova to se javilo 4 puta.
- Trajalo je oko 4,5 s po stranici, uz 14 stranica istovremeno.

Zato „OCR za svaki slučaj“ nije besplatan, pa velika slika uz dosta teksta daje upozorenje, a ne automatski OCR.

**Isti pokvareni PDF, dvije biblioteke.** Na izmišljenoj stranici bez mape znakova `pdfplumber` vraća `(cid:79)(cid:68)`, pa su svi znakovi očigledno neispravni. `pypdfium2` vraća `ODQ`, i samo 5% izgleda neispravno. Adapter zato treba da vrati **broj neispravnih znakova**, a pravilo ne smije da traži tekst `(cid:`.

## Teški slučajevi

Slučajevi su isprobani na 19 izmišljenih stranica. „OCR“ znači da stranica ide na OCR, „–“ da pravilo ne vidi problem.

| Slučaj | A | B (N = 50) | Velika slika | Preporuka |
|---|---|---|---|---|
| Čist sken, i kad je isječen u trake | OCR | OCR | OCR | OCR |
| Sken + digitalni broj strane | **–** | OCR | OCR | OCR |
| Sken + kratak pečat (30 znakova) | **–** | OCR | OCR | OCR |
| Sken + dugo zaglavlje (173 znaka) | **–** | **–** | OCR | upozorenje |
| Sken + stari OCR sloj, dobar ili loš | – | – | OCR | upozorenje |
| Digitalna stranica samo sa naslovom | – | OCR, nepotreban | – | OCR, tekst tačan |
| Prazna stranica | OCR | OCR | – | OCR, pa upozorenje |
| Digitalna stranica sa slikom u pozadini | – | – | OCR, nepotreban | upozorenje |
| Velika fotografija sa kratkim opisom | – | OCR, nepotreban | OCR, nepotreban | OCR, tekst tačan |
| Važna tabela kao manja slika (22% stranice) | – | – | – | **ne vidi se** |
| Font bez mape ili sa privatnim znakovima | – | – | – | upozorenje |
| Mapa daje pogrešna obična slova | – | – | – | **ne vidi se** |
| „č, ć, đ“ zapisani kao „è, æ, ð“ | – | – | – | **ne vidi se** |
| Tekst pretvoren u krive | OCR | OCR | – | OCR |
| Isto, uz digitalni broj strane | – | OCR | – | OCR |

Površina slika se računa kao **unija svih slika**. U skenu isječenom u 12 traka najveća pojedinačna slika pokriva samo 9% stranice, a i naši skenovi imaju po 2–6 slika na stranici.

Dva od tri nevidljiva slučaja otkriva poređenje sa OCR-om: kod pogrešnih slova poklopilo se 10% riječi, a kod pogrešnih kvačica 73%. Na ispravnim stranicama korpusa najmanje je bilo 92%. Tabela u slici se tako vidi samo ako se gledaju i riječi koje je našao jedino OCR.

## Preporuka za fazu 1

```text
manje od 50 znakova              → OCR cijele stranice
inače                            → ugrađeni tekst
   + slike ≥ 50% stranice        → upozorenje
   + neispravni znakovi ≥ 3%     → upozorenje
OCR vratio prazno                → upozorenje
```

- Znakovi se broje **prije** uklanjanja zaglavlja i podnožja.
- Interfejs čitača vraća po stranici: tekst, broj neispravnih znakova i udio površine pod slikama. Pravilo je obična funkcija nad ta tri podatka.
- Prag je dio konfiguracije obrade: kad se promijeni, dokument se obrađuje ponovo.

| Kada uvesti složenije pravilo | Šta dodati |
|---|---|
| Upozorenja o velikoj slici se ponavljaju i skoro uvijek su skenovi | Automatski OCR za te stranice |
| Stižu PDF-ovi sa starim OCR slojem | Provjeru nevidljivog teksta i novi OCR |
| Važan sadržaj je u slikama na digitalnim stranicama | Odluku po dijelu stranice, npr. Docling |
| Nađe se dokument sa pogrešnim slovima | Provjeru slova „è, æ, ð“ ili poređenje sa OCR-om na uzorku stranica |

## Ograničenja i neprovjereno

- **Korpus je lak:** skenovi nemaju nijedan znak, a digitalne stranice nijednu sliku. Mjerenje pokazuje da pravilo radi na ovih 225 stranica, a ne koliko je dobro na novim dokumentima.
- Izmišljene stranice su pravljene da pokažu poznate slučajeve, po jedna za svaki. Ne govore koliko su ti slučajevi česti.
- Poznati alati nisu pokretani; pravila su pročitana iz koda. Pravilo modela u PyMuPDF4LLM-u se iz koda ne vidi.
- Nisu provjereni: popunjena polja obrazaca, bijeli ili sakriveni tekst, zaštićeni PDF-ovi i fotografije dokumenata.
- Zašto Tesseract griješi baš na „i“ nije istraženo. Model „best“ na tome nije isproban.

## Pitanja za odluku

1. **Prag:** B sa N = 50 (preporuka) ili A?
2. **Velika slika uz dosta teksta:** samo upozorenje (preporuka) ili odmah OCR?
3. **Sumnjiva stranica:** učitati je i prijaviti (preporuka) ili odbiti cijeli dokument dok je neko ne pogleda?
4. **Ručna ispravka:** treba li u `source/metadata.yaml` polje kojim se za dokument naređuje OCR? Preporuka: tek kad se pojavi prvi takav dokument.

## Izvori

Uz linkove u tabeli alata:

- OCRmyPDF: [načini rada](https://github.com/ocrmypdf/OCRmyPDF/blob/bb4ae65/docs/advanced.md)
- Marker: [čitanje PDF-a i pragovi](https://github.com/datalab-to/marker/blob/7695e4c/marker/providers/pdf.py); provjera nevidljivog teksta je u paketu [indra-ocr](https://pypi.org/project/indra-ocr/) 1.3.1
- pdf-inspector: [provjera kvaliteta teksta](https://github.com/firecrawl/pdf-inspector/blob/fb599f2/src/text_quality.rs)
