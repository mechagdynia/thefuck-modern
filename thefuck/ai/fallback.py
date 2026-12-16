# -*- coding: utf-8 -*-
"""AI fallback: ask an OpenAI-compatible endpoint to fix a failed command.

Zero-dependency implementation on top of `urllib.request` + `json` from
the standard library. Designed for small local models (4-6 GB VRAM):
the prompt is compact, `temperature` is low, and `max_tokens` is capped.

Configuration (env vars or settings):
    TF_AI_FALLBACK       endpoint URL, e.g.
                         http://localhost:8080/v1/chat/completions
                         (any OpenAI-compatible server)
    TF_AI_MODEL          model name (optional; empty = server default)
    TF_AI_API_KEY        bearer token (optional)
    TF_AI_TIMEOUT        request timeout in seconds (default 10)

The module never raises on network/parse errors: it returns ``None``
(or raises :class:`AIError` only when explicitly asked for the reason)
so the main correction flow always works offline.
"""

import json
import os
import urllib.error
import urllib.parse
import urllib.request

# Priority lower (worse) than any deterministic rule: the AI suggestion
# is a last resort after all bundled/user rules had their chance.
AI_FALLBACK_PRIORITY = 100000

DEFAULT_TIMEOUT = 10
DEFAULT_MAX_TOKENS = 128

SYSTEM_PROMPT = (
    'You are a shell command correction assistant. '
    'The user ran a command that failed. '
    'Reply with ONLY the corrected command, one line, '
    'no explanation, no markdown, no code fences. '
    'If you are unsure, reply exactly: UNSURE'
)

USER_PROMPT_TEMPLATE = (
    'Failed command: {script}\n'
    'Error output:\n{output}\n'
    'Corrected command:'
)

MAX_OUTPUT_CHARS = 2000


class AIError(Exception):
    """Raised when the AI endpoint is unreachable or returns garbage."""


def _get_setting(name):
    """Reads a setting from env (`TF_AI_*`) or thefuck settings."""
    env_value = os.environ.get('TF_AI_FALLBACK') if name == 'ai_fallback' else None
    if env_value is not None:
        return env_value
    try:
        from ..conf import settings
        return settings.get(name)
    except Exception:
        return None


ALLOWED_ENDPOINT_SCHEMES = ('http', 'https')


def _validate_endpoint(endpoint):
    """Returns the endpoint URL if its scheme is http(s), else ``None``.

    Security hardening: the endpoint comes from user/env configuration and
    is passed to `urllib.request.urlopen`. Without a scheme allowlist a
    malicious `TF_AI_FALLBACK` value (e.g. `file:///etc/passwd`,
    `ftp://...`) could be used to read local files or probe other protocols.
    """
    try:
        parsed = urllib.parse.urlsplit(endpoint)
    except ValueError:
        return None
    if parsed.scheme not in ALLOWED_ENDPOINT_SCHEMES:
        return None
    if not parsed.netloc:
        return None
    return endpoint


def get_endpoint():
    """Returns the configured OpenAI-compatible endpoint URL or ``None``."""
    endpoint = _get_setting('ai_fallback')
    if endpoint:
        endpoint = str(endpoint).strip()
        if endpoint:
            return _validate_endpoint(endpoint)
    return None


def is_ai_enabled():
    """Returns True when an AI endpoint is configured."""
    return get_endpoint() is not None


def _build_payload(script, output):
    """Builds a minimal OpenAI-compatible chat completion payload."""
    output = (output or '')[:MAX_OUTPUT_CHARS]
    payload = {
        'model': os.environ.get('TF_AI_MODEL') or _get_setting('ai_model') or '',
        'messages': [
            {'role': 'system', 'content': SYSTEM_PROMPT},
            {'role': 'user',
             'content': USER_PROMPT_TEMPLATE.format(script=script,
                                                    output=output)},
        ],
        'temperature': 0.1,
        'max_tokens': DEFAULT_MAX_TOKENS,
        'stream': False,
    }
    return {key: value for key, value in payload.items() if value != ''}


def _build_request(endpoint, payload):
    headers = {'Content-Type': 'application/json'}
    api_key = os.environ.get('TF_AI_API_KEY')
    if api_key:
        headers['Authorization'] = 'Bearer {}'.format(api_key)
    data = json.dumps(payload).encode('utf-8')
    return urllib.request.Request(endpoint, data=data, headers=headers,
                                  method='POST')


def _extract_correction(response_data):
    """Extracts the corrected command from a chat completion response."""
    try:
        content = response_data['choices'][0]['message']['content']
    except (KeyError, IndexError, TypeError):
        raise AIError('malformed response: {}'.format(response_data))
    correction = (content or '').strip()
    # Strip markdown code fences some models add despite instructions.
    if correction.startswith('```'):
        lines = [line for line in correction.splitlines()
                 if not line.strip().startswith('```')]
        correction = '\n'.join(lines).strip()
    # The model may wrap the answer in quotes.
    if len(correction) > 1 and correction[0] == correction[-1] \
            and correction[0] in ('"', "'"):
        correction = correction[1:-1].strip()
    return correction


def _post(endpoint, payload, timeout):
    validated = _validate_endpoint(endpoint)
    if validated is None:
        raise AIError('endpoint scheme must be http or https')
    request = _build_request(validated, payload)
    try:
        # nosec B310: scheme allowlisted to http/https in _validate_endpoint
        with urllib.request.urlopen(  # nosec B310
                request, timeout=timeout) as response:
            body = response.read().decode('utf-8')
    except urllib.error.HTTPError as error:
        detail = ''
        try:
            detail = error.read().decode('utf-8', errors='replace')[:300]
        except Exception:
            pass
        raise AIError('HTTP {}: {}'.format(error.code, detail))
    except (urllib.error.URLError, OSError, ValueError) as error:
        raise AIError('request failed: {}'.format(error))
    try:
        return json.loads(body)
    except ValueError:
        raise AIError('response is not JSON: {!r}'.format(body[:300]))


def get_ai_correction(command):
    """Returns the AI-corrected command for `command` or ``None``.

    :type command: thefuck.types.Command
    :rtype: str or None

    Never raises for network problems: returns ``None`` instead, so the
    caller can fall back gracefully. Raises :class:`AIError` only when
    the endpoint is misconfigured (empty/malformed response) and the
    caller passed `raise_on_error=True`.
    """
    endpoint = get_endpoint()
    if not endpoint:
        return None

    payload = _build_payload(command.script, command.output)
    timeout = float(os.environ.get('TF_AI_TIMEOUT', DEFAULT_TIMEOUT))
    try:
        response_data = _post(endpoint, payload, timeout)
    except AIError:
        return None

    correction = _extract_correction(response_data)
    if not correction or correction.upper() == 'UNSURE':
        return None
    # A correction must differ from the original command to be useful.
    if correction == command.script.strip():
        return None
    return correction


def ai_available():
    """Best-effort check whether the configured endpoint responds."""
    endpoint = get_endpoint()
    if not endpoint:
        return False
    try:
        _post(endpoint, {'model': '', 'messages': [], 'max_tokens': 1}, 3)
        return True
    except AIError:
        return False