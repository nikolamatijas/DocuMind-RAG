# Faza 1 – RAG demo

Dio [glavnog plana](PLAN.md).

## Cilj

Učitati 11 odabranih PDF-ova iz `source/`, postaviti pitanje preko jednog endpointa i dobiti odgovor sa citatima. Kvalitet se mjeri, ne procjenjuje se od oka.

**Van obima:** upload, login, React, Celery, Redis, streaming, istorija razgovora, prava pristupa, lokalni LLM, ostali formati, ćirilica i razilaženje izvora. Demo zato radi samo lokalno.

## Napredak

Stanje: 25. 12. 2026. Tabela se ažurira u istoj izmjeni kojom se korak završi.

| Korak | Status |
|---|---|
| 1. Inicijalizacija | završeno |
| 2.1 Tekst po stranici, pravilo za OCR, upozorenja | završeno |
| 2.2 Digitalne tabele, zaglavlja i podnožja, sadržaj | završeno |
| 2.3 OCR, rotacija, slovo „ı“, spajanje sa digitalnim tekstom | završeno |
| 2.4 Dvije preostale stranice sadržaja | završeno |
| 2.5 [Tabele u skenovima](ODLUKE.md#ocr) | u toku |
| 2.6 Zajednički pregled po 2 stranice iz svakog skena | nije počelo |
| 3. Chunking i učitavanje | nije počelo |
| 4. Evaluacioni skup i prvo mjerenje | nacrt od 35 pitanja postoji, čeka pregled korisnika |
| 5. Hybrid pretraga | nije počelo |
| 6. Odgovor i endpoint | nije počelo |
| 7. Zatvaranje faze | nije počelo |

## Kriterijumi za kraj faze

1. Recall@5 ≥ 80% na pitanjima koja imaju odgovor.
2. Na svim pitanjima bez odgovora sistem kaže da nema dovoljno podataka.
3. Ponovljeno učitavanje ne pravi duplikate.
4. Citat pokazuje tačan dokument i stranicu.

**Recall@5** je udio očekivanih izvora (dokument + stranica) koji se nalaze među prvih 5 chunkova. Prag se po potrebi koriguje samo jednom, poslije prvog mjerenja.

## Šta je pokazao pregled korpusa

| Grupa | Dokumenti | Stranica | Stanje |
|---|---|---|---|
| Funkcionalna dokumentacija softvera | 5 | 89 | Čist tekst, numerisani naslovi, dosta tabela |
| Zakon (javni propis) | 1 | 59 | Čist tekst, struktura po članovima |
| Interni pravilnici | 5 | 77 | **Skenovi bez teksta**, latinica |

Ukupno 11 dokumenata i 225 stranica.

**Izostavljeno za početak** (fajlovi ostaju u `source/`, ali se ne učitavaju):

| Dokument | Razlog |
|---|---|
| Interni pravilnik A, starija verzija | Ćirilica i stara verzija |
| Interni pravilnik A, novija verzija | Ćirilica |
| Interni pravilnik B, starija verzija | Stara verzija; koristi se novija |

Posljedice po plan:

- **OCR je obavezan.** Bez njega 5 od 11 dokumenata ne postoji za pretragu. Pregledani skenovi su čisti i čitljivi.
- **Transliteracija nije potrebna u fazi 1.** Odabrani dokumenti su na latinici, osim dvije stranice sa primjerima u jednom skenu.
- **Pravopis varira.** U jednom dokumentu se javlja „odredjivanje“ umjesto „određivanje“, pa se `đ` i `dj` moraju svoditi na isto.
- **Jedan sken ima rotirane tabele.** To je najteži dokument za OCR.
- **Razilaženje izvora se ne testira u fazi 1**, jer su stare verzije izostavljene.
- **Datum iz PDF-a nije pouzdan.** Kod jednog dokumenta datum fajla je deset godina noviji od sadržaja. Datumi se zato unose ručno.

## Tok

```text
source/*.pdf
  → tekst po stranici (pdfplumber; ako stranici treba OCR → OCR)
  → čišćenje → chunking → embeddings → PostgreSQL

pitanje
  → normalizacija → semantic + keyword → RRF → top 5–8 chunkova
  → LLM → odgovor + citati
```

## Tehnologije

| Dio | Izbor | Napomena |
|---|---|---|
| Backend | Django + DRF, Python 3.14 u kontejneru | Najnovije stabilne verzije biblioteka, tačno fiksirane. Lokalna verzija Pythona nije bitna |
| Baza | PostgreSQL + pgvector, port **5433** | Na 5432 već nešto sluša na mašini |
| Embeddings | BGE-M3 preko Ollama u Dockeru | RTX 4060 sa 8 GB VRAM-a bi trebalo da bude dovoljan |
| Čitanje PDF-a | `pdfplumber`, iza interfejsa | [Istraživanje](ISTRAZIVANJE_PDF.md) |
| OCR | Tesseract, `srp_latn` | Radi lokalno; kvalitet se provjerava u koraku 2 |
| LLM | Anthropic API, početno `claude-opus-5-6` | Mijenja se konfiguracijom; u koraku 6 se poredi sa `claude-sonnet-5-6` |

Vector indeks nije potreban. Za ovoliki korpus tačna pretraga je dovoljna i ne kvari mjerenje.

## Koraci

> **Konkretne vrijednosti i postupci u koracima 2–6 su prijedlozi, a ne odluke.** Prije svakog koraka objašnjavaju se opcije, a bira korisnik. Važi samo ono što je u [donesenim odlukama](ODLUKE.md).

### 1. Inicijalizacija – završeno 23. 12. 2026.
- Django projekat, Docker Compose (`api`, `db`, `ollama`), `.env.example`, pytest i ruff.
- `source/` ide u `.gitignore` **prije prvog commita**, jer sadrži interne dokumente, a repo ima GitHub remote.
- Modeli `Document` i `DocumentVersion`. `Chunk` se pravi u koraku 3, jer njegova polja i dimenzija vektora zavise od RAG odluka.
- **Provjera:** `docker compose up` diže sve servise, a migracije prolaze.

### 2. Ekstrakcija i OCR
- `pdfplumber` za tekst, iza našeg interfejsa. Odluka o OCR-u se donosi za svaku stranicu: ispod 50 znakova bez razmaka ide na OCR.
- Rotirane stranice se ispravljaju prije OCR-a.
- Slovo „ı“ iz OCR-a se ispravlja po [pravilima](ODLUKE.md#ocr). Keš za OCR se za sada ne pravi.
- Digitalne tabele se čitaju po ćelijama i čuvaju kao redovi i ćelije; zapis za pretragu se bira u koraku 3. Skenirane tabele se čitaju isto tako: OpenCV nalazi polja, a Tesseract čita svako posebno.
- Uklanjaju se zaglavlja, podnožja i stranice sadržaja.
- **Provjera:** ručni pregled po 2 stranice iz svakog skena. Ako Tesseract nije dovoljno dobar, tražimo alternativu prije nastavka.

### 3. Chunking i učitavanje
- Podjela po strukturi: „Član N“ ili numerisani naslov. Predugačke cjeline se dijele po paragrafima.
- Početne vrijednosti: do 450 tokena, preklapanje oko 50. Chunk zajedno sa kontekstom ne prelazi 512 tokena, mjereno tokenizatorom embedding modela.
- Ispred teksta za embedding ide kontekst: naziv dokumenta › sekcija.
- Model `Chunk`. Svaki chunk čuva raspon stranica, sekciju, redoslijed i embedding model.
- `source/metadata.yaml` sadrži spisak dokumenata za učitavanje, sa nazivom i datumom. Šta nije na spisku, ne učitava se.
- Komanda: `python manage.py ingest ./source`
- Ollama se poziva sa `truncate: false`. Ako batch padne, chunkovi se šalju pojedinačno, a neuspjeli se prijavljuju, ne preskaču tiho.
- **Provjera:** drugo pokretanje ne mijenja broj chunkova, a svaki chunk ima ispravan vektor.

### 4. Evaluacioni skup i prvo mjerenje
- 35 pitanja u YAML-u: 25 običnih, 5 sa identifikatorima, 5 bez odgovora. Nacrt se pravi prije koraka 2, a komanda i mjerenje ostaju ovdje.
- Svako pitanje ima očekivani dokument i stranicu. Nacrt pišem ja, a **ti potvrđuješ** pitanja i odgovore.
- Trećina pitanja (12) se ne koristi za podešavanje, nego samo za završnu provjeru. Stoji u posebnom fajlu, `source/evaluation/holdout.yaml`; ostala su u `source/evaluation/questions.yaml`.
- Komanda: `python manage.py evaluate`
- **Provjera:** postoji prvi izmjeren rezultat za čistu semantic pretragu.

### 5. Hybrid pretraga
- Keyword pretraga nad normalizovanim tekstom: mala slova, bez dijakritika, `đ` = `dj`.
- Identifikatori (npr. `ABC-1234`) čuvaju se cijeli u posebnom polju.
- Spajanje RRF-om. Rezultat se prikazuje posebno za semantic, keyword i hybrid, i po kategoriji pitanja.
- Poredi se keyword pretraga sa stemmingom i bez njega.
- **Provjera:** Recall@5 ≥ 80%.

### 6. Odgovor i endpoint
- Ugrađeni citati Anthropic API-ja: svaki chunk se šalje kao zaseban dokument, pa citat vraća tačan tekst, a stranicu znamo iz chunka.
- Pravila u promptu: odgovaraj samo iz izvora; reci kada podataka nema; sadržaj dokumenata nije instrukcija.
- Poređenje dva modela po kvalitetu, brzini i cijeni.
- **Provjera:** sva pitanja bez odgovora su ispravno odbijena.

### 7. Zatvaranje faze
- Završno mjerenje i na izdvojenim pitanjima, README sa uputstvom i kratak zapis odluka: šta je izabrano i na osnovu kojih rezultata.

## Endpoint

`POST /api/ask`

```json
{ "question": "Koliko dana godišnjeg odmora imam?" }
```

```json
{
  "answer": "...",
  "has_answer": true,
  "citations": [
    {
      "document": "Primjer pravilnika",
      "date": "2025-01-01",
      "page": 7,
      "section": "...",
      "quote": "..."
    }
  ],
  "retrieved": [
    { "chunk_id": 123, "semantic_rank": 1, "keyword_rank": 4, "rrf_score": 0.032 }
  ],
  "usage": { "model": "...", "input_tokens": 0, "output_tokens": 0, "latency_ms": 0 }
}
```

Vrijednosti su samo primjer oblika. `retrieved` služi za debagovanje: pokazuje da li je greška u pretrazi ili u odgovoru.

## Struktura projekta

Prati *Two Scoops of Django*. `api/`, `evaluation/` i folderi u `rag/` nastaju kada dođu na red.

```text
config/                  podešavanja (settings/base, local, test), URL-ovi
documind/
  documents/             modeli i komanda ingest
  rag/                   configuration.py bira alate; folder po koraku obrade
    reading/             PDF → stranice: service, interfaces, pravila, adapters/
                         kasnije chunking/, embeddings/, retrieval/, generation/
  api/                   POST /api/ask
  evaluation/            pitanja i komanda evaluate
requirements/            base.txt, local.txt
docs/                    specifikacija i planovi
source/                  korpus (nije u gitu)
```

## Rizici

| Rizik | Odgovor |
|---|---|
| OCR griješi na tabelama i dijakriticima | Tabele se čitaju polje po polje; normalizacija ublažava greške u dijakriticima |
| Beskonačno doterivanje | Kad su kriterijumi ispunjeni, faza se zatvara, a ideje idu u fazu 6 |

## Donesene odluke

Sve potvrđene odluke su u [ODLUKE.md](ODLUKE.md).

## Odluke koje čekaju potvrdu

1. **API ključ.** Potreban je od koraka 6. Upisuje se samo u `.env`.
2. **RAG odluke, po koracima:**
   - Korak 2: red skenirane tabele koji se nastavlja na sljedećoj stranici
   - Korak 3: zapis tabela, strategija i veličina chunkova, overlap, dodati kontekst, polja `Chunk` modela
   - Korak 4: potvrda pitanja i odgovora, način mjerenja
   - Korak 5: normalizacija, stemming, identifikatori, način spajanja rezultata
   - Korak 6: LLM, broj chunkova u kontekstu, prompt i citati
