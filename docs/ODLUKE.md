# Donesene odluke

Ovdje su sve odluke o tome kako se sistem ponaša i čime se pravi. Upisuju se tek kad ih korisnik potvrdi. Ono što još čeka odgovor je u [planu faze](FAZA_1.md#odluke-koje-čekaju-potvrdu), a mjerenja i alternative su u istraživanjima.

Kad se odluka promijeni, ovdje se mijenja tekst i datum, a u razlogu se navodi šta je važilo ranije.

## Opšte

| Odluka | Razlog | Datum |
|---|---|---|
| **Sadržaj smije u cloud** za LLM, embeddings i OCR, uključujući cijele dokumente | Privatnost se uvodi kasnije, a lokalni LLM ostaje u fazi 4. Ovo samo po sebi ne mijenja izabrane alate | 23. 12. 2026. |
| **Zamjenjivi alati idu iza našeg interfejsa**: čitanje PDF-a, OCR, embeddings, LLM | Zamjena je novi adapter i promjena konfiguracije. Ostatak koda ne uvozi biblioteku direktno. Drugi adapter se ne piše unaprijed | 24. 12. 2026. |
| **Env varijable čita `django-environ`** | Poznata biblioteka umjesto sopstvenih funkcija, sa podrškom za brojeve, liste i adrese baza. Prazna obavezna vrijednost se više ne prijavljuje pri pokretanju, a neispravan broj daje grešku bez imena varijable | 24. 12. 2026. |
| **Python 3.14 u kontejneru**, umjesto 3.15 | `onnxruntime`, koji traži većina alata za OCR i raspored stranice, još nema paket za 3.15. Na noviju verziju se prelazi kad je podrže biblioteke koje koristimo | 25. 12. 2026. |

## Dokumenti i korpus

| Odluka | Razlog | Datum |
|---|---|---|
| **Početni korpus ima 11 dokumenata**, bez ćiriličnih dokumenata i starih verzija | Vraćaju se u fazi 4, uz transliteraciju i prikaz razilaženja izvora | 23. 12. 2026. |
| **Verzije dokumenta su redni brojevi: 1, 2, 3...** | Broj se može dodijeliti sam. Major.minor traži da neko procijeni koliko je izmjena velika | 24. 12. 2026. |

## Čitanje PDF-a

| Odluka | Razlog | Datum |
|---|---|---|
| **`pdfplumber` za početak** | Tačan kao PyMuPDF, a MIT licenca ne ograničava zatvoren proizvod. [Istraživanje](ISTRAZIVANJE_PDF.md) | 24. 12. 2026. |
| **O OCR-u se odlučuje za svaku stranicu posebno**: ispod 50 znakova, bez razmaka, ide na OCR | Prag štiti od skena sa digitalno dodatim brojem strane. Na korpusu daje isto što i „nema nijednog znaka“. [Istraživanje](ISTRAZIVANJE_OCR_DETEKCIJA.md) | 24. 12. 2026. |
| **Sumnjiva stranica se učitava i prijavljuje**: bar 3% znakova je neispravno ili OCR nije vratio ništa | Automatski OCR bi pogodio i ispravne stranice | 24. 12. 2026. |
| **Provjera velikih slika je pomjerena u [fazu 2](PLAN.md#faze)**: upozorenje kad slike pokrivaju bar 50% stranice, jer to može biti sken sa pogrešno prepoznatim skrivenim tekstom | U početnom korpusu nema nijedne takve stranice od 256, a rizik dolazi sa uploadom. Kod je bio napisan i testiran, pa se može preuzeti iz commita `856e25a`. [Istraživanje](ISTRAZIVANJE_OCR_DETEKCIJA.md) | 24. 12. 2026. |
| **Tabele se čitaju ćeliju po ćeliju**, a njihov tekst se ne ponavlja u običnom tekstu | Čitanje red po red miješa tekst susjednih ćelija | 24. 12. 2026. |
| **Tabela preko dvije stranice ostaje u dva dijela** | Stranica u citatu ostaje tačna. Vidi napomenu ispod | 24. 12. 2026. |
| **Uklanja se red koji se ponavlja na istoj visini na bar pola stranica**, a brojevi se pri poređenju zanemaruju. Računaju se samo stranice sa tekstom, a red mora biti na najmanje 3 | Zaglavlja i podnožja bi ušla u mnoge chunkove. Prag od pola stranica čuva naslove članova, koji se na istoj visini javljaju na 27% stranica zakona | 24. 12. 2026. |
| **Izostavlja se stranica sadržaja: bar pola njenih redova ponavlja se na kasnijim stranicama**, a redova je najmanje 5. Pri poređenju se zanemaruju numeracija, tačkice i broj stranice | Pominje sve teme, a ne sadrži nijedan odgovor. Pravilo ne zavisi od riječi „Sadržaj“, jezika ni linkova. Na korpusu se na stranicama sadržaja ponavlja 83–93% redova, a na ostalima najviše 28% | 24. 12. 2026. |
| **Red se računa kao dio sadržaja i kad samo počinje nekim kasnijim redom** od bar 8 znakova. Ranije je morao biti isti | OCR tačkice između naslova i broja stranice čita kao slova. Na dvije skenirane stranice sadržaja udio je porastao sa 0% i 20% na 80%, a na ostalim stranicama sa bar 5 redova je najviše 37% | 24. 12. 2026. |

**Napomena o zaglavlju tabele.** Bilo je dogovoreno i da se zaglavlje kolona prepiše na nastavak tabele kad nedostaje. Pregled je pokazao da takvog slučaja u digitalnim dokumentima nema: od 22 para, 20 ima ponovljeno zaglavlje, a u 2 na sljedećoj stranici počinje druga tabela. Prepisivanje bi tim dvjema dalo pogrešne nazive kolona, pa se ne uvodi. Pitanje se vraća kod skeniranih tabela, gdje nastavak ne ponavlja naziv reda.

## OCR

| Odluka | Razlog | Datum |
|---|---|---|
| **Tesseract**, iza našeg interfejsa | Na običnom tekstu griješi u oko 0,1% znakova, radi na procesoru u postojećem kontejneru i ima licencu Apache 2.0. [Istraživanje](ISTRAZIVANJE_OCR.md) | 24. 12. 2026. |
| **Ugao stranice se otkriva i ispravlja prije OCR-a**, na svakoj stranici koja ide na OCR | Zarotirane tabele se inače ne mogu pročitati. Tesseractova provjera je tačno odredila ugao na svih 77 skeniranih stranica | 24. 12. 2026. |
| **Ćirilica se za sada ne podržava**; OCR koristi samo model za srpsku latinicu | U korpusu su samo dvije takve stranice, sa primjerima oznaka i bez pravila. Njihov ćirilični tekst će biti pogrešno pročitan. Ćirilica dolazi u fazi 4 | 24. 12. 2026. |
| **Model `srp_latn` iz Debiana** | Tačnost je ista kao kod modela „best“, a oko 1,5 puta je brži i instalira se uz Tesseract. [Poređenje](ISTRAZIVANJE_OCR.md#naknadno-poređenje-modela) | 24. 12. 2026. |
| **Ako čitanje jedne stranice ne uspije, cijeli dokument je neuspio**, a greška navodi broj stranice | Inače bi dokument bio u pretrazi bez te stranice, a to niko ne bi primijetio | 24. 12. 2026. |
| **Slika stranice se pravi na 300 dpi**; mijenja se varijablom `OCR_DPI` | Sva mjerenja OCR-a su rađena na 300 dpi. Promjena znači ponovnu obradu skenova | 24. 12. 2026. |
| **OCR za sada čita samo jedan jezik**; više jezika dolazi kad se bude radila višejezičnost | Svi skenovi u fazi 1 su na srpskom. Prijedlog za kasnije: jezik se upisuje uz dokument, a srpska latinica je podrazumijevana. Tada i ispravljanje „ı“ mora zavisiti od jezika, jer bi na turskom kvarilo tekst | 24. 12. 2026. |
| **„ı“ se ispravlja u „i“ samo kad to pokazuje ostatak riječi**, i samo u tekstu iz OCR-a. Pravila su ispod | Tesseract često pogrešno pročita „i“, a slijepa zamjena bi mogla promijeniti broj ili strano ime. Na 59 stranica zakona ispravljeno je 787 slova, od toga je 786 riječi potpuno tačno, a 2 slova su ostavljena | 24. 12. 2026. |
| **Cifra „1“ se ne ispravlja u „i“** | Pogrešan broj člana, roka ili iznosa je gori od pogrešnog slova | 24. 12. 2026. |
| **Čuva se ispravljeni tekst, a ne i sirovi tekst iz OCR-a** | Original je PDF, a sirovi tekst se iz njega može ponovo dobiti | 24. 12. 2026. |
| **Keš za OCR se za sada ne pravi**; ponovo se razmatra u fazi 4 | Štedi samo vrijeme, a uvodi rizik da se koristi zastario tekst. OCR 77 stranica traje nekoliko minuta. Ranije se uvodi samo ako čekanje počne da smeta pri podešavanju chunkinga | 24. 12. 2026. |
| **Skenirane tabele se čitaju već u fazi 1: OpenCV nalazi polja po iscrtanim linijama, a Tesseract čita svako polje posebno** (`--psm 6`). Ranije je bilo dogovoreno da se u fazi 1 čitaju kao običan tekst | Kao običan tekst neki brojevi nestanu ili nisu uz pravi red, a bar 2 od 23 razvojna pitanja zavise od tih tabela. U probi su nađene sve 18 stranica sa tabelom i 32 od 32 broja uz pravi red. Izbor se ponovo provjerava u fazi 2, jer je kod osjetljiv na prekinute linije i nagnute skenove. [Istraživanje](ISTRAZIVANJE_OCR.md#naknadna-proba-polja-skeniranih-tabela) | 25. 12. 2026. |

**Pravila za „ı“**, redom:

1. Uz cifru (`2ı`, `1.ı`): ostaje.
2. Riječ sa slovima kojih nema u srpskom (`Yıldız`): ostaje.
3. Ostala slova su mala, osim možda prvog (`ılı`, `Članovı`): postaje „i“.
4. Ostala slova su velika, bar dva (`ČLANOVı`): postaje „I“.
5. Stoji samo, a u redu ima drugih riječi (`prava ı obaveze`): postaje „i“.
6. Sve ostalo: ostaje.

Broje se i ispravljena i ostavljena slova. Strano ime od slova koja postoje i u srpskom (`Altın`) biće pogrešno ispravljeno.

## Embeddings

| Odluka | Razlog | Datum |
|---|---|---|
| **Lokalni BGE-M3 preko Ollame** | Potvrđeno i poslije revizije istraživanja za srpski i engleski. Poređenje više modela preko OpenRoutera, sa Qwen3-Embedding-8B kao glavnim kandidatom, ostaje za [fazu 6](PLAN.md#faze). [Istraživanje](ISTRAZIVANJE_EMBEDDING.md) | 23. 12. 2026. |
| **Na TEI se prelazi ako se kod nas pojave `NaN` greške ili promjena vektora poslije 512 tokena**, a novija Ollama to ne riješi | Istraživanje preporučuje TEI zbog tih prijavljenih problema | 23. 12. 2026. |

## Evaluacija

| Odluka | Razlog | Datum |
|---|---|---|
| **35 pitanja, nacrt prije koraka 2** | Pitanja ne zavise od chunkinga ni modela. Važe tek kad ih korisnik potvrdi | 24. 12. 2026. |
