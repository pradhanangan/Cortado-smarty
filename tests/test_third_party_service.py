import json

import httpx
import pytest

from src.services.third_party_service import DEFAULT_BASE_URL, DEFAULT_MODEL, ThirdPartyService


class _FakeEvent:
    def __init__(self, event_name):
        self.event_name = event_name


class _FakeStreamResponse:
    def __init__(self, status_code, lines):
        self.status_code = status_code
        self._lines = lines

    async def aiter_lines(self):
        for line in self._lines:
            yield line

    async def aread(self):
        return b"upstream error"

    def raise_for_status(self):
        raise httpx.HTTPStatusError("bad status", request=None, response=self)


class _FakeStreamContextManager:
    def __init__(self, response):
        self._response = response

    async def __aenter__(self):
        return self._response

    async def __aexit__(self, *exc_info):
        return False


class _FakeAsyncClient:
    """Stand-in for httpx.AsyncClient that records the request and returns a canned stream."""

    last_url = None
    last_payload = None

    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc_info):
        return False

    def stream(self, method, url, json):
        _FakeAsyncClient.last_url = url
        _FakeAsyncClient.last_payload = json
        return _FakeStreamContextManager(_FakeAsyncClient.response)


def _mock_client(monkeypatch, status_code=200, lines=None):
    _FakeAsyncClient.response = _FakeStreamResponse(status_code, lines or [])
    monkeypatch.setattr(httpx, "AsyncClient", _FakeAsyncClient)


def test_uses_default_base_url_and_model_when_no_env_set(monkeypatch):
    monkeypatch.delenv("OLLAMA_BASE_URL", raising=False)
    monkeypatch.delenv("OLLAMA_MODEL", raising=False)

    service = ThirdPartyService()

    assert service.base_url == DEFAULT_BASE_URL
    assert service.model == DEFAULT_MODEL


def test_reads_base_url_and_model_from_env(monkeypatch):
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://example.com")
    monkeypatch.setenv("OLLAMA_MODEL", "llama3")

    service = ThirdPartyService()

    assert service.base_url == "http://example.com"
    assert service.model == "llama3"


@pytest.mark.asyncio
async def test_generate_event_description_aggregates_streamed_chunks(monkeypatch):
    lines = [
        json.dumps({"message": {"content": "Hello "}}),
        "",  # blank line should be ignored
        "not-json",  # malformed line should be ignored
        json.dumps({"message": {"content": "world!"}}),
    ]
    _mock_client(monkeypatch, status_code=200, lines=lines)
    service = ThirdPartyService(base_url="http://fake", model="phi")

    result = await service.generate_event_description(_FakeEvent("PyCon"))

    assert result == {"content": "Hello world!"}
    assert _FakeAsyncClient.last_url == "http://fake/api/chat"
    assert _FakeAsyncClient.last_payload["model"] == "phi"


@pytest.mark.asyncio
async def test_generate_event_description_raises_on_non_200_status(monkeypatch):
    _mock_client(monkeypatch, status_code=500, lines=[])
    service = ThirdPartyService(base_url="http://fake", model="phi")

    with pytest.raises(httpx.HTTPStatusError):
        await service.generate_event_description(_FakeEvent("PyCon"))
