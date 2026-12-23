"""Tests run the real SDK against a fake LLM server, so they use no quota."""

import json
import logging
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app
from core import llm
from core.config import Settings, get_settings

build_client = llm._client.__wrapped__  # saved before any test replaces it


def completion(content: str | None, usage: dict) -> dict:
    message = {"role": "assistant", "content": content}
    return {
        "id": "x",
        "object": "chat.completion",
        "created": 0,
        "model": "test-model",
        "choices": [{"index": 0, "message": message, "finish_reason": "stop"}],
        "usage": usage,
    }


# 12 thinking tokens appear only in the total.
OK_BODY = completion(
    "09:00 Pastel de nata", {"prompt_tokens": 20, "completion_tokens": 30, "total_tokens": 62}
)


def error_body(code: int, message: str) -> dict:
    return {"error": {"code": code, "message": message, "status": "X"}}


class FakeLLM:
    def __init__(self):
        self.status, self.body, self.delay, self.requests = 200, OK_BODY, 0.0, []


@pytest.fixture
def fake_llm(monkeypatch):
    fake = FakeLLM()

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            raw = self.rfile.read(int(self.headers["Content-Length"]))
            fake.requests.append((self.path, json.loads(raw)))
            time.sleep(fake.delay)
            payload = json.dumps(fake.body).encode()
            try:
                self.send_response(fake.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
            except OSError:
                pass  # the client gave up, as the timeout test expects

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    get_settings.cache_clear()
    fake.url = f"http://127.0.0.1:{server.server_port}"
    use_client(monkeypatch, fake.url)
    yield fake
    server.shutdown()
    server.server_close()
    get_settings.cache_clear()


def use_client(monkeypatch, url: str, timeout: float = 5) -> None:
    monkeypatch.setattr(get_settings(), "llm_base_url", url)
    monkeypatch.setattr(get_settings(), "llm_timeout_seconds", timeout)
    # Build the client with the app's own code, so its retry setting is tested.
    client = build_client()
    monkeypatch.setattr(llm, "_client", lambda: client)


@pytest.fixture
def api(fake_llm):
    with TestClient(app) as client:
        yield client


def test_returns_plan_tokens_and_time(api, fake_llm, caplog):
    caplog.set_level(logging.INFO, logger="trip_planner.llm")
    response = api.post("/plan-day", json={"city": " Lisbon ", "interests": ["food", "art"]})

    assert response.status_code == 200
    body = response.json()
    assert body["plan"] == "09:00 Pastel de nata"
    assert body["input_tokens"] == 20
    assert body["output_tokens"] == 42  # 30 of text + 12 of thinking
    assert body["ms"] >= 0

    [(path, sent)] = fake_llm.requests
    assert path == "/chat/completions"
    assert sent["model"] == "test-model"
    system, user = sent["messages"]
    assert system["role"] == "system" and "travel planner" in system["content"]
    assert user == {"role": "user", "content": "City: Lisbon. Interests: food, art."}

    [line] = [r.getMessage() for r in caplog.records if r.name == "trip_planner.llm"]
    assert "input_tokens=20 output_tokens=42" in line


@pytest.mark.parametrize(
    ("status", "message", "expected", "hint"),
    [
        (400, "API key not valid. Please pass a valid API key.", 502, "LLM_API_KEY"),
        (403, "Permission denied", 502, "LLM_API_KEY"),
        (404, "models/x is not found", 502, "LLM_MODEL"),
        (429, "Quota exceeded", 429, "quota"),
        (400, "Something else", 502, "rejected the request"),
        (503, "Overloaded", 502, "had an error"),
    ],
)
def test_provider_errors_are_clean_and_not_retried(api, fake_llm, status, message, expected, hint):
    fake_llm.status, fake_llm.body = status, error_body(status, message)
    response = api.post("/plan-day", json={"city": "Lisbon"})
    assert response.status_code == expected
    assert hint in response.json()["detail"]
    assert len(fake_llm.requests) == 1


def test_timeout_returns_504(api, fake_llm, monkeypatch):
    fake_llm.delay = 1
    use_client(monkeypatch, fake_llm.url, timeout=0.2)
    assert api.post("/plan-day", json={"city": "Lisbon"}).status_code == 504


def test_unreachable_provider_returns_502(api, monkeypatch):
    use_client(monkeypatch, "http://127.0.0.1:1")
    response = api.post("/plan-day", json={"city": "Lisbon"})
    assert response.status_code == 502
    assert "reach" in response.json()["detail"]


def test_empty_answer_returns_502(api, fake_llm):
    fake_llm.body = completion(
        None, {"prompt_tokens": 20, "completion_tokens": 0, "total_tokens": 20}
    )
    assert api.post("/plan-day", json={"city": "Lisbon"}).status_code == 502


@pytest.mark.parametrize(
    "bad", [{}, {"city": "  "}, {"city": "x" * 101}, {"city": "Lisbon", "interests": ["a"] * 11}]
)
def test_bad_input_never_reaches_the_llm(api, fake_llm, bad):
    assert api.post("/plan-day", json=bad).status_code == 422
    assert fake_llm.requests == []


def test_old_key_name_still_works(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "old-key")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    assert Settings(_env_file=None).llm_api_key.get_secret_value() == "old-key"


def test_empty_key_is_rejected(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_settings_errors_do_not_leak_the_key(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "super-secret")
    monkeypatch.delenv("LLM_MODEL", raising=False)
    with pytest.raises(ValidationError) as caught:
        Settings(_env_file=None)
    assert "llm_model" in str(caught.value)
    assert "super-secret" not in str(caught.value)
