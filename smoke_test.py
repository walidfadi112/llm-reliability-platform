"""
Smoke test: is Ollama up, are both models pulled, do they answer?
No API key involved.   Run:  python smoke_test.py
"""
import httpx
from litellm import completion

from local_llm import CHAT_MODEL, EMBED_DIM, EMBED_MODEL, OLLAMA_BASE_URL, chat_kwargs, embed


def main():
    try:
        tags = httpx.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5).json()["models"]
    except Exception as e:
        raise SystemExit(f"❌ Ollama not reachable at {OLLAMA_BASE_URL} ({type(e).__name__}). Start it: `ollama serve`")
    names = [m["name"] for m in tags]
    print("Installed models:", ", ".join(names) or "(none)")

    vec = embed(["hello world"], kind="query")[0]
    print(f"✅ Embeddings  {EMBED_MODEL}: {len(vec)} dims (expected {EMBED_DIM})")

    r = completion(model=CHAT_MODEL, max_tokens=20,
                   messages=[{"role": "user", "content": "Reply with exactly: Local OK"}],
                   **chat_kwargs())
    print(f"✅ Chat        {CHAT_MODEL}: {r.choices[0].message.content.strip()}")


if __name__ == "__main__":
    main()
