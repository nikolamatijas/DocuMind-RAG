# Izbor embedding modela

Stanje na dan 23. 12. 2026. Istraživanje je rađeno na osnovu javnih izvora; nijedan model nije pokrenut niti isproban na našim dokumentima.

> **Odluka (23. 12. 2026):** u fazi 1 se koristi BGE-M3 preko **Ollame**, a ne preko TEI-ja kako ovo istraživanje preporučuje. Mjere opreza i uslov za prelazak na TEI su u [planu faze 1](FAZA_1.md).

## Preporuka

**Za fazu 1 zadržati BGE-M3 (dense, 1024 dimenzije), ali ga servirati preko Text Embeddings Inference (TEI), a ne preko Ollame.**

Zašto BGE-M3:

- Na srpskom skupu NanoBEIR-sr (latinica) ima nDCG@10 od 0,556. Među modelima do oko 0,6B parametara nijedan nije pouzdano bolji od njega.
- U cross-language testu engleski → srpski ima 0,908, što je najbolji rezultat među provjerenim malim open-weight modelima.
- MIT licenca, ne traži prefiks ni instrukciju, prima 8192 tokena, a sa 568M parametara je realan i za server bez GPU-a.

Zašto ne preko Ollame:

- Za `bge-m3` u Ollami postoje prijave da pojedini tekstovi vraćaju HTTP 500 sa `NaN`. Među njima su [češka rečenica sa dijakriticima](https://github.com/ollama/ollama/issues/16625) i [potvrda na RTX 4060](https://github.com/ollama/ollama/issues/15582). Obje prijave su i dalje otvorene.
- Jedan neispravan tekst obara cijeli batch. Prema prijavama, greška se javlja na GPU-u, a ne na CPU-u.
- Moguće je da novije verzije to više nemaju: jedan korisnik nije uspio ponoviti češki primjer na 0.30.4, a drugi grešku na 0.40.3. Zvaničnu potvrdu ispravke nisam našao.

**Postoji li nešto bolje?** Po kvalitetu na srpskom da, ali među većim modelima. Qwen3-Embedding-4B je oko 0,03 ispred i može da stane na našu karticu samo kvantizovan. Zato ulazi u poređenje, a nije početni izbor: razlika je mala, a na serveru bez GPU-a bio bi znatno teži za rad.

### Kandidati za poređenje

| Model | Uloga | Kako ga pokrenuti |
|---|---|---|
| **BGE-M3** | Početni izbor | TEI |
| **Qwen3-Embedding-4B** | Provjera koliko dobijamo većim modelom | Ollama `qwen3-embedding:4b-q8_0`, skraćen na 1024 |
| **Snowflake Arctic Embed L v2.0** | Najbliža zamjena iste veličine | TEI, prefiks `query: ` |

### Kada bi se preporuka promijenila

| Uslov | Novi izbor |
|---|---|
| Qwen3-4B ubjedljivo pobijedi na našim pitanjima, a server ima GPU | Qwen3-Embedding-4B |
| Arctic pobijedi na našim pitanjima | Arctic; isti servis i iste dimenzije, uz ponovno indeksiranje |
| Nijedan lokalni model ne dostiže Recall@5 ≥ 80%, a uzrok je semantic pretraga | Probati cloud: Gemini Embedding 2 ili Voyage 4 |
| Server ima GPU sa 16 GB ili više | Uključiti Qwen3-8B, pplx-embed-v1-4B i Nemotron-3.5-Embed-8B |
| TEI pravi probleme u Dockeru na Windowsu | sentence-transformers u sopstvenom kontejneru |

## Uporedna tabela

**NanoBEIR-sr** je prosječni nDCG@10 na 13 zadataka, na srpskom. Viša vrijednost je bolja. Kolona „Razlika“ je u odnosu na BGE-M3, sa intervalom od 95%.

### Modeli koji dolaze u obzir

| Model | Izašao | Licenca | Parametri | Dimenzije (MRL) | Max tokena | Prefiks za upit | Ollama | NanoBEIR-sr | Razlika |
|---|---|---|---|---|---|---|---|---|---|
| [Qwen3-Embedding-8B](https://huggingface.co/Qwen/Qwen3-Embedding-8B) | 06/2025 | Apache 2.0 | 7,6B | 4096 (32–4096) | 32K | Instrukcija | `qwen3-embedding:8b` (4,7 GB) | 0,609 | +0,053 [+0,02, +0,09] |
| [pplx-embed-v1-4B](https://huggingface.co/perplexity-ai/pplx-embed-v1-4b) | 01/2026 | MIT | 4,0B | 2560 (da) | 32K | Ne | Nema | 0,599 | +0,044 [+0,02, +0,07] |
| **[Qwen3-Embedding-4B](https://huggingface.co/Qwen/Qwen3-Embedding-4B)** | 06/2025 | Apache 2.0 | 4,0B | 2560 (32–2560) | 32K | Instrukcija | `qwen3-embedding:4b` (2,5 GB) | 0,585 | +0,030 [0,00, +0,06] |
| [pplx-embed-v1-0.6B](https://huggingface.co/perplexity-ai/pplx-embed-v1-0.6b) | 01/2026 | MIT | 0,6B | 1024 (da) | 32K | Ne | Nema | 0,568 | +0,012 [−0,02, +0,04] |
| **[Arctic Embed L v2.0](https://huggingface.co/Snowflake/snowflake-arctic-embed-l-v2.0)** | 11/2024 | Apache 2.0 | 568M | 1024 (256) | 8192 | `query: ` | `snowflake-arctic-embed2` (1,2 GB) | 0,567 | +0,011 [−0,01, +0,03] |
| **[BGE-M3](https://huggingface.co/BAAI/bge-m3)** | 01/2024 | MIT | 568M | 1024 (nije navedeno) | 8192 | Ne | `bge-m3` (1,2 GB) | 0,556 | – |
| [voyage-4-nano](https://huggingface.co/MongoDB/voyage-4-nano) | 01/2026 | Apache 2.0 | 340M | 2048 (256–2048) | 32K | Da, i za dokument | Samo [GGUF sa HF-a](https://huggingface.co/MongoDB/voyage-4-nano-GGUF) | 0,547 | −0,009 [−0,05, +0,04] |
| [Harrier OSS v1 0.6B](https://huggingface.co/microsoft/harrier-oss-v1-0.6b) | 03/2026 | MIT | 0,6B | 1024 (nije navedeno) | 32K | Instrukcija | Nema | 0,540 | −0,016 [−0,05, +0,01] |
| [Nomic v2 MoE](https://huggingface.co/nomic-ai/nomic-embed-text-v2-moe) | 02/2025 | Apache 2.0 | 475M | 768 (256) | **512** | Da, i za dokument | `nomic-embed-text-v2-moe` (958 MB) | 0,540 | −0,015 [−0,05, +0,01] |
| [EmbeddingGemma 2](https://huggingface.co/google/embeddinggemma-2) | 09/2026 | Apache 2.0 | 270M (tekst) | 768 (128–512) | 8192 | Da, i za dokument | `embeddinggemma-2:270m` (304–378 MB) | 0,531 | −0,024 [−0,06, +0,01] |
| [multilingual-e5-large](https://huggingface.co/intfloat/multilingual-e5-large) | 06/2023 | MIT | 560M | 1024 (ne) | **512** | Da, i za dokument | Nema zvaničnog | 0,522 | −0,033 [−0,07, 0,00] |
| [Granite 311M R2](https://huggingface.co/ibm-granite/granite-embedding-311m-multilingual-r2) | 04/2026 | Apache 2.0 | 311M | 768 (128–512) | 32K | Ne | Nema ove verzije | 0,508 | −0,048 |
| [GTE multilingual base](https://huggingface.co/Alibaba-NLP/gte-multilingual-base) | 07/2024 | Apache 2.0 | 305M | 768 (128–768) | 8192 | Ne | Nema | 0,508 | −0,048 |
| [Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) | 06/2025 | Apache 2.0 | 0,6B | 1024 (32–1024) | 32K | Instrukcija | `qwen3-embedding:0.6b` (639 MB) | 0,494 | −0,062 |

Datumi su uglavnom datumi objave repozitorijuma na Hugging Faceu, pa se zvanična najava može razlikovati za nekoliko sedmica. Tagovi i veličine su iz [Ollama biblioteke](https://ollama.com/search?c=embedding).

### Izostavljeni

| Model | Razlog |
|---|---|
| [Jina v3](https://huggingface.co/jinaai/jina-embeddings-v3) i [v5-text-small](https://huggingface.co/jinaai/jina-embeddings-v5-text-small) | Licenca CC BY-NC 4.0 ne dozvoljava komercijalnu upotrebu bez posebnog dogovora. v5-small ima dobar rezultat (0,571) |
| [Jina v4](https://huggingface.co/jinaai/jina-embeddings-v4) | Qwen Research License |
| [Nemotron-3-Embed-1B](https://huggingface.co/nvidia/Nemotron-3-Embed-1B-BF16) i 3.5-1B | Slabi na srpskom (0,419 i 0,420) |
| [Nemotron-3.5-Embed-8B](https://huggingface.co/nvidia/Nemotron-3.5-Embed-8B-BF16) (10/2026) | Najbolji rezultat (0,635), ali 8,4B parametara traži jači GPU. Licenca OpenMDW 1.1 |
| [Harrier 27B](https://huggingface.co/microsoft/harrier-oss-v1-27b) | 0,625, ali je prevelik za naš hardver |

### Memorija i CPU

Procjena same težine modela (parametri × bajtovi po parametru), bez radne memorije:

| Model | float16 | Kvantizovano | Na 8 GB VRAM-a |
|---|---|---|---|
| BGE-M3, Arctic | oko 1,1 GB | – | Da |
| Qwen3-4B | [8,05 GB](https://huggingface.co/Qwen/Qwen3-Embedding-4B-GGUF/tree/main) | Q8: 4,3 GB; Q4: 2,5 GB | Samo kvantizovan |
| Qwen3-8B | oko 15 GB | Q4: 4,7 GB; Q8: 8,0 GB | Samo Q4 |

Svi navedeni modeli mogu da rade i na CPU-u. Brzina na CPU-u nije mjerena. Tokom rada na CPU-u se obrađuje samo jedan kratak upit, a skupo je indeksiranje dokumenata.

## Dokazi za srpski

### 1. NanoBEIR-sr: najjači direktan dokaz

- [NanoBEIR-sr](https://huggingface.co/datasets/Serbian-AI-Society/NanoBEIR-sr) je srpski prevod 13 engleskih retrieval zadataka, sa po oko 50 upita. Pregledani uzorci su na **latinici, ekavica**.
- Mjerenja su iz projekta [HAKARI-Bench](https://huggingface.co/datasets/hakari-bench/results), koji sve modele testira istim kodom. Prosjeke i intervale sam izračunao iz njegovih sirovih rezultata.
- Za BGE-M3 (0,555), Arctic (0,567) i mE5-large (0,522) isti rezultati, uz zaokruživanje, objavljeni su i u [radu o Bekko modelima](https://arxiv.org/html/2607.25180v1). Autor rada je i autor HAKARI-Bencha.
- BM25 ima 0,396, znatno manje od većine dense modela. To ne znači da je keyword pretraga suvišna, jer ovaj skup ne mjeri identifikatore.

Ograničenja: prevod je mašinski, domen nije pravni ni softverski, a intervali su računati na samo 13 zadataka. Razlike ispod oko 0,03 ne treba tumačiti kao stvarnu prednost.

### 2. MTEB: srpski i hrvatski podskupovi

nDCG@10 iz [zvaničnog repozitorijuma MTEB rezultata](https://github.com/embeddings-benchmark/results):

| Model | Wikipedia, srpski | Belebele, srpski (ćirilica) | Belebele, hrvatski | Srpski upit → engleski tekst | Engleski upit → srpski tekst |
|---|---|---|---|---|---|
| Qwen3-Embedding-8B | 0,920 | 0,983 | 0,985 | 0,990 | 0,981 |
| Qwen3-Embedding-4B | 0,913 | 0,940 | 0,946 | 0,953 | 0,924 |
| Arctic L v2.0 | 0,914 | 0,935 | 0,927 | 0,900 | 0,888 |
| **BGE-M3** | 0,902 | 0,935 | 0,937 | 0,916 | 0,908 |
| pplx-embed-v1-0.6B | 0,907 | 0,922 | 0,931 | 0,930 | 0,838 |
| EmbeddingGemma 2 | 0,879 | 0,871 | 0,870 | 0,899 | 0,821 |
| Harrier 0.6B | 0,825 | 0,860 | 0,896 | 0,918 | 0,810 |
| Qwen3-Embedding-0.6B | 0,860 | 0,851 | 0,856 | 0,880 | 0,750 |
| gemini-embedding-001 (cloud) | 0,945 | 0,963 | 0,964 | 0,964 | 0,951 |
| text-embedding-3-large (cloud) | 0,888 | 0,914 | 0,934 | 0,953 | 0,898 |

Pouka: BGE-M3 dobro radi i na ćirilici i između jezika, što je bitno za kasnije faze. Rezultati su visoki i zbijeni, pa slabo razdvajaju najbolje modele. Rezultate u MTEB mogu dostaviti i sami proizvođači.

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

## Cloud opcije

| Model | Cijena za 1M tokena | Dimenzije | NanoBEIR-sr | Izvor cijene |
|---|---|---|---|---|
| Gemini Embedding 2 | 0,20 USD; batch 0,10 | 3072, može 128–3072 | **0,589** | [Google](https://aistudio.google.com/docs/pricing) |
| OpenAI text-embedding-3-large | 0,13 USD | 3072 | 0,569 | [OpenAI](https://developers.openai.com/api/docs/pricing) |
| OpenAI text-embedding-3-small | 0,02 USD | 1536 | 0,491 | [OpenAI](https://developers.openai.com/api/docs/pricing) |
| Voyage 4 large / 4 / 4 lite | 0,12 / 0,06 / 0,02 USD | 1024, može 256–2048 | Nema podatka | [Voyage](https://docs.voyageai.com/docs/pricing) |
| Cohere Embed 5 Pro / Fast | 0,12 / 0,08 USD | 2048, može 256–2048 | Nema podatka | [Treća strana](https://www.eesel.ai/blog/cohere-embed-5-pricing); zvanična stranica nije prikazala cijenu |
| Mistral Embed | 0,10 USD | Nije provjereno | Nema podatka | [Mistral](https://docs.mistral.ai/inference/pricing) |

- **Cijena nije presudna.** Uz pretpostavku od 1000 tokena po stranici, 225 stranica je oko 225.000 tokena, odnosno oko 0,05 USD i po najskupljoj cijeni iz tabele.
- **Prednost nad lokalnim modelima nije dokazana.** Gemini 2 je +0,033 ispred BGE-M3, ali je interval od −0,03 do +0,09. Na istom nivou je i lokalni Qwen3-4B.
- **Besplatni Gemini nije za interne dokumente.** Google navodi da se podaci sa besplatnog nivoa koriste za poboljšanje proizvoda, a sa plaćenog ne.
- Cloud uvodi zavisnost: svaki upit ide na mrežu, a gašenje modela znači ponovno indeksiranje. Voyage to ublažava, jer su modeli serije 4 međusobno kompatibilni, uključujući lokalni voyage-4-nano.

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

- 1024 dimenzije (BGE-M3, Arctic) staju u običan `vector` i kasnije mogu dobiti HNSW indeks.
- Qwen3-4B sa 2560 dimenzija traži `halfvec` ili skraćivanje. Skraćen na 1024 na srpskom ne gubi ništa: 0,585 u oba slučaja.
- Modeli sa 4096 dimenzija (Qwen3-8B, Nemotron 8B) prelaze i granicu za `halfvec`, pa se moraju skratiti.
- Za fazu 1 indeks nije potreban, pa ograničenje još ne djeluje. Kolona `vector(1024)` ipak odgovara za sva tri kandidata.

## Plan poređenja

1. Isti chunkovi, ista pitanja i ista keyword pretraga za sva tri modela. Mijenja se samo embedding.
2. Za svaki model koristiti propisani format:
   - BGE-M3: bez prefiksa.
   - Arctic: `query: ` samo ispred pitanja.
   - Qwen3-4B: `Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:` ispred pitanja; dokument bez prefiksa.
3. Mjeriti Recall@5 i MRR, posebno za semantic i za hybrid. Hybrid može poništiti razliku među modelima.
4. Posebno gledati pitanja iz OCR dokumenata i ona sa ijekavskim oblicima.
5. Zabilježiti trajanje indeksiranja i jednog upita, na GPU-u i na CPU-u.
6. **Pravilo odluke:** od 30 pitanja 26 ima odgovor, pa jedno pitanje vrijedi oko 4 procentna poena. Model se mijenja samo ako je bolji na najmanje 3 pitanja u hybrid pretrazi. Inače ostaje BGE-M3.

Uz svaki chunk treba čuvati naziv modela, dimenziju i format prefiksa. Vektori različitih modela se ne smiju miješati.

## Ograničenja i neprovjereno

- Nijedan model nije pokrenut na našem hardveru, pa su VRAM i rad na CPU-u procjene.
- Kvalitet kvantizovanog Qwen3-4B (Q4, Q8) na srpskom nije provjeren. Rezultat 0,585 je za punu verziju.
- Nije potvrđeno da li je NaN greška prisutna u najnovijoj Ollami (0.40.25). Nije provjereno ni da li pogađa Arctic, koji ima istu osnovu.
- Cijena Cohere Embed 5 nije potvrđena na zvaničnoj stranici.
- Za Voyage, Cohere i Mistral nisam našao rezultate na srpskom, a uslove obrade podataka nisam provjeravao ni za jednog cloud ponuđača osim Googlea.
- Mogućnosti vLLM-a, Infinityja, llama.cpp-a i sentence-transformersa opisane su na osnovu opšteg poznavanja. Provjereno je samo da se aktivno razvijaju.
- Njemački nije posebno provjeren.

## Izvori

**Rezultati:** [HAKARI-Bench](https://huggingface.co/datasets/hakari-bench/results) · [NanoBEIR-sr](https://huggingface.co/datasets/Serbian-AI-Society/NanoBEIR-sr) · [MTEB rezultati](https://github.com/embeddings-benchmark/results) · [Bekko rad](https://arxiv.org/html/2607.25180v1) · [Rad o slovenskim jezicima](https://arxiv.org/html/2608.24477v2) · [SRBedding](https://huggingface.co/smartcat/SRBedding-base-v1)

**Serviranje:** [Ollama biblioteka](https://ollama.com/search?c=embedding) · [Ollama API](https://docs.ollama.com/api/embed) · prijave [16625](https://github.com/ollama/ollama/issues/16625), [15582](https://github.com/ollama/ollama/issues/15582), [13572](https://github.com/ollama/ollama/issues/13572), [11856](https://github.com/ollama/ollama/issues/11856) · [TEI](https://github.com/huggingface/text-embeddings-inference) · [TEI i BGE-M3](https://github.com/huggingface/text-embeddings-inference/pull/899) · [pgvector](https://github.com/pgvector/pgvector)

**Cijene:** [Google](https://aistudio.google.com/docs/pricing) · [OpenAI](https://developers.openai.com/api/docs/pricing) · [Voyage](https://docs.voyageai.com/docs/pricing) · [Mistral](https://docs.mistral.ai/inference/pricing) · [Cohere modeli](https://docs.cohere.com/docs/cohere-embed)

Kartice modela su povezane u uporednoj tabeli.
