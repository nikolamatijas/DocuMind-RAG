# DocuMind – glavni plan

Izvor zahtjeva je `DocuMind_Tehnicka_specifikacija_v9.docx`. Ovaj plan mijenja **redoslijed** iz poglavlja 12 specifikacije: prvo se gradi i mjeri RAG, a ostatak platforme dolazi poslije. Gdje se redoslijed razlikuje, važi ovaj dokument.

## Zašto RAG prvi

Kvalitet odgovora nad stvarnim dokumentima je najveći rizik projekta. Za njegovu provjeru nisu potrebni login, upload ni frontend, pa se provjerava prije njih.

## Faze

| Faza | Obuhvat | Gotovo je kada |
|---|---|---|
| **1. RAG demo** | Inicijalizacija projekta, učitavanje PDF-ova sa fajl sistema, osnovni OCR, hybrid pretraga, jedan endpoint za pitanja, evaluacija | Recall@5 ≥ 80% i ispravno „nema dovoljno podataka“ na pitanjima bez odgovora |
| **2. Aplikacija oko RAG-a** | Upload, Celery + Redis, statusi obrade i retry, upozorenje za stranice sa velikom slikom ([odluka](ODLUKE.md#čitanje-pdf-a)), provjera čitanja skeniranih tabela na dokumentima korisnika ([odluka](ODLUKE.md#ocr)), login, osnovni React interfejs, streaming, CI | Korisnik kroz interfejs doda PDF i dobije odgovor sa citatima |
| **3. DMS i prava pristupa** | Folderi, tagovi, verzije, arhiva, duplikati, uloge, prava po folderu | Testovi potvrđuju da sadržaj ne curi kroz API, pretragu ni RAG |
| **4. Asistent i pouzdanost** | Istorija razgovora, preformulisanje pitanja, DOCX/MD/HTML/TXT, ćirilica i transliteracija, prikaz razilaženja izvora, lokalni LLM, ocjene odgovora, audit, rate limiting, evidencija troška | Ispunjeni kriterijumi prihvatanja MVP-a (poglavlje 10.1 specifikacije) |
| **5. Deployment** | Server, backup i testirano vraćanje, nadogradnje, ponovno indeksiranje | Sistem radi na serveru, a vraćanje iz backupa je isprobano |
| **6. Kvalitet pretrage** | Stvarna pitanja i ocjene korisnika, BM25 prototip, parent-child retrieval, [poređenje više embedding modela preko OpenRoutera](ISTRAZIVANJE_EMBEDDING.md#poređenje-preko-openroutera-za-kasnije) na srpskom i engleskom | Svaka promjena ima izmjeren efekat |
| **7. Konektori** | Prvi konektor: Confluence, SharePoint ili Google Drive | Izmjene i brisanja se sinhronizuju, uz mapiranje prava |
| **8. Tehnička dokumentacija** | Profil za priručnike, složene tabele, napredni OCR, cross-language pretraga | Zaseban evaluacioni skup prolazi dogovoreni prag |

Faze 1–4 čine MVP. Detaljno se razrađuje samo faza koja je na redu: [plan faze 1](FAZA_1.md).

## Razlike u odnosu na specifikaciju

- **Hybrid pretraga** (keyword + RRF, identifikatori) pomjerena je iz faze 4 u fazu 1. Transliteracija ostaje u fazi 4.
- **Osnovni OCR** pomjeren je u fazu 1, jer je 5 od 11 dokumenata početnog korpusa skenirano.
- **Login, Celery, Redis i React** pomjereni su iz faza 1–2 u fazu 2.

## Pravila koja važe od prvog dana

1. RAG logika je zaseban modul koji ne zna odakle je dokument stigao. Komanda iz faze 1 i upload iz faze 2 pozivaju isti kod.
2. Baza od početka ima `Document` → `DocumentVersion` → `Chunk`.
3. Skup dokumenata dostupnih pretrazi određuje se na jednom mjestu. U fazi 1 propušta sve, a u fazi 3 tu ulaze prava pristupa.
4. Čitanje PDF-a, OCR, embeddings i LLM su iza interfejsa i biraju se konfiguracijom.
5. Promjena chunkinga, modela ili pretrage prihvata se tek nakon mjerenja.
6. Napredne funkcije se ne grade unaprijed.
7. Za početak sadržaj dokumenata smije ka cloud providerima. Privatnost se uvodi u kasnijim fazama; tačna faza i obim još nisu određeni.
