"""Tests for the dual-credential LLM pool (no network calls)."""

import pytest

from app import llm


class _FakeCompletions:
    def __init__(self, behavior):
        self.behavior = behavior
        self.calls = 0

    def create(self, **kwargs):
        self.calls += 1
        result = self.behavior(self.calls)
        if isinstance(result, Exception):
            raise result
        return result


class _FakeClient:
    def __init__(self, behavior):
        self.chat = type("Chat", (), {"completions": _FakeCompletions(behavior)})()


class TestRedaction:
    def test_sk_key_removed(self):
        out = llm._redact("Incorrect API key provided: sk-abc123XYZ")
        assert "abc123XYZ" not in out

    def test_vck_key_removed(self):
        out = llm._redact("bad key vck_2D0Za2FpCQyoxhoguzDfgEk2wNCEFrFy")
        assert "2D0Za2FpCQyoxhoguzDfg" not in out

    def test_plain_text_unchanged(self):
        assert llm._redact("connection timed out") == "connection timed out"


class TestFallback:
    def test_second_credential_used_when_first_fails(self, monkeypatch):
        first = llm.Credential("ai_gateway", _FakeClient(lambda n: Exception("Error 401")))
        second = llm.Credential("openai", _FakeClient(lambda n: "ok-response"))
        monkeypatch.setattr(llm, "credentials", lambda: [first, second])

        response, label, errors = llm.create_chat_completion(model="m", messages=[])
        assert response == "ok-response"
        assert label == "openai"
        assert len(errors) == 1
        assert "ai_gateway" in errors[0]

    def test_first_credential_used_when_working(self, monkeypatch):
        first = llm.Credential("ai_gateway", _FakeClient(lambda n: "gateway-response"))
        second = llm.Credential("openai", _FakeClient(lambda n: "openai-response"))
        monkeypatch.setattr(llm, "credentials", lambda: [first, second])

        response, label, errors = llm.create_chat_completion(model="m", messages=[])
        assert response == "gateway-response"
        assert label == "ai_gateway"
        assert errors == []

    def test_all_fail_returns_none(self, monkeypatch):
        only = llm.Credential("ai_gateway", _FakeClient(lambda n: Exception("401")))
        monkeypatch.setattr(llm, "credentials", lambda: [only])

        response, label, errors = llm.create_chat_completion(model="m", messages=[])
        assert response is None
        assert label is None
        assert len(errors) == 1

    def test_no_credentials(self, monkeypatch):
        monkeypatch.setattr(llm, "credentials", lambda: [])
        response, label, errors = llm.create_chat_completion(model="m", messages=[])
        assert response is None and label is None and errors == []
