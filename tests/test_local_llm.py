"""Local-model plumbing: no Ollama, no database, no network."""

import httpx
import pytest

import local_llm
from api import observability


def test_embed_adds_prefix_and_checks_dimension(monkeypatch):
    seen = {}

    def fake_post(url, json, timeout):
        seen["url"], seen["json"] = url, json
        return httpx.Response(200, json={"embeddings": [[0.0] * local_llm.EMBED_DIM]},
                              request=httpx.Request("POST", url))

    monkeypatch.setattr(local_llm.httpx, "post", fake_post)
    out = local_llm.embed(["hello"], kind="query")
    assert len(out[0]) == local_llm.EMBED_DIM
    assert seen["url"].endswith("/api/embed")
    assert seen["json"]["input"][0] == local_llm.QUERY_PREFIX + "hello"


def test_wrong_dimension_fails_loudly(monkeypatch):
    def fake_post(url, json, timeout):
        return httpx.Response(200, json={"embeddings": [[0.0] * 3]},
                              request=httpx.Request("POST", url))

    monkeypatch.setattr(local_llm.httpx, "post", fake_post)
    with pytest.raises(ValueError):
        local_llm.embed(["x"])


def test_tracing_is_a_noop_without_langfuse_keys(monkeypatch):
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)
    client, enabled = observability.init()
    assert enabled is False
    with client.start_as_current_observation(as_type="span", name="x") as span:
        span.update(output="ok")
        span.score_trace(name="grounding", value=1.0)
    client.flush()
