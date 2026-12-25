# Istraživanje: OCR za skenirane dokumente

Datum: 23. 12. 2026. Status: **prijedlog, odluku donosi korisnik.** PDF-ovi koji već imaju tekst su posebna tema: [ISTRAZIVANJE_PDF.md](ISTRAZIVANJE_PDF.md).

## Kratka preporuka

**Za fazu 1 ostati na Tesseractu, uz dva dodatka:** ispravljanje rotacije stranice i čitanje tabela **ćeliju po ćeliju**.

- Na običnom tekstu griješi u oko 1 od 900 znakova, a nijedan dijakritik nije pogriješio.
- Kolone su se miješale jer je cijela tabela čitana odjednom. Kada se prvo nađu linije tabele, pa se svaka ćelija čita posebno, broj je bio uz pravi red u 32 od 32 slučaja.
- Radi na procesoru, instalira se u postojeći Python 3.15 kontejner i ima licencu Apache 2.0.
- Mana: čitanje po ćelijama je naš kod (u probi oko 60 linija) i radi samo za tabele sa **iscrtanim linijama**. Isproban je na jednom dokumentu.

**Ako to kasnije ne bude dovoljno:** PaddleOCR-VL 1.8 je najbolji lokalni kandidat za složenije tabele sa čistom licencom, ali griješi u dijakriticima. Surya 2.5 je na uspravnim stranicama bila najtačnija, ali joj je licenca problem za komercijalan proizvod.

## Tri vrste alata

Lako ih je vidjeti kao jednu listu, a rade različite poslove:

| Vrsta | Šta radi | Primjeri |
|---|---|---|
| **1. OCR engine** | Slika → tekst. Zna slova, uglavnom ne zna šta je tabela | Tesseract, PaddleOCR, RapidOCR, EasyOCR, docTR |
| **2. Alat za cijeli dokument** | Nalazi naslove, pasuse i tabele, a za slova **poziva neki OCR engine** | Docling, Marker, MinerU, PP-StructureV3, Unstructured |
| **3. Čitač PDF-a** | Vadi tekst koji već postoji u fajlu. **Nije OCR** i na skenu vraća prazno | pdfplumber, pypdfium2, pypdf, PyMuPDF |

Postoji i četvrta, novija grupa: **vision-language modeli** (VLM). Jedan model gleda sliku i *piše* tekst zajedno sa tabelama (PaddleOCR-VL, Surya 2, Claude). Dobro razumiju raspored, ali pišu ono što im djeluje vjerovatno, pa mogu neprimjetno promijeniti original.

Zato pitanje „Docling ili Tesseract?“ nije pravi izbor: Docling može da koristi Tesseract u sebi.

## Kako je testirano

- **Uzorak:** 4 stranice običnog teksta iz 4 različita skena (A–D) i 2 stranice iz „skena sa tabelom“, gdje su tabele zarotirane za 90°.
- **Referenca:** svih 6 stranica je ručno prepisano sa slika, prije gledanja izlaza alata: oko 10.800 znakova i 1.538 riječi. Na običnom tekstu ima 188 slova sa dijakriticima, a tabele imaju 23 popunjene ćelije.
- **Šira provjera tabela:** na svih 18 stranica sa tabelom ručno su pročitana 32 para „naziv → broj u zadnjoj koloni“. Provjerava se da li je broj ostao u pravom redu.
- **Ulaz:** isti PNG, 300 dpi. Tabele su probane i zarotirane i prethodno ispravljene.
- **Mašina:** Docker, RTX 4060 Laptop 8 GB. Istovremeno su radili i drugi poslovi, pa su **vremena okvirna**. Učitavanje modela nije uračunato.

**CER** je udio pogrešnih znakova, a **WER** udio pogrešnih riječi. Manje je bolje.

## Rezultati

### Običan tekst (4 stranice)

| Alat | CER | WER | Pogrešni dijakritici | s/str. | Uređaj |
|---|---|---|---|---|---|
| Surya 2.5 (llama.cpp) | 0,00% | 0,00% | 0/188 | 8,4 | GPU |
| Indra OCR 1.3.1 | 0,00% | 0,00% | 0/188 | 1,6 | CPU |
| Indra Tiny | 0,04% | 0,28% | 2/188 | 1,0 | CPU |
| PaddleOCR 3.8 (PP-OCRv6 medium) | 0,07% | 0,57% | 0/188 | 1,6 | GPU |
| RapidOCR 3.10.1 (podrazumijevani model) | 0,08% | 0,76% | 0/188 | 3,2 | CPU |
| **Tesseract 5.5 `srp_latn`, model „best“** | **0,08%** | **0,76%** | **0/188** | **2,3** | **CPU** |
| Tesseract 5.5 `srp_latn`, model iz Debiana | 0,11% | 0,95% | 0/188 | 2,7 | CPU |
| Docling 2.159 + Tesseract | 0,10% | 0,76% | 0/188 | 5,0 | GPU |
| PP-StructureV3 (PP-OCRv6) | 0,26% | 2,55% | 0/188 | 1,5 | GPU |
| Docling 2.159 + RapidOCR | 0,33% | 1,04% | 0/188 | 3,2 | GPU |
| PP-StructureV3 (podešen na srpski: PP-OCRv5) | 0,43% | 3,78% | 8/188 | 3,4 | GPU |
| PaddleOCR-VL 1.8 (llama.cpp) | 0,47% | 2,65% | **17/188** | 3,5 | GPU |
| EasyOCR 1.7.2 | 1,59% | 8,03% | 0/188 | 4,4 | GPU |
| docTR 1.2 (podrazumijevani model) | 2,98% | 19,57% | **188/188** | 0,6 | GPU |
| Docling 2.159 + EasyOCR | 10,31% | 14,65% | 5/188 | 6,0 | GPU |

Kako ovo čitati:

- **Prvih osam je praktično jednako dobro.** Na ovako malom uzorku razlika od 0,1% je nekoliko znakova.
- Tipične greške su sitne, npr. (izmišljeni primjeri) `rad i odmor` → `radi odmor` ili `Plan` → `Pian`. PaddleOCR-VL redovno mijenja `šć` u `šč` i ponekad `ž` u `z`.
- docTR sa podrazumijevanim modelom ne poznaje č, ć, š, ž i đ, pa otpada.
- EasyOCR miješa nulu, slovo O i jedinicu, što je loše za iznose i datume. Sâm je na stranicama teksta sačuvao cijele brojeve, ali je dodavao nepostojeće nule; unutar Doclinga je na jednoj stranici pogriješio više brojeva.
- Docling je sa RapidOCR-om u oba testa po jedan red teksta stavio na pogrešno mjesto. Slova su bila tačna, ali ne i redoslijed.

### Tabele

„Ćelije“ su popunjene ćelije sa najmanje 90% tačnim tekstom u pravom redu i koloni.

| Alat | Ćelije, zarotirana stranica | Ćelije, ispravljena stranica | Broj uz pravi red (18 str.) | s/str. |
|---|---|---|---|---|
| **Tesseract po ćelijama (naša proba)** | **22/23** | **22/23** | **32/32** | 3,9 |
| PaddleOCR-VL 1.8 | **23/23** | **23/23** | **32/32** | 3,9 |
| Surya 2.5 | 6/23 | **23/23** | **32/32** | 8,1 |
| Docling + RapidOCR | 2/23 | **23/23** | 27/32 | 4,0 |
| Docling + EasyOCR | 0/23 | 20/23 | nije mjereno | 4,8 |
| Docling + Tesseract | 2/23 | 18/23 | nije mjereno | 4,6 |
| PP-StructureV3 (PP-OCRv6) | 16/23 | 16/23 | 12/32 | 1,5 |
| Indra OCR | 6/23 | 6/23 | 0/32 | 3,0 |
| Tesseract, cijela stranica | 0/23 | 0/23 | – | 2,6 |

Treća kolona je na prethodno ispravljenim stranicama. Šta smo naučili:

- **Rotacija se rješava prije svega ostalog.** Docling i Surya na zarotiranoj stranici griješe, a na ispravljenoj ne. Tesseractova provjera orijentacije (OSD) tačno je odredila svih 77 skeniranih stranica.
- **Dobar tekst ne znači dobru tabelu.** Indra pročita 99% riječi iz tabele, a brojeve ne veže za pravi red.
- **Mali uzorak zna da prevari.** Docling je imao 23/23 na dvije stranice, a na svih 18 u 5 slučajeva broj nije ostao u svojoj koloni.
- **Tesseract na cijeloj tabeli gubi usamljene cifre.** Brojevi iz zadnje kolone su jednostavno nestali. Po ćelijama ih je našao sve.
- **VLM „ispravlja“ original.** Surya je pogrešno otkucane riječi u izvoru zamijenila ispravnim, a na jednoj zarotiranoj stranici je bez upozorenja preskočila dio teksta. Za citate je to rizik.

### Memorija

| Alat | RAM | Video-memorija |
|---|---|---|
| Tesseract | oko 0,2 GB | – |
| Indra / RapidOCR | 0,65 / 0,7 GB | – |
| Docling + RapidOCR | 2,5–3 GB | 0,8 GB; radi i bez GPU-a (3,8 s/str. teksta) |
| PaddleOCR (PP-OCRv6 medium) | 2,2 GB | 4,9 GB |
| Surya / PaddleOCR-VL kroz llama.cpp | nije tačno mjereno | okvirno 2–3 GB |

Surya bez GPU-a radi, ali joj treba oko 55 s po stranici.

## Licence i Python 3.15

| Alat | Kod | Težine modela | Zatvoren proizvod | Python 3.15 |
|---|---|---|---|---|
| Tesseract | Apache 2.0 | Apache 2.0 | da | **da** |
| PaddleOCR, PaddleOCR-VL | Apache 2.0 | Apache 2.0 | da | ne |
| RapidOCR | Apache 2.0 | Apache 2.0 | da | ne |
| Docling | MIT | Apache 2.0 / CDLA-Permissive | da | ne |
| Indra Tiny | Apache 2.0 | Apache 2.0 | da | ne |
| **Surya, Marker, Indra (puni model)** | Apache 2.0 | **OpenRAIL-M, izmijenjena** | **uslovno** | Surya klijent da, model je poseban servis |
| MinerU | Apache 2.0 + dodatni uslovi | zavisi od modela | da, uz navođenje; plaća se iznad 20 mil. USD mjesečno | ne |
| EasyOCR, docTR | Apache 2.0 | nije provjereno | – | ne |

- **Surya:** [licenca](https://huggingface.co/datalab-to/surya-ocr-2.5/raw/main/LICENSE) ne dozvoljava poslovnu upotrebu firmama sa više od 5 mil. USD godišnjeg prihoda ili prikupljenog kapitala, ni firmama čiji proizvod konkuriše Datalabovom. Tačka 8 traži da se ista licenca primijeni i na **izlaz** modela. Prije upotrebe u proizvodu treba pravni savjet ili plaćena licenca.
- **Python 3.15:** „ne“ znači da instalacija iz gotovih paketa danas ne uspijeva. Najčešći razlog je `onnxruntime`, koji [nema paket za 3.15](https://pypi.org/project/onnxruntime/#files). Takav alat bi radio kao **odvojen kontejner**; za Docling postoji [zvanični](https://github.com/docling-project/docling-serve) (CPU verzija oko 4,4 GB).

## Naknadno poređenje modela

Datum: 24. 12. 2026. Tesseract 5.5.0, 300 dpi: 59 digitalnih stranica pravnog teksta, gdje je tačan tekst poznat, i 75 latiničnih stranica skenova.

| | Debian | „best“ |
|---|---|---|
| „i“ pročitano kao „ı“ u pravnom tekstu (od 9.354) | 616 | 591 |
| Isto na skenovima | 3 | 3 |
| CER pravnog teksta | 0,69% | 0,68% |
| CER kad se „ı“ zamijeni sa „i“ | 0,29% | 0,30% |
| Vrijeme po skeniranoj stranici, 10 uporedo | 3,5 s | 5,1 s |

- **„best“ ne rješava grešku sa slovom „i“.** Razlike među modelima su u granicama šuma, pa prethodna preporuka modela „best“ (na osnovu 4 stranice) više ne važi.
- **Zabrana znaka „ı“ u Tesseractu nije dobra:** u oko četvrtini slučajeva cijela riječ nestane, a dio postane „1“ ili „I“.
- Oba modela u pravnom tekstu oko 290 puta čitaju „j“ kao „J“. Na skenovima to nije nađeno.
- Skenovi nemaju tačan tekst za poređenje, pa se greška koju prave oba modela ne vidi.

## Naknadna proba: polja skeniranih tabela

Datum: 25. 12. 2026. Python 3.14, OpenCV 5.1.0, Tesseract 5.5.0, 300 dpi. Polja se nalaze po iscrtanim linijama, bez AI modela, a Tesseract čita svako polje posebno. Isprobano na svih 108 skeniranih stranica iz `source/`; tabele su na 18, a u njima su 32 para „naziv → broj“.

| Čime se nalaze polja | Broj uz pravi red |
|---|---|
| `Pillow` + `pdfplumber` | 27/32; drugo podešavanje 23/32 |
| **OpenCV** | **32/32** |

- **Nađene su sve 18 stranica sa tabelom**, sa svih 5 kolona, uključujući prazne kolone i tabelu sa jednim redom.
- **Jedna lažna tabela:** pečat. Rješava je uslov da je tabela široka bar trećinu stranice.
- **`--psm 6` je presudan.** Podrazumijevani režim Tesseracta izgubi sve usamljene cifre.
- U praznim poljima Tesseract ponekad vidi „|“, pa se takva polja ne šalju na OCR.
- Vrijeme po stranici je približno isto kao za čitanje cijele stranice, a OpenCV i NumPy zauzimaju oko 240 MB.
- **Slabosti na izmišljenim tabelama:** prekidi linija od 8 piksela znače da tabela nije nađena, a kod prekida od 4 piksela, linija od 6 piksela i debljih i nagiba od 0,7° ili više dio polja je pogrešan. Dodatno podešavanje je pogoršalo rezultat i na stvarnim stranicama dalo dvije lažne tabele, pa je odbačeno.
- Sve tabele su iz jednog dokumenta. Tekst u poljima je poređen samo sa čitanjem cijele stranice, ne sa ručnim prepisom.

## Ostale opcije (nisu testirane)

### Lokalne

| Alat | Vrsta | Licenca | Napomena |
|---|---|---|---|
| Marker 2.2 | cijeli dokument | OpenRAIL-M težine | Iznutra koristi Suryu i Indru, pa važi ista licenca |
| MinerU 4.4 | cijeli dokument | vidi gore | Traži Python ispod 3.15 |
| Unstructured 0.27 | cijeli dokument | Apache 2.0 | Traži Python ispod 3.15 |
| olmOCR 2 | VLM, 8,3 mlrd. parametara | Apache 2.0 | Prevelik za našu karticu bez kvantizacije; kartica modela navodi samo engleski |
| dots.ocr | VLM | MIT | Višejezičan; srpski nije potvrđen |
| DeepSeek-OCR 2 | VLM, 3,4 mlrd. | Apache 2.0 | Srpski nije potvrđen |
| GLM-OCR | VLM, 1,3 mlrd. | MIT | Navodi 8 jezika |
| LightOnOCR 3 | VLM, 4,5 mlrd. | Apache 2.0 | Srpski nije potvrđen |
| Qwen3.5 (4B, 9B) | opšti VLM | Apache 2.0 | Nije specijalizovan za OCR |
| Pleias-OCR | mali OCR, CPU | MIT | Izašao u decembru 2026, vrijedi pratiti |

### Cloud (samo podaci iz dokumentacije)

Cijene su u USD za 1.000 stranica, bez besplatnih kvota i popusta.

| Servis | Srpska latinica | Običan tekst | Sa tabelama |
|---|---|---|---|
| Azure Document Intelligence | **navedena** | 1,50 | 10 |
| AWS Textract | **navedena**, za štampan tekst | 1,50 | 15 |
| Google Document AI | navedena samo ćirilica; hrvatski jeste | 1,50 | 10 (Layout Parser) |
| Mistral OCR 4.1 | nije navedeno | 4 | nije posebno navedeno |
| Claude (Sonnet 5.6) | nema posebne liste za OCR | oko 20–25, **naša procjena** | isto |

Procjena za Claude: stranica najviše 4.784 tokena ulaza (2 USD za milion) i 1.000–1.500 tokena izlaza (10 USD za milion). Anthropic navodi da Claude može pogriješiti ili izmisliti sadržaj kod zarotiranih slika i ne preporučuje ga za zadatke koji traže savršenu preciznost.

Naših 77 stranica bi kod svakog servisa koštalo oko 2 USD ili manje. **Cijena zato nije kriterijum**, nego tačnost, privatnost i zavisnost od mreže.

## Prijedlog za naš slučaj

Primjer kako bi izgledala obrada jedne skenirane stranice:

1. **Orijentacija:** Tesseract OSD odredi ugao, stranica se okrene.
2. **Ima li tabele?** Traže se duge horizontalne i vertikalne linije.
3. **Nema tabele:** cijela stranica ide u Tesseract.
4. **Ima tabele:** slika se isiječe na ćelije, svaka se čita posebno, a red i kolona se pamte.

Zašto ne odmah jači alat: uvodi poseban kontejner, više memorije i novu zavisnost, a na našim skenovima nije pokazao korist koja to opravdava.

| Kada promijeniti izbor | Prelazak na |
|---|---|
| Pojave se skenirane tabele bez linija ili sa spojenim ćelijama | PaddleOCR-VL 1.8, uz provjeru dijakritika |
| Treba jedan alat za PDF, Word i Excel | Docling + RapidOCR u posebnom kontejneru, **nikako sa EasyOCR-om** |
| Loši skenovi ili rukopis | Uporediti Azure i Surya 2.5 (uz riješenu licencu) |
| `onnxruntime` dobije paket za Python 3.15 | Ponovo pogledati Indra Tiny i RapidOCR |

### Pitanja za odluku

1. **Engine za fazu 1:** Tesseract (preporuka) ili poseban servis sa PaddleOCR-VL?
2. **Tabele:** prihvatamo li mali sopstveni kod za čitanje po ćelijama? Bez njega se u skenu sa tabelom gubi veza između naziva i broja.
3. **Model za Tesseract:** izabran je onaj iz Debiana, vidi [naknadno poređenje](#naknadno-poređenje-modela).
4. **Zapis tabele za RAG** (red po red, Markdown ili nešto treće) je posebna odluka i ovdje nije mjeren.

## Ograničenja i neprovjereno

- Uzorak je mali i skenovi su čisti. Rezultati ne važe za fotografije, blijede kopije, rukopis ni ćirilicu.
- Pečati i potpisi nisu mjereni.
- Sve skenirane tabele su iz jednog dokumenta. Kod za ćelije je pravljen gledajući baš te stranice, pa je njegov rezultat optimističan.
- Referencu je prepisao jedan ispitivač (AI model). Na 4 stranice teksta su dva alata nezavisno dala identičan tekst, što je dobra potvrda; za tabele takve potvrde nema.
- Surya i PaddleOCR-VL su pokrenuti kroz llama.cpp, ne kroz vLLM. PaddleOCR-VL kroz Paddle nije završio ni prvu stranicu za nekoliko minuta vjerovatno jer je popunio video-memoriju.
- PaddleOCR nije radio na CPU-u (greška u biblioteci `paddlepaddle` 3.3.1). Isti tip modela na CPU-u je izmjeren kroz RapidOCR.
- Docling sa većim RapidOCR modelom na CPU-u je prekinut jer je trošio preko minut po stranici.
- Nije mjereno koliko OCR greške stvarno utiču na pretragu. To će pokazati evaluacija.
- Licence su pročitane, ali ovo nije pravni savjet.

## Izvori

Pregledano 23. 12. 2026.

- Tesseract: [kod](https://github.com/tesseract-ocr/tesseract), [modeli „best“](https://github.com/tesseract-ocr/tessdata_best)
- PaddleOCR: [README](https://github.com/PaddlePaddle/PaddleOCR), [PP-OCRv6](https://github.com/PaddlePaddle/PaddleOCR/blob/main/docs/version3.x/algorithm/PP-OCRv6/PP-OCRv6.en.md), [PaddleOCR-VL 1.8](https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.8)
- RapidOCR: [README](https://github.com/RapidAI/RapidOCR)
- Docling: [modeli i OCR engine-i](https://docling-project.github.io/docling/usage/model_catalog/), [docling-serve](https://github.com/docling-project/docling-serve)
- Datalab: [Surya](https://github.com/datalab-to/surya), [Marker](https://github.com/datalab-to/marker), [Indra OCR](https://huggingface.co/datalab-to/indra-ocr), [Indra Tiny](https://huggingface.co/datalab-to/indra-tiny)
- MinerU: [licenca](https://github.com/opendatalab/MinerU/blob/master/LICENSE.md)
- VLM modeli: [olmOCR 2](https://huggingface.co/allenai/olmOCR-2-7B-1025), [dots.ocr](https://huggingface.co/dots-studio/dots.ocr), [DeepSeek-OCR 2](https://huggingface.co/deepseek-ai/DeepSeek-OCR-2), [GLM-OCR](https://huggingface.co/zai-org/GLM-OCR), [LightOnOCR 3](https://huggingface.co/lightonai/LightOnOCR-3-4B), [Pleias-OCR](https://huggingface.co/PleIAs/Pleias-OCR)
- Azure: [jezici](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/language-support/ocr?view=doc-intel-4.0.0), cijene iz [javnog API-ja cijena](https://prices.azure.com/api/retail/prices) za region West Europe
- AWS Textract: [jezici](https://aws.amazon.com/textract/faqs/), [cijene](https://aws.amazon.com/textract/pricing/) za region US West (Oregon)
- Google Document AI: [jezici](https://docs.cloud.google.com/document-ai/docs/languages), [cijene](https://cloud.google.com/document-ai/pricing)
- Mistral OCR: [model i cijena](https://docs.mistral.ai/models/model-cards/ocr-4-1)
- Claude: [vision](https://platform.claude.com/docs/en/build-with-claude/vision), [cijene](https://platform.claude.com/docs/en/about-claude/pricing)
