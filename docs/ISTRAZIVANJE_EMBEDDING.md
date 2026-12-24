# Izbor embedding modela

Stanje na dan 23. 12. 2026. Istraživanje je rađeno na osnovu javnih izvora; nijedan model nije pokrenut niti isproban na našim dokumentima.

> **Revizija (23. 12. 2026):** sistem će se koristiti i za srpski i za engleski, a sadržaj za početak smije u cloud. Zato se modeli sada porede na oba jezika i uključeni su plaćeni modeli.
>
> **Važeća odluka (23. 12. 2026, potvrđena poslije revizije):** u fazi 1 se koristi lokalni BGE-M3 preko **Ollame**, a ne preko TEI-ja kako ovo istraživanje preporučuje. Poređenje sa drugim modelima [preko OpenRoutera](#poređenje-preko-openroutera-za-kasnije) je opcija za kasnije. Mjere opreza i uslov za prelazak na TEI su u [planu faze 1](FAZA_1.md).

## Preporuka

**U fazi 1 ostaje lokalni BGE-M3. Glavni kandidat za kasniju zamjenu je Qwen3-Embedding-8B**, preko DeepInfra ili OpenRoutera. Da li se mijenja, odlučuje se mjerenjem na našim pitanjima.

| Model | Uloga | Srpski | Engleski | Prosjek | Cijena za 1M tokena |
|---|---|---|---|---|---|
| **Qwen3-Embedding-8B** (DeepInfra) | Glavni kandidat | 0,609 | 0,704 | 0,656 | 0,01 USD |
| **BGE-M3** (lokalno) | Polazna tačka, važeći izbor | 0,555 | 0,607 | 0,581 | – |
| Gemini Embedding 2 | Drugi krug, ako Qwen3-8B nije dovoljno dobar | 0,589 | 0,669 | 0,629 | 0,20 USD |
| Voyage 4 Large | Drugi krug; najbolji na engleskim zadacima, za srpski nema rezultata | – | – | – | 0,12 USD |

Brojevi su nDCG@10 na NanoBEIR skupovima; viša vrijednost je bolja.

Zašto Qwen3-8B preko DeepInfra:

- **Kvalitet na oba jezika.** Ima najbolji prosjek među modelima u poređenju, a prednost nad BGE-M3 je pouzdana: +0,075 [+0,05, +0,10].
- **Pretraga između jezika.** Srpski upit i engleski tekst: 0,990; obrnuto: 0,981. BGE-M3 ima 0,916 i 0,908.
- **Hardver nije prepreka.** U punoj preciznosti ne staje na našu karticu, ali se preko DeepInfra ne pokreće kod nas.
- **Cijena.** [0,01 USD za 1M tokena](https://deepinfra.com/Qwen/Qwen3-Embedding-8B), pa 225 stranica košta manje od jednog centa.
- **Put ka privatnosti.** Model je otvoren (Apache 2.0) i kasnije se može pokrenuti na svom serveru sa jačim GPU-om. DeepInfra [navodi](https://deepinfra.com/docs/data) da ulaz ne upisuje na disk i da ne trenira na njemu.

Na šta paziti:

- **Dimenzije.** Pun vektor ima 4096 dimenzija, što prelazi granicu za HNSW. Prijedlog je 1024, kroz parametar `dimensions`. Gubitak kvaliteta zbog skraćivanja 8B modela nije provjeren.
- **Verzija kod providera.** Javni rezultati nisu mjereni preko DeepInfra, a preciznost njihove verzije nije provjerena.
- **Prelazak na svoj server.** Prije miješanja starih i novih vektora treba provjeriti da su isti; inače se korpus ponovo indeksira.
- **Mreža.** Svaki upit zavisi od dostupnosti DeepInfra.

Rezerve: **Qwen3-Embedding-4B** za lokalni rad na GPU-u (kvantizovan staje na našu karticu), **Snowflake Arctic Embed L v2.0** za server bez GPU-a i **OpenAI text-embedding-3-large**.

### Kada bi se izbor promijenio

| Uslov | Izbor |
|---|---|
| Qwen3-8B ne pređe prag iz [plana poređenja](#plan-poređenja) | BGE-M3 |
| Ni Qwen3-8B ni BGE-M3 nisu dovoljno dobri, a uzrok je semantic pretraga | Izmjeriti Gemini Embedding 2 i Voyage 4 Large |
| Cloud više nije dozvoljen, a server ima GPU sa 16 GB ili više | Qwen3-8B na svom serveru |
| Cloud više nije dozvoljen, a GPU je manji | Qwen3-4B, kvantizovan |
| Cloud više nije dozvoljen, a server nema GPU | Arctic ili BGE-M3 |

### BGE-M3 i Ollama

Za lokalno pokretanje BGE-M3 istraživanje i dalje preporučuje Text Embeddings Inference (TEI):

- Za `bge-m3` u Ollami postoje prijave da pojedini tekstovi vraćaju HTTP 500 sa `NaN`. Među njima su [češka rečenica sa dijakriticima](https://github.com/ollama/ollama/issues/16625) i [potvrda na RTX 4060](https://github.com/ollama/ollama/issues/15582). Obje prijave su bile otvorene pri prvom pregledu.
- Jedan neispravan tekst obara cijeli batch. Prema prijavama, greška se javlja na GPU-u, a ne na CPU-u.
- Moguće je da novije verzije to više nemaju: jedan korisnik nije uspio ponoviti češki primjer na 0.30.4, a drugi grešku na 0.40.3. Zvaničnu potvrdu ispravke nisam našao.

## Uporedna tabela

Kolone **sr** i **en** su prosječni nDCG@10 na istih 13 zadataka, na srpskom (NanoBEIR-sr) i engleskom (NanoBEIR-en). Viša vrijednost je bolja. „Razlika“ je razlika prosjeka oba jezika u odnosu na BGE-M3, sa intervalom od 95%. Ako interval sadrži nulu, prednost nije pouzdana.

### Lokalni modeli koji dolaze u obzir

| Model | Izašao | Licenca | Parametri | Dimenzije (MRL) | Max tokena | Prefiks za upit | Ollama | sr | en | Prosjek | Razlika |
|---|---|---|---|---|---|---|---|---|---|---|---|
| [Qwen3-Embedding-8B](https://huggingface.co/Qwen/Qwen3-Embedding-8B) | 06/2025 | Apache 2.0 | 7,6B | 4096 (32–4096) | 32K | Instrukcija | `qwen3-embedding:8b` (4,7 GB) | 0,609 | 0,704 | 0,656 | +0,075 [+0,05, +0,10] |
| [pplx-embed-v1-4B](https://huggingface.co/perplexity-ai/pplx-embed-v1-4b) | 01/2026 | MIT | 4,0B | 2560 (da) | 32K | Ne | Nema | 0,599 | 0,688 | 0,644 | +0,062 [+0,04, +0,09] |
| **[Qwen3-Embedding-4B](https://huggingface.co/Qwen/Qwen3-Embedding-4B)** | 06/2025 | Apache 2.0 | 4,0B | 2560 (32–2560) | 32K | Instrukcija | `qwen3-embedding:4b` (2,5 GB) | 0,585 | 0,689 | 0,637 | +0,056 [+0,03, +0,09] |
| [pplx-embed-v1-0.6B](https://huggingface.co/perplexity-ai/pplx-embed-v1-0.6b) | 01/2026 | MIT | 0,6B | 1024 (da) | 32K | Ne | Nema | 0,568 | 0,665 | 0,617 | +0,035 [+0,01, +0,06] |
| **[Arctic Embed L v2.0](https://huggingface.co/Snowflake/snowflake-arctic-embed-l-v2.0)** | 11/2024 | Apache 2.0 | 568M | 1024 (256) | 8192 | `query: ` | `snowflake-arctic-embed2` (1,2 GB) | 0,567 | 0,652 | 0,609 | +0,028 [+0,01, +0,05] |
| [Harrier OSS v1 0.6B](https://huggingface.co/microsoft/harrier-oss-v1-0.6b) | 03/2026 | MIT | 0,6B | 1024 (nije navedeno) | 32K | Instrukcija | Nema | 0,540 | 0,665 | 0,602 | +0,021 [−0,01, +0,05] |
| [voyage-4-nano](https://huggingface.co/MongoDB/voyage-4-nano) | 01/2026 | Apache 2.0 | 340M | 2048 (256–2048) | 32K | Da, i za dokument | Samo [GGUF sa HF-a](https://huggingface.co/MongoDB/voyage-4-nano-GGUF) | 0,547 | 0,638 | 0,592 | +0,011 [−0,03, +0,05] |
| [Nomic v2 MoE](https://huggingface.co/nomic-ai/nomic-embed-text-v2-moe) | 02/2025 | Apache 2.0 | 475M | 768 (256) | **512** | Da, i za dokument | `nomic-embed-text-v2-moe` (958 MB) | 0,540 | 0,629 | 0,585 | +0,004 [−0,02, +0,03] |
| [EmbeddingGemma 2](https://huggingface.co/google/embeddinggemma-2) | 09/2026 | Apache 2.0 | 270M (tekst) | 768 (128–512) | 8192 | Da, i za dokument | `embeddinggemma-2:270m` (304–378 MB) | 0,531 | 0,635 | 0,583 | +0,002 [−0,04, +0,04] |
| **[BGE-M3](https://huggingface.co/BAAI/bge-m3)** | 01/2024 | MIT | 568M | 1024 (nije navedeno) | 8192 | Ne | `bge-m3` (1,2 GB) | 0,555 | 0,607 | 0,581 | – |
| [multilingual-e5-large](https://huggingface.co/intfloat/multilingual-e5-large) | 06/2023 | MIT | 560M | 1024 (ne) | **512** | Da, i za dokument | Nema zvaničnog | 0,522 | 0,628 | 0,575 | −0,006 [−0,03, +0,02] |
| [Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) | 06/2025 | Apache 2.0 | 0,6B | 1024 (32–1024) | 32K | Instrukcija | `qwen3-embedding:0.6b` (639 MB) | 0,494 | 0,648 | 0,571 | −0,010 [−0,04, +0,02] |
| [GTE multilingual base](https://huggingface.co/Alibaba-NLP/gte-multilingual-base) | 07/2024 | Apache 2.0 | 305M | 768 (128–768) | 8192 | Ne | Nema | 0,508 | 0,625 | 0,566 | −0,015 [−0,04, 0,00] |
| [Granite 311M R2](https://huggingface.co/ibm-granite/granite-embedding-311m-multilingual-r2) | 04/2026 | Apache 2.0 | 311M | 768 (128–512) | 32K | Ne | Nema ove verzije | 0,508 | 0,613 | 0,560 | −0,021 [−0,05, +0,01] |

Datumi su uglavnom datumi objave repozitorijuma na Hugging Faceu, pa se zvanična najava može razlikovati za nekoliko sedmica. Tagovi i veličine su iz [Ollama biblioteke](https://ollama.com/search?c=embedding).

### Izostavljeni

| Model | Razlog |
|---|---|
| [Jina v3](https://huggingface.co/jinaai/jina-embeddings-v3) i [v5-text-small](https://huggingface.co/jinaai/jina-embeddings-v5-text-small) | Licenca CC BY-NC 4.0 ne dozvoljava komercijalnu upotrebu bez posebnog dogovora. v5-small ima dobar rezultat (sr 0,571, en 0,673) |
| [Jina v4](https://huggingface.co/jinaai/jina-embeddings-v4) | Qwen Research License |
| [Nemotron-3-Embed-1B](https://huggingface.co/nvidia/Nemotron-3-Embed-1B-BF16) i 3.5-1B | Dobri na engleskom (0,656 i 0,657), ali slabi na srpskom (0,419 i 0,420) |
| [Nemotron-3.5-Embed-8B](https://huggingface.co/nvidia/Nemotron-3.5-Embed-8B-BF16) (10/2026) | Najbolji rezultat (sr 0,635, en 0,697), ali 8,4B parametara traži jači GPU. Licenca OpenMDW 1.1 |
| [Harrier 27B](https://huggingface.co/microsoft/harrier-oss-v1-27b) | sr 0,625, en 0,693, ali je prevelik za naš hardver |

### Memorija i CPU

Procjena same težine modela (parametri × bajtovi po parametru), bez radne memorije:

| Model | float16 | Kvantizovano | Na 8 GB VRAM-a |
|---|---|---|---|
| BGE-M3, Arctic | oko 1,1 GB | – | Da |
| Qwen3-4B | [8,05 GB](https://huggingface.co/Qwen/Qwen3-Embedding-4B-GGUF/tree/main) | Q8: 4,3 GB; Q4: 2,5 GB | Samo kvantizovan |
| Qwen3-8B | oko 15 GB | Q4: 4,7 GB; Q8: 8,0 GB | Samo Q4 |

Svi navedeni modeli mogu da rade i na CPU-u. Brzina na CPU-u nije mjerena. Tokom rada na CPU-u se obrađuje samo jedan kratak upit, a skupo je indeksiranje dokumenata.

## Dokazi za srpski i engleski

### 1. NanoBEIR: isti zadaci na oba jezika

- [NanoBEIR-sr](https://huggingface.co/datasets/Serbian-AI-Society/NanoBEIR-sr) je srpski prevod 13 engleskih retrieval zadataka, sa po oko 50 upita. Pregledani uzorci su na **latinici, ekavica**. NanoBEIR-en je isti skup na engleskom.
- Mjerenja su iz projekta [HAKARI-Bench](https://huggingface.co/datasets/hakari-bench/results), koji sve modele testira istim kodom. Prosjeke i intervale sam izračunao iz njegovih sirovih rezultata.
- Na engleskom BGE-M3 zaostaje najviše: Arctic je bolji za 0,045, a Qwen3-4B za 0,082, i oba intervala su iznad nule.
- Za BGE-M3 (0,555), Arctic (0,567) i mE5-large (0,522) isti rezultati, uz zaokruživanje, objavljeni su i u [radu o Bekko modelima](https://arxiv.org/html/2607.25180v1). Autor rada je i autor HAKARI-Bencha.
- BM25 ima 0,396 na srpskom i 0,572 na engleskom, znatno manje od većine dense modela. To ne znači da je keyword pretraga suvišna, jer ovaj skup ne mjeri identifikatore.

Ograničenja: prevod je mašinski, domen nije pravni ni softverski, a intervali su računati na samo 13 zadataka. Razlike ispod oko 0,03 ne treba tumačiti kao stvarnu prednost.

### 2. MTEB: srpski, engleski i pretraga između njih

nDCG@10 iz [zvaničnog repozitorijuma MTEB rezultata](https://github.com/embeddings-benchmark/results). Prve dvije kolone su Wikipedia, ostale Belebele (srpski je tu na ćirilici):

| Model | Wikipedia, sr | Wikipedia, en | Srpski → srpski | Engleski → engleski | Srpski upit → engleski tekst | Engleski upit → srpski tekst |
|---|---|---|---|---|---|---|
| **Qwen3-Embedding-8B** | 0,920 | 0,951 | 0,983 | 0,994 | 0,990 | 0,981 |
| gemini-embedding-001 (plaćeni, starija verzija) | 0,945 | 0,958 | 0,964 | 0,969 | 0,964 | 0,951 |
| **Qwen3-Embedding-4B** | 0,913 | 0,947 | 0,940 | 0,965 | 0,953 | 0,924 |
| voyage-3.5 (plaćeni, starija verzija) | 0,926 | 0,953 | 0,940 | 0,967 | 0,943 | 0,886 |
| text-embedding-3-large (plaćeni) | 0,888 | 0,949 | 0,914 | 0,965 | 0,953 | 0,898 |
| Arctic L v2.0 | 0,914 | 0,932 | 0,935 | 0,945 | 0,900 | 0,888 |
| **BGE-M3** | 0,902 | 0,926 | 0,935 | 0,956 | 0,916 | 0,908 |
| pplx-embed-v1-0.6B | 0,907 | 0,943 | 0,922 | 0,964 | 0,930 | 0,838 |
| text-embedding-3-small (plaćeni) | – | – | 0,788 | 0,954 | 0,847 | 0,628 |

- Pitanje na jednom jeziku može naći dokument na drugom. Qwen3-8B je u tome najbolji u tabeli, a `gemini-embedding-001` je drugi.
- `text-embedding-3-small` je loš kada je pitanje na engleskom, a dokument na srpskom, pa otpada uprkos niskoj cijeni.
- Za **Gemini Embedding 2, Voyage 4 i Cohere Embed 5** ovih rezultata nema. Rezultati starijih verzija su samo nagovještaj.
- Rezultati su visoki i zbijeni, pa slabo razdvajaju najbolje modele. U MTEB ih mogu dostaviti i sami proizvođači.

### 3. Modeli pravljeni za srpski

| Model | Osnova | Napomena |
|---|---|---|
| [Embedić](https://huggingface.co/djovak/embedic-base) (07/2024, MIT) | multilingual-e5 | Pristup traži prijavu na Hugging Face |
| [SRBedding-base-v1](https://huggingface.co/smartcat/SRBedding-base-v1) (10/2024, MIT) | multilingual-e5-base | Najviše 512 tokena, 768 dimenzija |

Autori SRBeddinga su na tri srpska skupa izmjerili da je Embedić-base bolji od mE5-large (npr. SQuAD: 0,859 prema 0,816). Nijedan od ova dva modela nije poređen sa BGE-M3 u izvorima koje sam našao. Ograničenje od 512 tokena je pretijesno za naše chunkove sa dodatim kontekstom, pa za sada ne ulaze u poređenje.

### 4. Šta nije direktan dokaz za srpski

- **Opšti višejezični rezultat:** Harrier 0.6B ima 69,0 na MTEB v2 [prema proizvođaču](https://huggingface.co/microsoft/harrier-oss-v1-0.6b), ali je na srpskom iza BGE-M3. Isto važi za Qwen3-0.6B. Opšta rang-lista zato nije dovoljna za naš izbor.
- **Bosanski i ijekavica:** nisam našao nijedan retrieval rezultat.
- **Pravni tekstovi i OCR greške na srpskom:** nisam našao nijedan rezultat.
- [Rad o slovenskim jezicima](https://arxiv.org/html/2608.24477v2) potvrđuje problem: za srpski retrieval postoje samo dva skupa, za hrvatski jedan, a za bosanski nijedan.

## Plaćeni modeli

### Cijena i mogućnosti

| Model | Cijena za 1M tokena | Dimenzije | Max tokena | sr | en | Prosjek |
|---|---|---|---|---|---|---|
| **Gemini Embedding 2** | 0,20 USD; batch 0,10 | 3072, može 128–3072 | 8192 | 0,589 | 0,669 | 0,629 |
| **Qwen3-Embedding-8B, DeepInfra** | 0,01 USD | 4096, može 32–4096 | 32K | 0,609 | 0,704 | 0,656 |
| OpenAI text-embedding-3-large | 0,13 USD | 3072, može manje | 8192 | 0,569 | 0,667 | 0,618 |
| OpenAI text-embedding-3-small | 0,02 USD | 1536, može manje | 8192 | 0,491 | 0,621 | 0,556 |
| **Voyage 4 Large** | 0,12 USD | 1024, može 256–2048 | 32K | – | – | – |
| Voyage 4 / 4 Lite | 0,06 / 0,02 USD | 1024, može 256–2048 | 32K | – | – | – |
| Cohere Embed 5 Pro / Fast | 0,12 / 0,08 USD | 2048, može 256–2048 | 128K | – | – | – |
| Mistral Embed | 0,10 USD | Nije provjereno | Nije provjereno | – | – | – |

Izvori cijena: [Google](https://aistudio.google.com/docs/pricing), [OpenAI](https://developers.openai.com/api/docs/pricing), [Voyage](https://docs.voyageai.com/docs/pricing), [Mistral](https://docs.mistral.ai/inference/pricing), [DeepInfra](https://deepinfra.com/Qwen/Qwen3-Embedding-8B). Za Cohere cijena je sa [stranice treće strane](https://www.eesel.ai/blog/cohere-embed-5-pricing).

Razlika prosjeka u odnosu na BGE-M3: Gemini 2 +0,048 [−0,01, +0,10], OpenAI large +0,037 [+0,02, +0,06], OpenAI small −0,025 [−0,05, 0,00].

### Engleski: poslovni i stručni tekstovi

NanoBEIR nema Voyage 4 ni Cohere 5, pa su ovdje dva dodatna poređenja, oba bez srpskog:

| Model | MTEB, 9 zadataka | AIMultiple |
|---|---|---|
| Voyage 4 Large | **0,697** | **0,851** |
| Voyage 4 | 0,672 | 0,829 |
| Voyage 4 Lite | 0,643 | – |
| gemini-embedding-001 (starija verzija) | 0,640 | – |
| Qwen3-Embedding-4B (lokalni) | 0,636 | – |
| Cohere Embed 5 Pro | 0,628 | 0,850 |
| Cohere Embed 5 Fast | 0,597 | 0,839 |
| OpenAI text-embedding-3-large | 0,575 | 0,704 |
| Arctic L v2.0 (lokalni) | 0,512 | – |
| OpenAI text-embedding-3-small | 0,505 | 0,657 |
| BGE-M3 (lokalni) | 0,491 | 0,614 |
| Gemini Embedding 2 | – | 0,830 |

- **MTEB, 9 zadataka** je naš prosjek nDCG@10 na engleskim skupovima iz prava, finansija, medicine i tehničke podrške: AILACasedocs, AILAStatutes, LegalSummarization, FinanceBench, HC3Finance, FinQA, ChatDoctor, CUREv1 i FreshStack. Izabrani su jer za njih rezultat imaju svi modeli kojima je kolona popunjena.
- **[AIMultiple](https://aimultiple.com/embedding-models)** je nDCG@10 na 200 pitanja iz finansija, prava, tehničke podrške i medicine. Izvori su engleski, a stranica jezik ne navodi izričito. Razlike među prvih pet modela su unutar intervala.
- Prednost plaćenih modela nad BGE-M3 je ovdje mnogo veća nego na NanoBEIR-u, i to na tekstovima sličnijim poslovnim dokumentima.

### Srpski kod plaćenih modela

- **Cohere** izričito navodi srpski i engleski na [listi podržanih jezika](https://docs.cohere.com/docs/supported-languages), ali rezultat na srpskom nisam našao.
- **Google** navodi [preko 100 jezika](https://aistudio.google.com/docs/embeddings), a na NanoBEIR-sr je Gemini 2 izmjeren.
- **Voyage** tvrdi da je višejezičan, ali [dokumentacija](https://docs.voyageai.com/docs/embeddings) nema listu jezika. Starija verzija 3.5 je na srpskoj Wikipediji ispred BGE-M3 (0,926 prema 0,902).

### Šta treba znati prije korišćenja

- **Cijena nije presudna.** Uz pretpostavku od 1000 tokena po stranici, 225 stranica je oko 225.000 tokena, odnosno oko 0,05 USD i po najskupljoj cijeni. Voyage daje prvih 200 miliona tokena besplatno.
- **Podaci.** Google podatke sa besplatnog nivoa koristi za poboljšanje proizvoda, a sa plaćenog ne. Voyage ih može koristiti za treniranje dok se to [ne isključi u podešavanjima naloga](https://docs.voyageai.com/docs/faq). Za OpenAI, Cohere i Mistral uslovi nisu provjereni.
- **Format.** Gemini 2 traži `task: search result | query: ...` za pitanje i `title: ... | text: ...` za dokument. Voyage traži `input_type` (`query` ili `document`).
- **Zavisnost.** Svaki upit ide na mrežu, a gašenje modela znači ponovno indeksiranje. Modeli Voyage serije 4 su međusobno kompatibilni, uključujući lokalni voyage-4-nano, pa bi prelazak na lokalno pokretanje mogao proći bez novog indeksiranja dokumenata.

## Serviranje

### Šta se gubi kroz Ollamu

- **Sparse i ColBERT vektori BGE-M3.** [API](https://docs.ollama.com/api/embed) vraća samo dense vektor. Za nas to sada nije gubitak, jer keyword dio radi PostgreSQL FTS.
- **Prefiksi.** Za Qwen3, Arctic, EmbeddingGemma i Nomic ih treba dodati u našem kodu.
- **Tiho odsijecanje.** `truncate` je podrazumijevano `true`, pa se predugačak tekst skrati bez greške. Treba slati `truncate: false`.
- **Dužina konteksta.** Za kartice ispod 24 GB podrazumijeva se [4K tokena](https://github.com/ollama/ollama/blob/main/docs/context-length.mdx). Za naše chunkove je to dovoljno.
- **Moguća razlika u vektorima.** Postoji [otvorena prijava](https://github.com/ollama/ollama/issues/11856) da se `bge-m3` vektori iz Ollame mijenjaju poslije 512 tokena, za razliku od TEI i vLLM. Nije potvrđena, ali naši chunkovi sa kontekstom mogu preći tu granicu.

### Alternative

| Alat | Kada je bolji izbor |
|---|---|
| **[TEI](https://github.com/huggingface/text-embeddings-inference)** (Apache 2.0, v1.10.1, 12/2026) | Naš slučaj: samo embeddings, gotov Docker image za GPU i CPU |
| sentence-transformers | Potrebna je puna kontrola ili model koji TEI ne podržava |
| llama.cpp | Kvantizovani GGUF modeli bez Ollame |
| vLLM | Veliki modeli i mnogo istovremenih zahtjeva na GPU serveru |
| Infinity | Jedan servis za embeddings i reranker |
| FastEmbed (ONNX) | Mali CPU servis bez PyTorcha; BGE-M3 nisam našao na njegovoj listi modela |

TEI nudi image `89-1.10` za seriju RTX 4000 i `cpu-1.10` za server bez GPU-a.

- **BGE-M3** nije na listi primjera u README-u, ali jeste njegova arhitektura (XLM-RoBERTa). [Autor izmjene za sparse](https://github.com/huggingface/text-embeddings-inference/pull/899) navodi da dense već radi uz `--pooling cls`. To treba potvrditi prvim pokretanjem.
- **Odsijecanje** je i ovdje podrazumijevano uključeno, pa treba postaviti `AUTO_TRUNCATE=false`.
- **Qwen3-4B** u TEI-ju ne staje na našu karticu: TEI nudi float16 i float32, a model u float16 ima oko 8 GB.

Ako ipak ostanemo na Ollami: zaključati verziju, slati `truncate: false`, provjeriti da nijedan chunk ne vraća grešku i po potrebi izvršavati `bge-m3` na CPU-u (`num_gpu: 0`).

### pgvector

| Tip | Najviše dimenzija u koloni | Najviše dimenzija uz HNSW |
|---|---|---|
| `vector` | 16.000 | 2.000 |
| `halfvec` | 16.000 | 4.000 |

Izvor: [pgvector README](https://github.com/pgvector/pgvector).

- 1024 dimenzije (BGE-M3, Arctic, Voyage 4) staju u običan `vector` i kasnije mogu dobiti HNSW indeks.
- Qwen3-4B sa 2560 dimenzija traži `halfvec` ili skraćivanje. Skraćen na 1024 na srpskom ne gubi ništa: 0,585 u oba slučaja.
- Modeli sa 4096 dimenzija (Qwen3-8B, Nemotron 8B) prelaze i granicu za `halfvec`, pa se moraju skratiti.
- Za fazu 1 indeks nije potreban, pa ograničenje još ne djeluje. Kolona `vector(1024)` odgovara za BGE-M3, Qwen3 (8B i 4B, skraćen) i Voyage 4 Large. Gemini 2 dozvoljava 1024, ali Google preporučuje 768, 1536 ili 3072; 1536 i dalje staje u `vector` uz HNSW.

## Poređenje preko OpenRoutera, za kasnije

[OpenRouter](https://openrouter.ai/qwen/qwen3-embedding-8b) je posrednik: jedan API ključ daje pristup modelima više providera, pa je pogodan za poređenje kvaliteta. Cijene su provjerene 23. 12. 2026, a trošak je za jedno indeksiranje od oko 300.000 tokena (procjena za 225 stranica, sa preklapanjem i kontekstom).

| Model | Cijena za 1M tokena | Trošak |
|---|---|---|
| Qwen3-Embedding-8B | 0,01 USD | 0,003 USD |
| BGE-M3 | 0,01 USD; kod nas lokalno | 0,003 USD |
| Qwen3-Embedding-4B | 0,02 USD | 0,006 USD |
| OpenAI text-embedding-3-large | 0,13 USD | 0,039 USD |
| Gemini Embedding 2 | 0,20 USD | 0,060 USD |

Svih pet zajedno košta oko 0,11 USD po krugu, bez provizije i minimalne uplate, koje nisu provjerene. Dostupnost modela Voyage 4 Large na OpenRouteru nije provjerena; direktno košta 0,12 USD za 1M tokena.

- **Zaključati jednog providera** i isključiti automatski prelazak na drugog. Za Qwen3-8B Nebius i PrimeIntellect navode bf16, SiliconFlow fp8, a DeepInfra preciznost ne navodi, pa se vektori mogu razlikovati.
- **Pitanja idu istim putem kao dokumenti:** isti model, provider i broj dimenzija. Zato i svako pitanje izlazi van mašine.
- **Prije početka provjeriti** da li OpenRouter podržava skraćivanje na 1024 dimenzije i pod kojim uslovima obrađuje podatke.
- **Privatnost:** ako do tada sadržaj više ne smije u cloud, porede se samo modeli koji se mogu pokrenuti lokalno.
- **Za stalni rad** je bolje ići direktno na jednog providera, uz ponovno indeksiranje pri prelasku.

## Plan poređenja

1. Isti chunkovi, ista pitanja i ista keyword pretraga za sve modele. Prvo se porede BGE-M3 i Qwen3-8B, a Gemini 2 i Voyage 4 Large samo ako zatreba. Mijenja se samo embedding.
2. Za svaki model koristiti propisani format:
   - BGE-M3: bez prefiksa.
   - Qwen3-8B: 1024 dimenzije (prijedlog) i `Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:` ispred pitanja; dokument bez prefiksa.
   - Gemini 2: `task: search result | query: ` za pitanje, `title: ... | text: ...` za dokument.
   - Voyage 4 Large: `input_type` `query`, odnosno `document`.
3. Mjeriti Recall@5 i MRR, posebno za semantic i za hybrid. Hybrid može poništiti razliku među modelima.
4. **Rezultate prikazati odvojeno po jeziku:** srpsko pitanje i srpski dokument, engleski i engleski, i oba ukrštena smjera ako budu potrebna. Zajednički prosjek bi sakrio model koji je dobar samo na jednom jeziku.
5. Posebno gledati pitanja iz OCR dokumenata i ona sa ijekavskim oblicima.
6. Zabilježiti trajanje indeksiranja i jednog upita, i cijenu za plaćene modele.
7. **Pravilo odluke (prijedlog):** BGE-M3 se mijenja samo ako je drugi model bolji na najmanje 3 pitanja u hybrid pretrazi, a nije lošiji ni na jednom jeziku.

Planirani skup od 30 pitanja ne predviđa podjelu po jeziku. Za poređenje na engleskom trebaju engleska pitanja, a za puni test i engleski dokumenti.

Uz svaki chunk treba čuvati naziv modela, dimenziju i format prefiksa. Vektori različitih modela se ne smiju miješati.

## Ograničenja i neprovjereno

- Nijedan model nije pokrenut na našem hardveru, pa su VRAM i rad na CPU-u procjene.
- Qwen3-8B preko DeepInfra nije isproban: kvalitet sa 1024 dimenzije, brzina i dostupnost nisu mjereni.
- Kvalitet kvantizovanog Qwen3-4B (Q4, Q8) na srpskom nije provjeren. Rezultati 0,585 (sr) i 0,689 (en) su za punu verziju.
- Nije potvrđeno da li je NaN greška prisutna u najnovijoj Ollami (0.40.25). Nije provjereno ni da li pogađa Arctic, koji ima istu osnovu.
- **Nije određeno šta znači podrška za engleski:** engleski dokumenti, engleska pitanja ili pitanje na jednom, a dokument na drugom jeziku. Cross-language pretraga je u [glavnom planu](PLAN.md) tek u fazi 8.
- Cijena Cohere Embed 5 nije potvrđena na zvaničnoj stranici.
- Za Voyage 4, Cohere Embed 5 i Mistral Embed nisam našao rezultate na srpskom. Najbolji engleski rezultat Voyagea zato ne govori ništa o srpskom.
- Mogućnosti vLLM-a, Infinityja, llama.cpp-a i sentence-transformersa opisane su na osnovu opšteg poznavanja. Provjereno je samo da se aktivno razvijaju.
- Njemački nije posebno provjeren.

## Izvori

**Rezultati:** [HAKARI-Bench](https://huggingface.co/datasets/hakari-bench/results) · [NanoBEIR-sr](https://huggingface.co/datasets/Serbian-AI-Society/NanoBEIR-sr) · [MTEB rezultati](https://github.com/embeddings-benchmark/results) · [AIMultiple](https://aimultiple.com/embedding-models) · [Bekko rad](https://arxiv.org/html/2607.25180v1) · [Rad o slovenskim jezicima](https://arxiv.org/html/2608.24477v2) · [SRBedding](https://huggingface.co/smartcat/SRBedding-base-v1)

**Serviranje:** [Ollama biblioteka](https://ollama.com/search?c=embedding) · [Ollama API](https://docs.ollama.com/api/embed) · prijave [16625](https://github.com/ollama/ollama/issues/16625), [15582](https://github.com/ollama/ollama/issues/15582), [13572](https://github.com/ollama/ollama/issues/13572), [11856](https://github.com/ollama/ollama/issues/11856) · [TEI](https://github.com/huggingface/text-embeddings-inference) · [TEI i BGE-M3](https://github.com/huggingface/text-embeddings-inference/pull/899) · [pgvector](https://github.com/pgvector/pgvector)

**Cijene:** [Google](https://aistudio.google.com/docs/pricing) · [OpenAI](https://developers.openai.com/api/docs/pricing) · [Voyage](https://docs.voyageai.com/docs/pricing) · [Mistral](https://docs.mistral.ai/inference/pricing) · [Cohere modeli](https://docs.cohere.com/docs/cohere-embed)

Kartice modela su povezane u uporednoj tabeli.
