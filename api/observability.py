"""
Optional tracing. If LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY are set (and the
`langfuse` package is installed) traces are sent to Langfuse; otherwise every
call below is a harmless no-op, so the pipeline runs with zero external services.
"""

import os
from contextlib import contextmanager


class _NoopObservation:
    def update(self, **kwargs):
        return self

    def score_trace(self, **kwargs):
        return self


class _NoopLangfuse:
    @contextmanager
    def start_as_current_observation(self, **kwargs):
        yield _NoopObservation()

    def flush(self):
        pass


def _build():
    if not (os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY")):
        return _NoopLangfuse(), False
    try:
        from langfuse import get_client
        return get_client(), True
    except ImportError:
        print("LANGFUSE keys set but `pip install langfuse` missing - tracing disabled")
        return _NoopLangfuse(), False


def init():
    """Call AFTER load_dotenv(): the Langfuse client reads its keys once."""
    return _build()
