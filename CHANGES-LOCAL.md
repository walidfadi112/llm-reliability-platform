# What changed in this local fork

| Area | Original | This fork |
|---|---|---|
| Chat LLM | Claude Haiku 4.5 (+ gpt-4o-mini fallback) | Qwen 2.5 7B via Ollama (+ Qwen 3B fallback), through LiteLLM |
| Embeddings | OpenAI text-embedding-3-small, 1536d | `nomic-embed-text`, 768d, via Ollama `/api/embed` |
| Schema | `VECTOR(1536)` | `VECTOR(768)` (edit with `EMBED_DIM` + schema.sql if you change model) |
| Tracing | Langfuse required | Optional (`api/observability.py`, no-op without keys) |
| Cost | Haiku prices | 0 (local) |
| CI | tests + eval gate on Neon | tests only; run `python -m eval.gate` locally |
| Config | `.env` with 2 API keys + Neon + Langfuse | `.env` with no secret at all (see `.env.example`) |
| Docs fetch | missing from README | `scripts/fetch_supabase_docs.py` |
| Private IDs | live Cloud Run URL, author GitHub handle | removed / `YOUR-USERNAME` placeholder |

Kept untouched: golden dataset (120 questions), original eval results, REPORT.md, DECISIONS.md, INCIDENTS.md (these describe the *original* author's runs and numbers).

Not verified here (no GPU/Ollama in the build sandbox): the full pipeline end to end. Unit tests and mocked pipeline checks pass.
