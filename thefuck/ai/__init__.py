# -*- coding: utf-8 -*-
"""Optional AI fallback for thefuck.

Uses strictly the Python standard library (`urllib` + `json`) so the
package gains zero extra dependencies. Works with any
OpenAI-compatible `/v1/chat/completions` endpoint (llama.cpp server,
Ollama, vLLM, LM Studio, OpenAI, ...).

Enable it with the `TF_AI_FALLBACK` environment variable (a URL) or the
`ai_fallback` setting, e.g.::

    export TF_AI_FALLBACK=http://localhost:8080/v1/chat/completions

The fallback is only used when no deterministic rule matched the failed
command, and it is best-effort: any error (timeout, connection refused,
malformed response) degrades to "no correction" instead of crashing.
"""

from .fallback import AI_FALLBACK_PRIORITY, AIError, ai_available, get_ai_correction, is_ai_enabled

__all__ = [
    'AI_FALLBACK_PRIORITY',
    'AIError',
    'ai_available',
    'get_ai_correction',
    'is_ai_enabled',
]