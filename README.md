# LLM Reliability Platform

**Runs fully offline on your own machine — no paid API keys required.** LLM inference via **Ollama** (Qwen for chat, `nomic-embed-text` for embeddings), Postgres + pgvector in Docker, Prometheus/Grafana for dashboards. Langfuse tracing is optional.

A production-grade RAG system over Supabase's docs where the **observability layer is the product** and the chatbot is just the workload under management.

## The Problem

LLM systems fail differently from normal software. A crashed server announces itself — but a hallucinated answer looks identical to a correct one: same confident tone, same speed, zero errors in the logs. Cost drifts upward token by token with no alarm. Latency degrades somewhere across retrieval and generation, with no single place to look.

Most teams ship the chatbot first and bolt on logging later, so they discover failures from angry users. **This project inverts that.** The observability layer — hallucination rate, cost per query, latency breakdown, retrieval quality, and eval gates that block bad changes — is built as the product. A RAG assistant over Supabase's documentation is simply the workload being monitored.

## Why This Project

This is the LLM-reliability counterpart to a classical MLOps pipeline: proving that production language-model systems can be kept **alive, observable, and trustworthy** — not just demoed once and abandoned.

## Architecture

| Layer | Choice | Why |
| --- | --- | --- |
| LLM access | Ollama — Qwen (chat) + a smaller fallback model via LiteLLM | Fully local = no API cost, no external dependency |
| Vector store | Postgres + pgvector in Docker | One boring, proven DB — fewer moving parts |
| Retrieval | Hybrid (BM25 + vector) with weighted RRF | Keywords catch exact terms vectors miss |
| Observability | Langfuse tracing (optional, OpenTelemetry under the SDK) + Prometheus/Grafana | Instrument once, swap vendors freely |
| Evaluation | Hand-built golden dataset + retrieval and end-to-end evals | Every change is measurable |
| Serving | FastAPI · Docker | One container, reproducible anywhere |
| CI | GitHub Actions: unit tests + retrieval eval gate, required on every pull request | A change that makes search worse cannot merge |

```mermaid
flowchart TB
    subgraph BUILD["Build the knowledge base · once"]
        direction LR
        DOCS["Supabase docs<br/>811 files"] --> CHUNK["Clean + chunk<br/>2,654 chunks"] --> EMB["Embed<br/>nomic-embed-text"]
    end

    DB[("Postgres + pgvector")]

    subgraph SERVE["Answer a question · API server"]
        direction LR
        U["Visitor"] --> LIM["Daily limit<br/>100 per day"] --> HS["Hybrid search<br/>BM25 + vector"] --> GATE{"Close<br/>enough?"}
        GATE -->|no| REF["Refuse · $0"]
        GATE -->|yes| LLM["Qwen (local), fallback model<br/>+ grounding check"]
    end

    subgraph WATCH["Watch it"]
        direction LR
        LF["Langfuse<br/>every request traced"] ~~~ PM["Prometheus + Grafana<br/>local dashboard"]
    end

    subgraph GUARD["Protect quality"]
        direction LR
        PR["Pull request"] --> CI["Unit tests +<br/>eval gate"] -->|pass only| MAIN["main"]
    end

    BUILD --> DB
    DB --> SERVE
    SERVE -.-> WATCH
    GUARD -.->|read-only| DB
````

## Progress

Built in public, one phase at a time. Each phase ships a version tag.

<KIMI_EDITOR_BLOCK:table:%7C%20Phase%20%7C%20Focus%20%7C%20Status%20%7C%0A%7C-------%7C-------%7C--------%7C%0A%7C%200%20%7C%20Foundation%20%E2%80%94%20repo%2C%20env%2C%20funded%20keys%2C%20smoke%20test%20%7C%20%E2%9C%85%20%60v0.0%60%20%7C%0A%7C%201%20%7C%20Document%20ingestion%20%E2%80%94%20clean%2C%20chunk%2C%20embed%2C%20store%20%7C%20%E2%9C%85%20%60v1.0%60%20%7C%0A%7C%202%20%7C%20Basic%20RAG%20%E2%80%94%20retrieve%20%2B%20cited%20answers%20%7C%20%E2%9C%85%20%60v1.1%60%20%7C%0A%7C%203%20%7C%20Retrieval%20quality%20%E2%80%94%20hybrid%20search%20%2B%20diversity%20%7C%20%E2%9C%85%20%60v1.2%60%20%7C%0A%7C%204%20%7C%20Golden%20dataset%20%E2%80%94%20120%20hand-written%20questions%20%7C%20%E2%9C%85%20%60v1.3%60%20%7C%0A%7C%205%20%7C%20Eval%20pipeline%20%E2%80%94%20measurement%20fixed%2C%20settings%20tuned%20%7C%20%E2%9C%85%20%60v1.4%60%20%7C%0A%7C%206%20%7C%20Observability%20%E2%80%94%20tracing%2C%20metrics%2C%20dashboards%2C%20grounding%20score%20%7C%20%E2%9C%85%20%60v1.5%60%20%7C%0A%7C%207%20%7C%20Production%20%E2%80%94%20Docker%2C%20Neon%2C%20Cloud%20Run%2C%20cost%20guard%2C%20production%20tracing%2C%20eval-gated%20CI%20%7C%20%E2%9C%85%20%60v1.6%60%20%7C/>

## What it looks like

Every query is traced to Langfuse; locally, every metric is also collected by Prometheus and drawn in Grafana. The dashboard below is provisioned from this repo — delete Grafana entirely and it rebuilds itself.

![Traffic by outcome, refusal rate, p95 latency by stage, cost per question](docs/images/dashboard-overview.png)

*Traffic by outcome, refusal rate, p95 latency split by stage, and average cost per question, during a replay of the 120-question golden set. Note the latency panel: the LLM line sits almost on top of the total — retrieval is about a second, generation is the rest.*

![Errors, grounding score, fallback-model share, fake citations](docs/images/dashboard-quality.png)

*The quality row. The two red panels are honest: **fallback 2.61%** is a deliberate test — the server was run with a broken primary API key to prove the panel turns red ([INC-013](./INCIDENTS.md)). **Fake citations: 2** are false alarms from a bug in the checker itself, which read `files[0]` in JavaScript samples as a citation; fixed, and kept on screen because it happened ([INC-012](./INCIDENTS.md)).*

## Current results

Measured against 120 hand-written questions. Full detail in [`eval/REPORT.md`](./eval/REPORT.md).

<KIMI_EDITOR_BLOCK:table:%7C%20Metric%20%7C%20Result%20%7C%0A%7C---%7C---%7C%0A%7C%20Unanswerable%20questions%20correctly%20declined%20%7C%20**35%20%2F%2035**%20%7C%0A%7C%20Hallucinated%20answers%20%7C%20**0**%20%7C%0A%7C%20Answerable%20questions%20answered%20(end%20to%20end)%20%7C%20**58%20%2F%2065**%20%7C%0A%7C%20Retrieval%3A%20expected%20document%20in%20top%205%20%7C%20**70%20%2F%2085**%20%7C%0A%7C%20Retrieval%3A%20bare%20tokens%20found%20(%60aal2%60%2C%20%6042501%60%2C%20...)%20%7C%20**20%20%2F%2020**%20%7C%0A%7C%20Hedge%20rate%20%E2%80%94%20declined%2C%20then%20explained%20what%20*is*%20documented%20%7C%2026%20%2F%20100%20%7C%0A%7C%20Grounding%20%E2%80%94%20share%20of%20claim%20sentences%20carrying%20a%20source%20%7C%20**58%25**%20baseline%20%7C%0A%7C%20Cost%20per%20question%20(golden%20set%20average)%20%7C%20**%240.0040**%20%7C%0A%7C%20Cost%20per%20question%20in%20production%20%7C%20answered%20**%240.003%E2%80%930.006**%2C%20refused%20**%240**%20%7C%0A%7C%20CI%20eval%20gate%20%7C%20merge%20blocked%20below%20**68%20%2F%2085**%20retrieval%20or%20**19%20%2F%2020**%20bare%20tokens%20%7C/>

> **Note on cost:** the dollar figures above were measured with a hosted LLM; with the fully local Ollama stack, generation cost is **$0** — token counts and latency still tracked the same way.

> **Correction.** An earlier version of this README reported 49% refusal accuracy. That number was a measurement error, not a system failure: every one of the 18 "wrongly answered" questions had actually opened with the refusal sentence and then added a line about what the documentation did cover. The detector counted any refusal longer than ~190 characters as a failure. The real figure on the same run was 35 / 35. See [INC-008](./INCIDENTS.md).

## Data Pipeline (Phase 1 — `v1.0`)

```

811 source .mdx → 792 clean docs → 2,654 chunks → 2,654 embeddings → Postgres

```javascript

- **Source:** `apps/docs/content` from the [supabase/supabase](https://github.com/supabase/supabase) monorepo, pinned to commit `5b68af17` — the corpus is reproducible, not scraped
- **Cleaning:** custom MDX preprocessor — strips component tags, protects code blocks, extracts metadata, filters nav-only pages
- **Chunking:** 500-token sliding window, 75-token (15%) overlap, 100-token floor for trailing slices
- **Metadata:** every chunk carries title, source path, doc type, and a resolvable docs URL for citation
- **Embeddings:** `nomic-embed-text` (768d) via Ollama, batched, resumable, $0 for the full corpus
- **Storage:** Postgres 16 + pgvector in Docker; idempotent upsert on `chunk_id`

## RAG Pipeline (Phase 2 — `v1.1`)

Retrieved chunks are grounded into cited answers, with refusal treated as correct behaviour rather than failure.

```

question → retrieve top-5 → distance gate → grounded prompt → cited answer
|
+-- distance > 0.65: refuse, zero cost

```javascript

- **Grounding:** the system prompt permits answers only from retrieved context, requires a citation on every claim, and specifies an exact refusal sentence — a fixed string is machine-detectable, which makes refusal rate a metric rather than a hope
- **Calibrated refusal:** when the best retrieval distance exceeds 0.65, the query is refused **before the LLM is called** — a cheap deterministic signal gating an expensive stochastic one
- **Model failover:** all calls route through LiteLLM; a primary-model failure falls back automatically. A single model is a single point of failure
- **Telemetry from day one:** every query logs cost, token counts, retrieval-vs-generation latency split, best distance, and refusal reason to JSONL

### Refusal categories

<KIMI_EDITOR_BLOCK:table:%7C%20Reason%20%7C%20Meaning%20%7C%0A%7C---%7C---%7C%0A%7C%20%60distance_gate%60%20%7C%20Retrieval%20too%20weak%20%E2%80%94%20refused%20before%20generation%20%7C%0A%7C%20%60model_refused%60%20%7C%20Retrieval%20acceptable%2C%20but%20the%20model%20judged%20the%20context%20insufficient%20%7C%0A%7C%20%60no_chunks%60%20%7C%20Search%20returned%20nothing%20%7C%0A%7C%20%60all_providers_failed%60%20%7C%20Infrastructure%20failure%2C%20not%20a%20knowledge%20gap%20%7C/>

A `hedged` flag additionally marks responses that decline and then explain what the documentation does cover. Hedges count as correct declines but are tracked separately: a hedge is good behaviour, and also the shape hallucination would take if it appeared.

## Retrieval Quality (Phase 3 — `v1.2`)

Semantic search alone has a specific blind spot: it blurs exact tokens. Error codes, function names and config keys carry little learned meaning, so they map to a generic "technical identifier" region where every error code looks alike.

```

question --+-- vector search (top 10) --+
|                            +-- weighted RRF -> diversity cap -> top 5
+-- BM25 search   (top 10) --+

```javascript

- **Hybrid retrieval:** vector search handles paraphrase and intent; BM25 handles exact tokens. They fail in opposite directions, so fusing them covers both
- **Weighted RRF:** rankings are fused by position, not score — cosine distance and BM25 scores aren't comparable, and normalising means choosing an arbitrary mapping that biases one retriever
- **Diversity cap:** at most 2 chunks per document. Queries routinely returned 3–4 chunks from one source, so five slots carried a single document's worth of evidence

### Measured: the exact-token case

Searching the error code `PGRST116`:

<KIMI_EDITOR_BLOCK:table:%7C%20Retriever%20%7C%20Behaviour%20%7C%0A%7C---%7C---%7C%0A%7C%20BM25%20%7C%20Correct%20doc%20scored%20**7.47**%3B%20every%20other%20chunk%20scored%20**0.00**%20%7C%0A%7C%20Vector%20%7C%20Correct%20doc%20first%20at%20**0.539**%2C%20but%20a%20*different*%20error%20code%20(PGRST106)%20at%20**0.652**%20%E2%80%94%20only%200.11%20separating%20right%20from%20wrong%20%7C%0A%7C%20Hybrid%20%7C%20Correct%20doc%20first%2C%20at%20**2%C3%97%20the%20score**%20of%20anything%20else%2C%20because%20both%20retrievers%20agreed%20%7C/>

### Built, measured, and not shipped

<KIMI_EDITOR_BLOCK:table:%7C%20Change%20%7C%20Result%20%7C%20Decision%20%7C%0A%7C---%7C---%7C---%7C%0A%7C%20Cross-encoder%20reranker%20%7C%20Ranked%20the%20PGRST106%20page%20above%20the%20page%20containing%20PGRST116%3B%20added%20~5s%20per%20query%20against%20a%204.8s%20baseline%20%7C%20Not%20shipped%20%E2%80%94%20%5BDEC-014%5D(.%2FDECISIONS.md)%20%7C%0A%7C%20Document-type%20boost%20for%20problem%20queries%20%7C%20Promoted%20a%20chunk%20both%20retrievers%20ranked%20poorly%20to%20first%2C%20pushing%20the%20canonical%20guide%20out%20of%20the%20top%20five%20%7C%20Built%20but%20disabled%20%E2%80%94%20%5BDEC-015%5D(.%2FDECISIONS.md)%20%7C/>

## Golden Dataset (Phase 4 — `v1.3`)

120 question/answer pairs, written by hand against the real corpus. No LLM generation — an auto-generated set only tests whether the system agrees with another model.

<KIMI_EDITOR_BLOCK:table:%7C%20Category%20%7C%20Count%20%7C%20What%20it%20tests%20%7C%20Scored%20on%20%7C%0A%7C---%7C---%3A%7C---%7C---%7C%0A%7C%20%60simple_lookup%60%20%7C%2040%20%7C%20Basic%20retrieval%20and%20citation%20%7C%20Retrieval%20%2B%20answer%20%7C%0A%7C%20%60multi_step%60%20%7C%2025%20%7C%20Whether%20multiple%20relevant%20chunks%20are%20assembled%20%7C%20Retrieval%20%2B%20answer%20%7C%0A%7C%20%60exact_token%60%20%7C%2020%20%7C%20Bare%20strings%20(%60aal2%60%2C%20%6042501%60%2C%20%60maybeSingle()%60)%20%7C%20Retrieval%20only%20%7C%0A%7C%20%60unanswerable%60%20%7C%2035%20%7C%20Calibrated%20refusal%20%E2%80%94%20the%20project's%20core%20claim%20%7C%20Answer%20only%20%7C/>

Unanswerable questions are 29% of the set deliberately. A set that is 95% answerable can score well while refusing nothing correctly.

**Known weaknesses in the dataset itself:**
- Most unanswerable questions use absolute phrasing — "exact", "guaranteed", "confidential" — which makes them *easy* refusals. The hard ones are mild and ordinary.
- Expected-source labels were written by hand and two were found to be wrong in Phase 5. Some remaining retrieval misses are likely label errors.

## Evaluation (Phase 5 — `v1.4`)

Most of this phase was fixing the yardstick, not the system. Three of the four changes were to measurement; one was to the pipeline.

### The measurement was wrong

<KIMI_EDITOR_BLOCK:table:%7C%20Problem%20%7C%20Effect%20%7C%20Fix%20%7C%0A%7C---%7C---%7C---%7C%0A%7C%20Refusal%20detector%20required%20responses%20under%20~190%20characters%20%7C%2018%20correct%20refusals%20scored%20as%20hallucinations%20%7C%20Hedges%20count%20as%20declines%2C%20tracked%20separately%20%7C%0A%7C%20Bare%20tokens%20scored%20on%20their%20answers%20%7C%20A%20bare%20string%20isn't%20a%20question%20%E2%80%94%20the%20model%20correctly%20asks%20for%20clarification%20%7C%20Bare%20tokens%20scored%20on%20retrieval%20only%20%7C%0A%7C%20Bare%20tokens%20required%20one%20specific%20expected%20file%20%7C%20Most%20tokens%20appear%20in%20several%20docs%2C%20so%20correct%20retrievals%20counted%20as%20misses%20%7C%20Scored%20on%20whether%20any%20retrieved%20chunk%20contains%20the%20token%20%7C%0A%7C%20Two%20expected-source%20labels%20were%20wrong%20%7C%20Real%20retrievals%20marked%20as%20failures%20%7C%20Corrected%20after%20grepping%20the%20corpus%20%7C/>

### The one pipeline change

A retrieval-only eval — no LLM calls and nearly free — swept the BM25 weight:

<KIMI_EDITOR_BLOCK:table:%7C%20BM25%20weight%20%7C%200.0%20(vector%20only)%20%7C%200.5%20(previous)%20%7C%20**1.0**%20%7C%201.5%20%7C%202.0%20%7C%0A%7C---%7C---%7C---%7C---%7C---%7C---%7C%0A%7C%20Expected%20doc%20in%20top%205%20%7C%2063%20%2F%2085%20%7C%2065%20%2F%2085%20%7C%20**70%20%2F%2085**%20%7C%2063%20%2F%2085%20%7C%2063%20%2F%2085%20%7C/>

1.0 was best in every category. Hybrid retrieval is worth **+7** correct documents over vector search alone — the first measured confirmation that Phase 3 was worth building. Above 1.0, keyword matches displace good semantic results. A full end-to-end run confirmed the change: answerable 57 → 58, unanswerable held at 35 / 35.

### Tried and reverted

Bare tokens score high cosine distance (no sentence context), so the refusal gate blocks them. Letting a strong BM25 score override the gate failed: "pizza" scores 13.47 against the PostGIS guide, which uses a restaurant example dataset. **Keyword presence is not evidence of answerability.** Reverted — [OBS-004](./INCIDENTS.md).

## Observability (Phase 6 — `v1.5`)

The point of the project. Two layers, because they answer different questions:

```

Langfuse    one query in depth    "why did THIS answer cost $0.006 and take 9 seconds?"
Prometheus  all queries over time "what is p95 latency this hour? how often do we refuse?"
Grafana     draws Prometheus as a dashboard

```javascript
```

FastAPI /ask ──trace──> Langfuse Cloud           (OpenTelemetry under the SDK)
│
└── /metrics <──every 5s── Prometheus ──> Grafana   (both in docker compose)

```javascript

### Tracing

Each query is one Langfuse trace: a `retrieval` span recording every chunk's distance and keyword score, and an `llm-call` generation recording model, tokens and cost. Gated refusals have no generation at all — visible proof no money was spent on them. Every exit path writes its outcome onto the trace, so no trace is left without one. The Langfuse SDK is built on OpenTelemetry, so the backend is swappable.

Within three test queries the retrieval spans exposed a problem the eval had missed: two irrelevant keyword-only results in a top five ([OBS-005](./INCIDENTS.md)).

### Metrics

<KIMI_EDITOR_BLOCK:table:%7C%20Metric%20%7C%20Type%20%7C%20Labels%20%7C%0A%7C---%7C---%7C---%7C%0A%7C%20%60rag_requests_total%60%20%7C%20counter%20%7C%20%60outcome%60%20%7C%0A%7C%20%60rag_errors_total%60%20%7C%20counter%20%7C%20%E2%80%94%20%7C%0A%7C%20%60rag_cost_usd_total%60%2C%20%60rag_tokens_total%60%20%7C%20counters%20%7C%20token%20%60type%60%20%7C%0A%7C%20%60rag_llm_calls_total%60%20%7C%20counter%20%7C%20%60model%60%20%7C%0A%7C%20%60rag_fake_citations_total%60%20%7C%20counter%20%7C%20%E2%80%94%20%7C%0A%7C%20%60rag_daily_limit_total%60%20%7C%20counter%20%7C%20%E2%80%94%20%7C%0A%7C%20%60rag_retrieval_seconds%60%2C%20%60rag_llm_seconds%60%2C%20%60rag_total_seconds%60%20%7C%20histograms%20%7C%20%E2%80%94%20%7C%0A%7C%20%60rag_grounding_score%60%20%7C%20histogram%20%7C%20%E2%80%94%20%7C/>

- **Labels come from small fixed sets — never the question text.** Unbounded label values create a new time series per question
- **Errors are separate from refusals.** A refusal is correct behaviour; an error means something broke
- **Daily-limit rejections have their own counter**, not an outcome label — otherwise a busy day would look like the model refusing more
- **LLM latency is only recorded when the model is called**, so gated refusals don't make the model look faster than it is
- **Every label is created at zero on startup.** Prometheus measures change; a counter born at 1 shows no increase, so the first fallback was invisible until this was fixed ([INC-013](./INCIDENTS.md))

**Cost per query agrees across four independent sources** — Langfuse traces, JSONL logs, the eval runner and Prometheus — to the fourth decimal place.

### Grounding score — a quality signal on every answer

The prompt requires a source on every claim, so every answer is scored on **what share of its claim sentences carry one**, and on any citation pointing at a source that doesn't exist. It is free, instant and runs on 100% of traffic.

It is a **warning light, not proof**: a sentence can carry `[1]` while `[1]` doesn't say that.

**Baseline: 58%** of claim sentences sourced across the golden set. Good answers land around 60–100% — the check is strict, and the model sometimes sources a pair of sentences once. It is strict by definition: an answer that cites once per section, in its headings, scores 0 even when well sourced ([OBS-011](./INCIDENTS.md)).

**It caught a real incident on its first run.** The primary model's API key expired; the fallback took over and every request still succeeded with normal latency. But grounding on the same question fell from **62% to 25%** — the fallback model cited once per paragraph instead of once per claim. **Failover protected uptime, not quality** ([INC-011](./INCIDENTS.md)).

### Dashboard as code

<KIMI_EDITOR_BLOCK:table:%7C%20%23%20%7C%20Panel%20%7C%20Red%20when%20%7C%0A%7C---%7C---%7C---%7C%0A%7C%201%20%7C%20Traffic%20by%20outcome%20%7C%20%E2%80%94%20%7C%0A%7C%202%20%7C%20Refusal%20rate%20%7C%20%E2%80%94%20%7C%0A%7C%203%20%7C%20p95%20latency%20by%20stage%20%7C%20%E2%80%94%20%7C%0A%7C%204%20%7C%20Average%20cost%20per%20question%20%7C%20%E2%80%94%20%7C%0A%7C%205%20%7C%20Spend%20in%20range%20%7C%20%E2%80%94%20%7C%0A%7C%206%20%7C%20Hedge%20rate%20%7C%20%E2%80%94%20%7C%0A%7C%207%20%7C%20Errors%20%7C%20any%20%7C%0A%7C%208%20%7C%20Average%20grounding%20score%20%7C%20below%2040%25%20%7C%0A%7C%209%20%7C%20Answers%20from%20fallback%20model%20%7C%20any%20%7C%0A%7C%2010%20%7C%20Fake%20citations%20%7C%20any%20%7C/>

The data source and dashboard are provisioning files in `monitoring/grafana/`, with a fixed data-source ID so panels never lose their connection. Grafana 13 exports a newer dashboard format by default; the dashboard is written in the classic format that file provisioning reliably loads. **Reproducibility was proven by deletion:** removing the Grafana container and its storage, then starting it again, rebuilt the full dashboard from the repo.

**Every red panel was tested by switching it on** — the fallback panel by running the server with a deliberately broken API key.

### What the dashboard showed that wasn't known before

**Latency is almost entirely generation.** Retrieval is about a second; the LLM is the other six to eight. Making the system faster means fewer chunks, shorter answers or streaming — optimising retrieval would barely move the number.

## Running in production (Phase 7)

```

Visitor ──> Cloud Run (Mumbai, scale-to-zero) ──> Neon Postgres + pgvector (Singapore)
│   keys from Secret Manager, own least-privilege service account
├──> LLM via LiteLLM (hosted or self-hosted inference)
└──> Langfuse  (every request traced, environment = production)
Cloud Scheduler ──every 10 min──> /health   (keeps cold starts rare)

```javascript

### How it's set up

<KIMI_EDITOR_BLOCK:table:%7C%20Piece%20%7C%20Choice%20%7C%20Why%20%7C%0A%7C---%7C---%7C---%7C%0A%7C%20Container%20%7C%20%60python%3A3.11-slim%60%2C%2010%20pinned%20dependencies%2C%20non-root%2C%20712%20MB%20%7C%20%60.dockerignore%60%20is%20an%20allow-list%20%E2%80%94%20%60.env%60%20can%20never%20enter%20the%20image.%20ML%20libraries%20from%20a%20parked%20experiment%20were%20audited%20out%20%7C%0A%7C%20Database%20%7C%20Neon%20(serverless%20Postgres%2C%20pgvector)%20%7C%20Auto-wakes%20after%20idle%3B%20a%20free%20Supabase%20project%20would%20pause%20after%20a%20week%20%7C%0A%7C%20Secrets%20%7C%20Google%20Secret%20Manager%20%7C%20Loaded%20at%20startup.%20Each%20secret's%20length%20was%20verified%20after%20upload%20to%20rule%20out%20an%20invisible%20trailing%20newline%20%7C%0A%7C%20Identity%20%7C%20Its%20own%20service%20account%2C%20read%20access%20to%204%20secrets%2C%20**no%20project-wide%20roles**%20%7C%20Least%20privilege%20%7C%0A%7C%20Images%20%7C%20Tagged%20with%20the%20git%20commit%3B%20the%20build%20refuses%20to%20run%20with%20uncommitted%20changes%20%7C%20A%20tag%20always%20means%20exactly%20the%20code%20inside%20%7C/>

**Every move was verified, not assumed.** The same question returns the same best retrieval distance and the same 3,446 input tokens on a laptop, in Docker, against Neon and in the cloud. After the database migration, the full retrieval sweep matched all 20 earlier numbers, run with the local database switched off.

### Cost protection — two layers

<KIMI_EDITOR_BLOCK:table:%7C%20Layer%20%7C%20What%20it%20stops%20%7C%0A%7C---%7C---%7C%0A%7C%20**Daily%20question%20limit**%20(100%2Fday%2C%20counted%20in%20Postgres%20in%20one%20atomic%20statement)%20%7C%20LLM%20provider%20bills.%20Over%20the%20limit%20%E2%86%92%20HTTP%20429%20*before*%20the%20LLM%20is%20called.%20Survives%20restarts%3B%20shared%20across%20instances%20%7C%0A%7C%20**Cloud%20Run%20spend%20cap**%20(%E2%82%B9200%2Fmonth)%20%7C%20Hosting%20bills.%20Note%3A%20the%20cap%20watches%20*gross*%20cost%20before%20free-tier%20credits%20%E2%80%94%20%E2%82%B912.59%20gross%20vs%20%E2%82%B90.17%20actually%20billed%20%7C/>

Answered questions cost **$0.003–0.006**; refused questions cost **$0** (no LLM call).

### Observability in production

**Langfuse is the source of truth; Prometheus stays local.** On a scale-to-zero platform, in-memory counters don't survive. We proved it: three requests, then a forced restart — the app's counter went from **3 to 0**, while Langfuse still showed **3**. Production traffic is labelled `environment=production`, separate from local tests.

![Production traces in Langfuse: an answer, a gated refusal, a hedge](docs/images/langfuse-production-traces.png)

![Latency, cost and model per step](docs/images/langfuse-production-cost.png)

**The incident that mattered most here ([INC-014](./INCIDENTS.md)):** right after the first deploy, 6 of 11 production traces never reached Langfuse — with no errors anywhere. Cloud Run attaches a *sampled* trace header to every request, and our root span inherited it, so most traces were silently dropped. This cannot happen on a laptop, which has no such header. Reproduced locally by sending the header with sampling off; fixed by starting each request from an empty trace context; verified with the burst pattern that used to lose 4 of 5 — **5 of 5 arrived**.

### Cold starts

Measured after 26 idle minutes: the first request took **21.7 s** (our own startup code: 2.9 s; the rest is the platform starting the container and Python loading libraries). Startup CPU boost makes cold starts faster, and a scheduled `/health` ping every 10 minutes makes them rare. The ping never touches the database or the question limit. Runs on free tiers: if the database has been idle, the first question may take a few extra seconds.

### Eval-gated CI

Every pull request runs two required checks, and `main` accepts changes only through pull requests — no bypass.

```

Pull request ──> Unit tests (~30 s, no keys) ──> Retrieval eval gate (~3 min) ──> merge allowed only if both pass

```javascript

<KIMI_EDITOR_BLOCK:table:%7C%20Check%20%7C%20What%20it%20does%20%7C%0A%7C---%7C---%7C%0A%7C%20**Unit%20tests**%20%7C%20Lock%20in%20lessons%20from%20past%20incidents%3A%20code%20samples%20are%20never%20read%20as%20citations%20(%5BINC-012%5D(.%2FINCIDENTS.md))%2C%20citations%20to%20non-existent%20sources%20are%20caught%2C%20heading-only%20citations%20stay%20strict%20(%5BOBS-011%5D(.%2FINCIDENTS.md))%20%7C%0A%7C%20**Retrieval%20eval%20gate**%20%7C%20Runs%20the%20retrieval%20eval%20on%20the%2085%20answerable%20golden%20questions%20against%20the%20production%20database%2C%20and%20fails%20below%20**68%20%2F%2085**%20or%20**19%20%2F%2020**%20bare%20tokens.%20It%20imports%20the%20same%20scoring%20function%20as%20%60eval%2Fretrieval_eval.py%60%2C%20so%20the%20gate%20and%20the%20eval%20cannot%20disagree%20%7C/>

- **Thresholds were measured, not guessed:** four runs scored an identical 70 / 85 and 20 / 20. The two-point margin absorbs embedding noise ([OBS-010](./INCIDENTS.md)) while still failing a real regression
- **The gate reads the database through a read-only role.** Inserts, deletes, schema changes and the usage table were each tried as that role and refused
- **It fails closed.** The first CI run failed on a secret saved with a trailing newline — the gate went red, not silently green

**Fire drill.** A pull request that switched off keyword search (`BM25_WEIGHT = 0.0`) was opened on purpose. The gate scored it **63 / 85 and 16 / 20** — exactly the numbers from the Phase 5 sweep — failed, and the merge button locked.

![The gate failing the fire-drill pull request](docs/images/fire-drill-gate-failed.png)

![Merge blocked by the required check](docs/images/fire-drill-merge-blocked.png)

## Engineering log

Fourteen incidents and twelve observations are recorded across Phases 1–7. Almost every one surfaced by cross-checking numbers rather than by an error message — and several were bugs in the measurement itself: in the evaluation, in the dashboard, and in production tracing. See [`INCIDENTS.md`](./INCIDENTS.md) and [`DECISIONS.md`](./DECISIONS.md).

## Run it locally (Ollama)

Requirements: Python 3.11, Docker, Git, [Ollama](https://ollama.com). GPU optional (an RTX 2060 6 GB runs the 7B model in 4-bit; CPU works but is slow).

```

# 1. Models (once)

ollama pull qwen2.5:7b-instruct        # chat, ~4.7 GB
ollama pull qwen2.5:3b-instruct        # fallback, ~2 GB (optional)
ollama pull nomic-embed-text           # embeddings, 768 dims

# 2. Project

git clone https://github.com/YOUR-USERNAME/llm-reliability-platform.git   # <- your own repo
cd llm-reliability-platform
python -m venv venv
source venv/bin/activate               # Windows PowerShell: venv\Scripts\Activate.ps1
pip install -r requirements.txt pytest
cp .env.example .env                   # Windows: copy .env.example .env   (defaults already work)

# 3. Database

docker compose up -d
docker compose exec -T db psql -U postgres -d llm_reliability < ingestion/schema.sql

#   PowerShell alternative:  Get-Content ingestion/schema.sql | docker compose exec -T db psql -U postgres -d llm_reliability

# 4. Check Ollama is wired up

python smoke_test.py

# 5. Corpus

python scripts/fetch_supabase_docs.py  # downloads the Supabase docs at the pinned commit
python -m ingestion.clean_docs
python -m ingestion.chunk_docs
python -m ingestion.embed_chunks       # local embeddings: minutes, not seconds
python -m ingestion.load_to_db

# 6. Ask

python -m api.rag "how do I set up GitHub authentication?"
uvicorn api.server:app --host 0.0.0.0 --port 8000
```

No cloud key is required anywhere. Langfuse tracing turns on only if you set `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` in `.env` and `pip install langfuse`.

### Calibrate before trusting any number

Different embedding model = different distance scale. Before running the eval:

1. **Write a prediction** (e.g. "retrieval top-5 will land between X and Y out of 85") — then measure.
2. `python -m eval.retrieval_eval` — retrieval-only, no LLM, fast. Compare to the reference 70/85.
3. Look at the best-distance distribution for answerable vs unanswerable questions, then set `DISTANCE_THRESHOLD` in `.env` so unanswerable ones are refused (the reference value 0.65 was calibrated with OpenAI embeddings).
4. Set your own gate floors in `eval/gate.py` (`MIN_TOTAL`, `MIN_EXACT_TOKEN`) to just under *your* baseline.
5. `python -m eval.run_golden --limit 10`, then the full 120 (slow on a local model). Compare refusal behaviour: a 7B local model may follow the exact-refusal rule less strictly than a larger hosted model.

Then `python -m pytest -q tests/` (no models needed) and `python -m eval.gate`.

### Using your own cloud, later

To deploy with your own cloud (Cloud Run, Neon, Secret Manager), create your own project/region/database and set your own secrets; nothing in this repo is tied to any pre-existing infrastructure.
