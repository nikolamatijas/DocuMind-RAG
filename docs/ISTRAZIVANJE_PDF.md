# Istraživanje: čitanje PDF-ova koji već imaju tekst

Datum: 23. 12. 2026. Status: **prijedlog, odluku donosi korisnik.** Skenovi (OCR) su posebna tema.

## Kratka preporuka

**`pdfplumber` 0.11.11 za tekst i za tabele** (MIT licenca).

- Na 7 ručno prepisanih stranica dao je praktično tačan tekst i svih 118 ćelija iz 8 tabela, uz dva mala pravila opisana [ispod](#prijedlog-za-tekst-i-tabele).
- Daje sve što nam treba: poziciju, font i veličinu svakog znaka, broj stranice i tabele.
- Instalira se na Python 3.15 iz gotovih paketa, a ni on ni njegove zavisnosti nisu pod AGPL-om ili GPL-om.
- Mana je brzina: oko 15–22 s za svih 148 stranica. Učitavanje se radi rijetko, pa to nije prepreka.

PyMuPDF je jednako tačan i brži, ali njegova AGPL licenca je rizik za zatvoren komercijalan proizvod. Uz to se puni paket `pymupdf` 2.3 trenutno **ne instalira normalno na Python 3.15**.

## Šta radi čitač PDF-a i zašto je to teško

PDF nije dokument kao Word. Bliži je uputstvu za štampač: „nacrtaj slovo A na poziciji (72, 540) ovim fontom“. Obično nema zapisa „ovo je naslov“ ili „ovo je red tabele“. Čitač to mora da zaključi:

| Zadatak | Šta može poći po zlu | Posljedica za RAG |
|---|---|---|
| Slova iz fonta | Pogrešna mapa znakova: `č` postane drugi znak | Riječ se ne može naći |
| Riječi i razmaci | Razmak često nije zapisan, nego se računa iz udaljenosti | „radniodnos“ ili „rad ni“ |
| Redoslijed | Tekst se čita preko kolona | Rečenice se miješaju |
| Tabele | Postoje samo linije i slova | Broj se veže za pogrešan red |
| Zaglavlja i podnožja | Izgledaju kao običan tekst | Isti red zagadi svaki chunk |

Izmišljen primjer reda tabele u kom se tekst prelama unutar ćelija:

```text
| Godišnji odmor | najmanje 20 | zahtjev se      |
|                | radnih dana | podnosi ranije  |

Čitanje red po red:  Godišnji odmor najmanje 20 zahtjev se radnih dana podnosi ranije
Čitanje po ćelijama: Godišnji odmor | najmanje 20 radnih dana | zahtjev se podnosi ranije
```

Sve riječi su tačne u oba slučaja, ali je prva verzija besmislena. Zato se tabele čitaju posebno.

## Kako je testirano

- **Dokumenti:** 5 dokumentacija sa tabelama (89 str., napravljene iz browsera) i 1 pravni tekst (59 str., Word). Jedan sken od 8 stranica služio je samo za provjeru stranica bez teksta.
- **Ručna referenca:** 7 stranica, 2.891 riječ, 319 slova sa dijakriticima, 8 tabela sa 118 ćelija. Prepisana je sa slika stranica prije gledanja izlaza alata. Jedna tabela prelazi na sljedeću stranicu.
- **Šira provjera tabela:** svih 86 dijelova tabela (tabela na dvije stranice broji se dvaput), poređenjem sa oznakama strukture u samom PDF-u. Porede se samo redovi ispod zaglavlja, ukupno 1.442 ćelije, bez obzira na razmake.
- **Okruženje:** `python:3.15.3-slim-trixie`, 2 CPU-a, 2 GB RAM-a, bez GPU-a. Podrazumijevana podešavanja, osim gdje piše drugačije.
- **Vrijeme:** medijana 5 pokretanja za tekst i 3 za tabele. **Mašina je bila opterećena** drugim poslovima, pa su vremena okvirna; ista mjera je znala da varira dvostruko.

**CER** je udio pogrešnih znakova, a **WER** udio pogrešnih riječi. Manje je bolje. Oba kažnjavaju i pogrešan redoslijed.

## Rezultati

### Tekst

| Paket | CER | WER | 148 str. | Memorija | Python 3.15 | Licenca |
|---|---|---|---|---|---|---|
| **pdfplumber 0.11.11, tabele odvojeno** | **0,01%** | **0,14%** | 20,8 s (sa tabelama) | 113 MB | da | MIT |
| pdfplumber 0.11.11, običan poziv | 3,34% | 3,52% | 32,8 s* | 50 MB | da | MIT |
| pypdfium2 5.16.0 | 0,03% | 0,33% | 1,0 s | 24 MB | da | BSD-3 / Apache-2.0 |
| pymupdf-lite 2.3 | 0,03% | 0,37% | 0,7 s | 63 MB | da | **AGPL** ili plaćena |
| pdf_oxide 0.3.79 | 0,03% | 0,30% | 1,2 s | 55 MB | da | MIT ili Apache-2.0 |
| pypdf 7.4.2 | 0,03% | 0,37% | 7,3 s | 40 MB | da | BSD-3 |
| pdftext 0.7.1 | 0,03% | 0,33% | 7,8 s | 69 MB | da | Apache-2.0 |
| pdftotext 4.0.0 (Poppler) | 0,03% | 0,33% | 0,5 s | 31 MB | samo gradnjom | omotač MIT, **Poppler GPL** |
| kreuzberg 4.10.4 | 0,04% | 0,40% | 1,7 s | 82 MB | da | MIT |
| Unstructured 0.27.40 `fast`† | 0,06% | 0,48% | 31 s | 601 MB | **ne** | Apache-2.0 |
| docling-parse 7.29.1 | 0,29% | 1,99% | 22,4 s | 889 MB | da | MIT |
| pdf-inspector 1.27.2 (Markdown) | 2,40% | 2,65% | 2,0 s | 40 MB | da | MIT |
| Unstructured 0.27.40 `hi_res`† | 3,36% | 3,76% | oko 19 min (sa tabelama) | 1.972 MB | **ne** | Apache-2.0 |
| playa-pdf 1.1.0 | 3,05% | 12,95% | 10,3 s | 41 MB | da, iz izvora | MIT |
| pdfminer.six 20260107 | 3,45% | 3,68% | 22,7 s | 47 MB | da | MIT |
| liteparse 2.26.0 | 3,61% | 5,30% | 2,9 s | 47 MB | da | Apache-2.0 |

\* Mjereno pod većim opterećenjem nego prvi red, zato je sporije iako radi manje posla.

† Naknadni test (24. 12. 2026), na Pythonu 3.13 i sa više procesorskih jezgara (`fast` 3, `hi_res` 5 po procesu), pa vremena nisu direktno uporediva. Za `hi_res` je sabrano vrijeme svih dokumenata.

Kako ovo čitati:

- **Dijakritici nisu problem.** Sedam provjerenih paketa našlo je na svih 148 stranica isti broj slova sa dijakriticima (7.004).
- Razlika od 0,01% do 0,04% nije važna. To je uglavnom razmak viška pored zareza ili na prelomu reda.
- Paketi sa oko 3% **ne griješe u slovima nego u redoslijedu**, i to u tabelama (osim playa-pdf, koji gubi i razmake). Na pravnom tekstu, gdje tabela nema, gotovo svi su bez greške.
- Riječi rastavljenih na slogove u uzorku nema. Problem su samo spojevi sa crticom na kraju reda, poput „ne-“ / „formalan“. `pypdfium2` na tom mjestu vraća specijalan znak umjesto crtice.
- Svi paketi za sken vraćaju praznu stranicu, bez greške. To je pouzdan znak da stranica treba OCR.

### Tabele

| Paket | Ručno provjerene ćelije | Dijelovi tabela bez greške (od 86) | Vrijeme | Napomena |
|---|---|---|---|---|
| **pdfplumber + filter pozadina** | **118/118** | **86** | uključeno gore | Preporuka |
| pymupdf-lite 2.3 + isti filter | 118/118 | 86 | oko 12 s sa tekstom | AGPL |
| pdfplumber, podrazumijevano | 118/118 | 84 | 16 s | Jednu tabelu ne nađe, jednu razbije |
| pymupdf-lite 2.3, podrazumijevano | 118/118 | 84 | 10 s | Iste dvije greške |
| Camelot 2.3.0 `lattice` | 118/118 | 83 | 49 s | Miješa redoslijed u nekim ćelijama |
| tabula-py 2.11.0 `lattice` | 118/118 | 81 | 11 s | Traži Javu; dio razlika su samo tri tačke umjesto „…“ |
| OpenDataLoader 2.7.0 | 117/118 | 81 | 67 s | Traži Javu; briše crticu na prelomu reda |
| pdf_oxide 0.3.79 | 108/118 | 86** | 0,7 s | **Podnožje upisuje u zaglavlje tabele** |
| PyMuPDF4LLM 2.3 (na Pythonu 3.14) | 106/118 | 68 | nije zabilježeno | Traži `onnxruntime` |
| Unstructured 0.27.40 `hi_res` | 89/118 | 16 od 83*** | oko 19 min | Izostavlja redove i ćelije, vidi ispod |
| pdf-inspector 1.27.2 | 78/118 | 30 | 1,5 s | |
| liteparse 2.26.0 | 71/118 | 19 | 1,9 s | |

\*\* Nije nezavisna potvrda: `pdf_oxide` čita iste oznake sa kojima se ovdje poredi. Kreuzberg u našem podešavanju nije vratio nijednu tabelu.

\*\*\* Računato samo na 83 dijela koji ispod zaglavlja imaju bar jedan red. Istim obračunom `pdfplumber` sa filterom ima 83/83 dijela i 1.385/1.385 ćelija, a Unstructured 1.096/1.385.

**Unstructured.** `fast` čita tekst dobro, ali tabele vraća kao običan tekst. `hi_res` nalazi gdje je tabela, ali njen sadržaj čita AI model sa slike: u uzorku je izostavio cijeli posljednji red jedne tabele i jednu brojčanu vrijednost u drugoj, bez upozorenja. Alat ne podržava Python 3.15. Pri prvom radu preuzima modele; bez mreže je `fast` vratio praznu listu, bez greške. Podrazumijevano šalje podatke o korišćenju, što se isključuje sa `DO_NOT_TRACK=true`.

**Dva nalaza koja se ne vide iz dokumentacije paketa:**

1. **Oznake strukture u ovim PDF-ovima nisu pouzdane.** Dokumenti jesu „označeni“ (imaju zapisano šta je naslov, a šta ćelija), ali su podnožja i ponovljena zaglavlja upisana u pogrešne ćelije. Zato predlažemo čitanje po položaju na stranici, a ne po oznakama.
2. **Obojene pozadine zbunjuju detekciju tabela.** Sivi okvir iza koda u ćeliji izgleda kao dodatna linija. Kad se zadrže samo tanke linije, greške nestaju.

### Naslovi, zaglavlja i podnožja

- Sva 21 naslova sa ručno provjerenih stranica pronađena su kao zaseban red, sa fontom i veličinom, u sva četiri provjerena paketa (pdfplumber, pymupdf-lite, pypdfium2, pdf_oxide).
- U dokumentaciji sa tabelama nivoi se razlikuju po veličini: 17, 13 i 11 tačaka, podebljano. Svih 126 podnaslova drugog nivoa poklopilo se sa oznakama.
- U pravnom tekstu naslov člana ima **istu veličinu** kao tekst. Prepoznaje se po podebljanom fontu i obliku „Član N“: 284 reda, svi podebljani.
- Podnožje je u svakom dokumentu uvijek na istoj visini i ispod ostalog teksta, pa se može izdvojiti po položaju.

## Python 3.15 i PyMuPDF

- `pip install pymupdf==2.3` ne uspijeva. Od verzije 2.0 paket obavezno povlači `onnxruntime`, a on nema gotov paket za Python 3.15.
- Bez zadate verzije `pip` **bez upozorenja** uzima stariju 1.28.2. Ona je u našem testu kvarila identifikatore sa donjom crtom u tabelama: `radni_nalog` postane `radni nalog _`. U 2.3 te greške nema.
- `pymupdf-lite` 2.3 se instalira i radi, ali nema PyMuPDF4LLM. Licenca je ista.
- `pdfplumber` radi na 3.15 u našem testu, ali njegov README navodi testiranje samo do 3.14.

## Licence

> Ovo nije pravni savjet. Prije komercijalne upotrebe treba pitati pravnika.

| Licenca | Praktično značenje | Paketi |
|---|---|---|
| MIT, BSD, Apache-2.0 | Zatvoren i komercijalan proizvod je dozvoljen; čuva se tekst licence | pdfplumber, pdfminer.six, pypdfium2, pypdf, pdf_oxide, Camelot |
| GPL | Obaveze nastaju kad se softver isporuči drugome, npr. kao Docker image | Poppler (ispod `pdftotext`) |
| **AGPL** | Obaveze mogu nastati i kad korisnici softver koriste samo preko mreže | PyMuPDF (sve varijante), PyMuPDF4LLM, borb |

**Šta AGPL znači za nas.** Sada, dok demo radi lokalno i repo je javan, rizik je mali. Ako proizvod postane zatvoren, Artifex (vlasnik PyMuPDF-a) traži ili objavljivanje izvornog koda aplikacije ili plaćenu licencu. U svom FAQ-u izričito navodi i slučaj kada se PDF-ovi samo čitaju za RAG. Tekst licence u članu 13 govori o *izmijenjenoj* verziji programa, pa je tumačenje Artifexa šire od tog člana. Tu razliku treba da procijeni pravnik. Cijena nije javna.

**Ispod pdfplumbera** su: pdfminer.six (MIT), pypdfium2 (BSD-3/Apache-2.0) sa Googleovim PDFiumom i njegovim bibliotekama, Pillow (MIT-CMU), cryptography (Apache-2.0 ili BSD-3), cffi (MIT-0), pycparser (BSD-3) i charset-normalizer (MIT). Uz isporuku proizvoda treba priložiti i njihove tekstove licenci.

## Prijedlog za tekst i tabele

Jedan paket, `pdfplumber==0.11.11`, za svaku stranicu:

1. Ako stranica nema teksta, šalje se na OCR.
2. Podnožje i zaglavlje se izdvajaju po položaju.
3. Za traženje tabela zadržavaju se samo tanke linije (uže od 2 tačke), bez obojenih pozadina.
4. Tabela se čita po ćelijama. Njen tekst se izbacuje iz običnog teksta, da se ne pojavi dvaput.
5. Ostatak se čita red po red, uz font i veličinu za prepoznavanje naslova.
6. Dijelovi se slažu odozgo nadolje, uz broj stranice.

Bez koraka 3 i 4 greška je 3,34%, a sa njima 0,01%.

`pypdfium2` stiže kao zavisnost pdfplumbera i može da napravi sliku stranice za OCR, pa za to ne treba novi paket.

**Alternative:**

| Opcija | Kada je izabrati | Cijena |
|---|---|---|
| `pymupdf-lite` 2.3 | Ako prihvatimo AGPL ili kupimo licencu | Ista tačnost, otprilike duplo brže; pravni rizik |
| `pypdfium2` za tekst + `pdfplumber` za tabele | Ako brzina postane problem | Dva izvora pozicija koja treba uskladiti; ova kombinacija nije testirana |
| `pdf_oxide` | Vrijedi pratiti | Vrlo brz, ali verzija je još 0.x, a kod nas upisuje podnožje u tabele |

**Teški alati** (samo iz dokumentacije, nisu pokretani):

| Alat | Licenca | Zašto nije prvi izbor ovdje |
|---|---|---|
| Docling | MIT | Testira se uz OCR |
| Marker | Kod Apache-2.0; modeli besplatni samo do 5 mil. USD prihoda ili finansiranja | PyTorch i modeli za tekst koji već imamo |
| MinerU | Sopstvena licenca sa uslovima i pragovima | Ne podržava Python 3.15 |

## Ograničenja i neprovjereno

- Ručno je provjereno 7 od 148 stranica. Pet dokumentacija potiče iz istog alata, pa su rezultati za tabele dokaz za **takve** tabele, a ne za sve PDF-ove.
- Filter pozadina je podešen na istim dokumentima na kojima je izmjeren. Na novim dokumentima treba ga ponovo provjeriti.
- Šira provjera tabela ne obuhvata tekst zaglavlja kolona, jer su oznake tu neispravne. Zaglavlja su provjerena samo na 8 ručnih tabela.
- Nisu testirani: tabele bez linija, spojene ćelije, tekst u više kolona, rotirane stranice, fusnote, zaštićeni i oštećeni PDF-ovi, ćirilica.
- Tabele na dvije stranice nijedan paket nije spojio. Zaglavlje se u 20 slučajeva ponavlja na sljedećoj stranici, što olakšava spajanje.
- borb nije mjeren, jer ima istu AGPL prepreku.
- Uticaj na kvalitet pretrage nije mjeren. To će pokazati `evaluate`.

## Pitanja za odluku

1. Da li prihvatamo `pdfplumber` umjesto PyMuPDF-a iz plana? Preporuka: da.
2. Kako se zapisuje tabela: Markdown ili „kolona: vrijednost“ za svaki red? Bira se uz chunking.
3. Da li se tabela sa dvije stranice spaja u jednu? Ako da, citat mora čuvati raspon stranica.

## Izvori

- PyMuPDF: [izmjene po verzijama](https://pymupdf.readthedocs.io/en/latest/changes.html), [FAQ o licenci](https://pymupdf.readthedocs.io/en/latest/faq/), [tekst licence](https://raw.githubusercontent.com/pymupdf/PyMuPDF/main/COPYING), [pymupdf-lite](https://pypi.org/project/pymupdf-lite/)
- [Artifex: licenciranje](https://artifex.com/licensing) i [AGPL-3.0, član 13](https://www.gnu.org/licenses/agpl-3.0.html)
- [onnxruntime: objavljeni fajlovi](https://pypi.org/project/onnxruntime/#files)
- pdfplumber: [README](https://github.com/jsvine/pdfplumber), [oznake strukture i njihova ograničenja](https://github.com/jsvine/pdfplumber/blob/stable/docs/structure.md), [izmjene](https://github.com/jsvine/pdfplumber/blob/stable/CHANGELOG.md)
- [pdfminer.six: licenca](https://raw.githubusercontent.com/pdfminer/pdfminer.six/master/LICENSE)
- [pypdfium2: README i licence](https://pypdfium2.readthedocs.io/en/stable/readme.html)
- [pdf_oxide](https://github.com/yfedoseev/pdf_oxide)
- [Marker](https://pypi.org/project/marker-pdf/), [MinerU: licenca](https://raw.githubusercontent.com/opendatalab/MinerU/master/LICENSE.md), [MinerU na PyPI-ju](https://pypi.org/project/mineru/), [Unstructured](https://pypi.org/project/unstructured/)
