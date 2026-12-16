# -*- coding: utf-8 -*-
"""Tests for the zero-dependency AI fallback module."""

import json
import urllib.error

import pytest

from thefuck.ai import fallback
from thefuck.ai.fallback import (
    AIError,
    _build_payload,
    _extract_correction,
    get_ai_correction,
    get_endpoint,
    is_ai_enabled,
)
from thefuck.types import Command


@pytest.fixture
def command():
    return Command('git brunch', "git: 'brunch' is not a git command.")


@pytest.fixture
def ai_env(monkeypatch):
    monkeypatch.setenv('TF_AI_FALLBACK',
                       'http://localhost:9999/v1/chat/completions')
    monkeypatch.delenv('TF_AI_MODEL', raising=False)
    monkeypatch.delenv('TF_AI_API_KEY', raising=False)


class _FakeResponse:
    def __init__(self, payload):
        self._body = json.dumps(payload).encode('utf-8')

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class TestConfiguration:
    def test_disabled_by_default(self, monkeypatch):
        monkeypatch.delenv('TF_AI_FALLBACK', raising=False)
        assert get_endpoint() is None
        assert not is_ai_enabled()

    def test_enabled_by_env(self, ai_env):
        assert is_ai_enabled()
        assert get_endpoint().endswith('/v1/chat/completions')

    def test_empty_env_disables(self, monkeypatch):
        monkeypatch.setenv('TF_AI_FALLBACK', '   ')
        assert not is_ai_enabled()
        assert get_ai_correction(Command('git brunch', '')) is None


class TestPayload:
    def test_payload_shape(self, ai_env):
        payload = _build_payload('git brunch', 'not a git command')
        assert payload['temperature'] == 0.1
        assert payload['max_tokens'] == 128
        assert payload['stream'] is False
        assert payload['messages'][0]['role'] == 'system'
        assert 'git brunch' in payload['messages'][1]['content']
        assert 'not a git command' in payload['messages'][1]['content']

    def test_model_omitted_when_empty(self, ai_env, monkeypatch):
        monkeypatch.delenv('TF_AI_MODEL', raising=False)
        payload = _build_payload('x', 'y')
        assert 'model' not in payload

    def test_model_set_from_env(self, ai_env, monkeypatch):
        monkeypatch.setenv('TF_AI_MODEL', 'qwen2.5-coder:7b')
        payload = _build_payload('x', 'y')
        assert payload['model'] == 'qwen2.5-coder:7b'

    def test_long_output_truncated(self, ai_env):
        payload = _build_payload('x', 'z' * 5000)
        assert len(payload['messages'][1]['content']) < 3000


class TestExtraction:
    def test_plain_correction(self):
        data = {'choices': [{'message': {'content': 'git branch'}}]}
        assert _extract_correction(data) == 'git branch'

    def test_code_fences_stripped(self):
        data = {'choices': [{'message': {
            'content': '```\ngit branch\n```'}}]}
        assert _extract_correction(data) == 'git branch'

    def test_quotes_stripped(self):
        data = {'choices': [{'message': {'content': '"git branch"'}}]}
        assert _extract_correction(data) == 'git branch'

    def test_malformed_raises(self):
        with pytest.raises(AIError):
            _extract_correction({'error': 'nope'})
        with pytest.raises(AIError):
            _extract_correction({})


class TestGetCorrection:
    def test_returns_none_when_disabled(self, monkeypatch, command):
        monkeypatch.delenv('TF_AI_FALLBACK', raising=False)
        assert get_ai_correction(command) is None

    def test_returns_correction(self, ai_env, monkeypatch, command):
        payload = {'choices': [{'message': {'content': 'git branch'}}]}
        monkeypatch.setattr(fallback.urllib.request, 'urlopen',
                            lambda *a, **kw: _FakeResponse(payload))
        assert get_ai_correction(command) == 'git branch'

    def test_unsure_returns_none(self, ai_env, monkeypatch, command):
        payload = {'choices': [{'message': {'content': 'UNSURE'}}]}
        monkeypatch.setattr(fallback.urllib.request, 'urlopen',
                            lambda *a, **kw: _FakeResponse(payload))
        assert get_ai_correction(command) is None

    def test_same_command_returns_none(self, ai_env, monkeypatch, command):
        payload = {'choices': [{'message': {'content': command.script}}]}
        monkeypatch.setattr(fallback.urllib.request, 'urlopen',
                            lambda *a, **kw: _FakeResponse(payload))
        assert get_ai_correction(command) is None

    def test_connection_error_returns_none(self, ai_env, monkeypatch,
                                            command):
        def _boom(*args, **kwargs):
            raise urllib.error.URLError('connection refused')

        monkeypatch.setattr(fallback.urllib.request, 'urlopen', _boom)
        assert get_ai_correction(command) is None

    def test_http_error_returns_none(self, ai_env, monkeypatch, command):
        def _boom(*args, **kwargs):
            raise urllib.error.HTTPError(
                args[0] if args else 'url', 500, 'boom', {}, None)

        monkeypatch.setattr(fallback.urllib.request, 'urlopen', _boom)
        assert get_ai_correction(command) is None

    def test_non_json_response_returns_none(self, ai_env, monkeypatch,
                                             command):
        class _BadResponse:
            def read(self):
                return b'not json'

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        monkeypatch.setattr(fallback.urllib.request, 'urlopen',
                            lambda *a, **kw: _BadResponse())
        assert get_ai_correction(command) is None

    def test_request_uses_post_and_json(self, ai_env, monkeypatch,
                                         command):
        captured = {}

        class _FakeRequest:
            def __init__(self, url, data=None, headers=None, method=None):
                captured['url'] = url
                captured['data'] = data
                captured['headers'] = headers
                captured['method'] = method

        payload = {'choices': [{'message': {'content': 'git branch'}}]}
        monkeypatch.setattr(fallback.urllib.request, 'Request', _FakeRequest)
        monkeypatch.setattr(fallback.urllib.request, 'urlopen',
                            lambda *a, **kw: _FakeResponse(payload))
        assert get_ai_correction(command) == 'git branch'
        assert captured['method'] == 'POST'
        assert json.loads(captured['data'].decode('utf-8'))['messages']

    def test_api_key_header(self, ai_env, monkeypatch, command):
        monkeypatch.setenv('TF_AI_API_KEY', 'secret')
        captured = {}

        class _FakeRequest:
            def __init__(self, url, data=None, headers=None, method=None):
                captured['headers'] = headers

        monkeypatch.setattr(fallback.urllib.request, 'Request', _FakeRequest)
        payload = {'choices': [{'message': {'content': 'x'}}]}
        monkeypatch.setattr(fallback.urllib.request, 'urlopen',
                            lambda *a, **kw: _FakeResponse(payload))
        get_ai_correction(command)
        assert captured['headers']['Authorization'] == 'Bearer secret'


class TestEndpointSchemeValidation:
    """Security hardening: only http(s) endpoints are allowed, so a
    malicious `TF_AI_FALLBACK` cannot make urlopen read local files
    (`file://`) or use other protocols."""

    @pytest.mark.parametrize('endpoint', [
        'file:///etc/passwd',
        'ftp://localhost/completions',
        'gopher://localhost:70/0',
        'data:text/plain,hello',
        'not-a-url',
    ])
    def test_unsafe_scheme_disables_ai(self, monkeypatch, endpoint):
        monkeypatch.setenv('TF_AI_FALLBACK', endpoint)
        assert get_endpoint() is None
        assert not is_ai_enabled()

    def test_http_and_https_are_allowed(self, monkeypatch):
        monkeypatch.setenv(
            'TF_AI_FALLBACK', 'http://localhost:8080/v1/chat/completions')
        assert get_endpoint() \
            == 'http://localhost:8080/v1/chat/completions'
        monkeypatch.setenv(
            'TF_AI_FALLBACK', 'https://api.example.com/v1/chat/completions')
        assert get_endpoint() \
            == 'https://api.example.com/v1/chat/completions'

    def test_file_scheme_never_reaches_urlopen(self, monkeypatch, command):
        monkeypatch.setenv('TF_AI_FALLBACK', 'file:///etc/passwd')

        def _boom(*args, **kwargs):
            raise AssertionError('urlopen must not be called')

        monkeypatch.setattr(fallback.urllib.request, 'urlopen', _boom)
        assert get_ai_correction(command) is None

    def test_post_rejects_unsafe_scheme_directly(self):
        with pytest.raises(fallback.AIError):
            fallback._post('file:///etc/passwd', {}, 1)


class TestSettingsIntegration:
    def test_setting_from_thefuck_settings(self, monkeypatch, ai_env):
        monkeypatch.delenv('TF_AI_FALLBACK', raising=False)
        from thefuck.conf import settings
        settings['ai_fallback'] = 'http://example.com/v1/chat/completions'
        try:
            assert is_ai_enabled()
        finally:
            settings.pop('ai_fallback', None)