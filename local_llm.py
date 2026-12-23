"""
Local model settings and helpers (Ollama). One place for every model choice.

No cloud API key is needed anywhere in this project: chat goes through
LiteLLM -> Ollama, embeddings go straight to Ollama's /api/embed.

Everything is overridable from .env, see .env.example.
"""

import os

import httpx
from dotenv import load_dotenv

load_dotenv()

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")

# Chat model. Tag must exist locally: `ollama pull qwen2.5:7b-instruct`
# (~4.7 GB, fits a 6 GB GPU such as an RTX 2060 with a small context)
CHAT_MODEL = os.getenv("CHAT_MODEL", "ollama_chat/qwen2.5:7b-instruct")
# Optional second model used if the first one errors (empty = no fallback)
FALLBACK_MODEL = os.getenv("FALLBACK_MODEL", "ollama_chat/qwen2.5:3b-instruct")
# Prompt = system + 5 chunks of ~500 tokens + question  ->  ~3.5k tokens.
# Ollama's default window is often 4096: too tight, it would silently truncate.
NUM_CTX = int(os.getenv("NUM_CTX", "8192"))

# Embedding model. CHANGING IT MEANS RE-EMBEDDING and, if the size differs,
# editing VECTOR(...) in ingestion/schema.sql (nomic-embed-text = 768, bge-m3 = 1024).
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
EMBED_DIM = int(os.getenv("EMBED_DIM", "768"))
# nomic-embed-text was trained with task prefixes; other models usually want none.
_nomic = EMBED_MODEL.startswith("nomic-embed-text")
DOC_PREFIX = os.getenv("EMBED_DOC_PREFIX", "search_document: " if _nomic else "")
QUERY_PREFIX = os.getenv("EMBED_QUERY_PREFIX", "search_query: " if _nomic else "")


def chat_kwargs():
    """Extra arguments for litellm.completion when talking to Ollama."""
    return {"api_base": OLLAMA_BASE_URL, "num_ctx": NUM_CTX, "temperature": 0}


def embed(texts, kind="document"):
    """Embed a list of strings with the local model. kind = 'document' or 'query'."""
    prefix = QUERY_PREFIX if kind == "query" else DOC_PREFIX
    r = httpx.post(
        f"{OLLAMA_BASE_URL}/api/embed",
        json={"model": EMBED_MODEL, "input": [prefix + t for t in texts]},
        timeout=300,
    )
    r.raise_for_status()
    vectors = r.json()["embeddings"]
    for v in vectors:
        if len(v) != EMBED_DIM:
            raise ValueError(
                f"{EMBED_MODEL} returned {len(v)} dimensions but EMBED_DIM={EMBED_DIM} "
                f"(and schema.sql VECTOR(...)) expect {EMBED_DIM}. Fix EMBED_DIM and the schema."
            )
    return vectors
