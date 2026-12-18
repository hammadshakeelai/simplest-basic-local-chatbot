import json
import pathlib
import sys
from unittest.mock import MagicMock, patch

import pytest
import requests

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import SYSTEM_PROMPT, app  # noqa: E402


@pytest.fixture()
def client():
    app.config.update(TESTING=True)
    with app.test_client() as test_client:
        yield test_client


def test_index_returns_html(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "text/html" in res.content_type


def test_health_returns_ok(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json() == {"status": "ok"}


def test_chat_rejects_invalid_json(client):
    res = client.post("/api/chat", data="not-json", content_type="application/json")
    assert res.status_code == 400
    assert "error" in res.get_json()


@pytest.mark.parametrize("bad_key", ["", "   ", None, 123])
def test_chat_requires_api_key(client, bad_key):
    res = client.post("/api/chat", json={"prompt": "hi", "api_key": bad_key})
    assert res.status_code == 400
    assert "API key" in res.get_json()["error"]


@pytest.mark.parametrize("bad_prompt", ["", "   ", None, 123])
def test_chat_requires_prompt(client, bad_prompt):
    res = client.post("/api/chat", json={"prompt": bad_prompt, "api_key": "test-key-123"})
    assert res.status_code == 400
    assert "Prompt" in res.get_json()["error"]


def test_chat_rejects_oversized_prompt(client):
    res = client.post(
        "/api/chat",
        json={"prompt": "x" * 16001, "api_key": "test-key-123"},
    )
    assert res.status_code == 400
    assert "error" in res.get_json()


@pytest.mark.parametrize("bad_model", ["gemini 3.5", "../secret", "model/slash", "x" * 65])
def test_chat_rejects_invalid_model(client, bad_model):
    res = client.post(
        "/api/chat",
        json={"prompt": "hello", "api_key": "test-key-123", "model": bad_model},
    )
    assert res.status_code == 400
    assert "model" in res.get_json()["error"].lower()


def _mock_gemini_response(content, status_code=200):
    mock_resp = MagicMock()
    mock_resp.status_code = status_code
    mock_resp.json.return_value = {
        "choices": [{"message": {"content": content}}]
    }
    if status_code >= 400:
        err = requests.HTTPError(f"HTTP {status_code}", response=mock_resp)
        mock_resp.raise_for_status.side_effect = err
    else:
        mock_resp.raise_for_status.return_value = None
    return mock_resp


def test_chat_parses_clean_json_response(client):
    payload = json.dumps({"text": "Here is the code.", "code": "print(2 + 2)"})
    with patch("app.requests.post", return_value=_mock_gemini_response(payload)):
        res = client.post(
            "/api/chat",
            json={"prompt": "add 2 + 2", "api_key": "AQ.sample-key"},
        )
    assert res.status_code == 200
    assert res.get_json() == {
        "text": "Here is the code.",
        "code": "print(2 + 2)",
        "model": "gemini-3.5-flash-lite",
    }


def test_chat_strips_markdown_json_fences(client):
    fenced = '```json\n{"text": "Hello", "code": "print(\'hi\')"}\n```'
    with patch("app.requests.post", return_value=_mock_gemini_response(fenced)):
        res = client.post(
            "/api/chat",
            json={"prompt": "say hi", "api_key": "AIza-sample-key", "model": "gemini-2.5-flash"},
        )
    assert res.status_code == 200
    assert res.get_json() == {
        "text": "Hello",
        "code": "print('hi')",
        "model": "gemini-2.5-flash",
    }


def test_chat_falls_back_to_plain_text_when_non_json(client):
    with patch("app.requests.post", return_value=_mock_gemini_response("Just plain text.")):
        res = client.post(
            "/api/chat",
            json={"prompt": "explain python", "api_key": "AQ.sample-key"},
        )
    assert res.status_code == 200
    assert res.get_json() == {
        "text": "Just plain text.",
        "code": "",
        "model": "gemini-3.5-flash-lite",
    }


def test_chat_caps_history_to_last_10_turns_and_sends_bearer_token(client):
    history = [
        {
            "user": f"q{i}",
            "text": f"a{i}",
            "code": f"print({i})",
            "output": str(i),
        }
        for i in range(15)
    ]
    payload = json.dumps({"text": "Follow-up", "code": ""})
    with patch("app.requests.post", return_value=_mock_gemini_response(payload)) as mock_post:
        res = client.post(
            "/api/chat",
            json={
                "prompt": "final question",
                "api_key": "  AQ.trimmed-key  ",
                "history": history,
            },
        )

    assert res.status_code == 200
    _, kwargs = mock_post.call_args
    assert kwargs["headers"]["Authorization"] == "Bearer AQ.trimmed-key"
    sent_messages = kwargs["json"]["messages"]
    # 1 system + 10*(user+assistant) + 1 current user = 22 messages
    assert len(sent_messages) == 22
    assert sent_messages[0]["role"] == "system"
    assert sent_messages[1]["content"] == "q5"
    assert sent_messages[-1] == {"role": "user", "content": "final question"}


@pytest.mark.parametrize(
    ("upstream_status", "expected_status"),
    [
        (401, 401),
        (403, 401),
        (404, 400),
        (429, 429),
        (400, 400),
        (500, 502),
    ],
)
def test_chat_maps_upstream_http_errors_without_leaking_key(client, upstream_status, expected_status):
    secret_key = "AQ.SUPER_SECRET_USER_KEY_123"
    mock_resp = _mock_gemini_response("ignored", status_code=upstream_status)
    with patch("app.requests.post", return_value=mock_resp):
        res = client.post(
            "/api/chat",
            json={"prompt": "hi", "api_key": secret_key},
        )
    assert res.status_code == expected_status
    assert "error" in res.get_json()
    assert secret_key not in res.get_data(as_text=True)


def test_chat_maps_timeout_and_connection_errors_without_leaking_key(client):
    secret_key = "AIzaSUPER_SECRET_USER_KEY_456"
    with patch("app.requests.post", side_effect=requests.Timeout("timed out")):
        res = client.post("/api/chat", json={"prompt": "hi", "api_key": secret_key})
    assert res.status_code == 504
    assert secret_key not in res.get_data(as_text=True)

    with patch("app.requests.post", side_effect=requests.ConnectionError(f"bad {secret_key}")):
        res2 = client.post("/api/chat", json={"prompt": "hi", "api_key": secret_key})
    assert res2.status_code == 502
    assert secret_key not in res2.get_data(as_text=True)


def test_chat_handles_malformed_upstream_payload(client):
    bad_resp = MagicMock()
    bad_resp.status_code = 200
    bad_resp.raise_for_status.return_value = None
    bad_resp.json.return_value = {"unexpected": []}

    with patch("app.requests.post", return_value=bad_resp):
        res = client.post("/api/chat", json={"prompt": "hi", "api_key": "AQ.sample-key"})
    assert res.status_code == 502
    assert res.get_json() == {"error": "Unexpected response format from Gemini API."}


def test_app_ignores_server_env_gemini_key(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "server-side-env-secret")
    res = client.post("/api/chat", json={"prompt": "hello"})
    assert res.status_code == 400
    assert "API key" in res.get_json()["error"]


def test_system_prompt_describes_html_and_pyodide_environment():
    lowered = SYSTEM_PROMPT.lower()
    assert "html" in lowered
    assert "<img" in lowered
    assert "pyodide" in lowered
    assert '"text"' in SYSTEM_PROMPT and '"code"' in SYSTEM_PROMPT


def test_index_renders_required_byok_and_pyodide_controls(client):
    html = client.get("/").get_data(as_text=True)
    for element_id in (
        'id="api-key-input"',
        'id="toggle-key-btn"',
        'id="remember-key-checkbox"',
        'id="clear-key-btn"',
        'id="model-select"',
        'id="custom-model-input"',
        'id="prompt-input"',
        'id="ask-btn"',
        'id="clear-history-btn"',
        'id="html-sandbox-frame"',
    ):
        assert element_id in html
    assert 'sandbox="allow-scripts"' in html
    assert "allow-same-origin" not in html
    assert "https://cdn.jsdelivr.net/npm/dompurify@3.5.1/dist/purify.min.js" in html
    assert "https://cdn.jsdelivr.net/pyodide/v0.29.5/full/pyodide.js" in html


def test_frontend_js_renders_sanitized_html_and_sandboxed_interactive_html():
    js_src = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    assert "DOMPurify.sanitize" in js_src
    assert "responseTextEl.innerHTML = DOMPurify.sanitize" in js_src
    assert "codeBlockEl.innerHTML" not in js_src
    assert "outputBlockEl.innerHTML" not in js_src
    assert "htmlSandboxFrame.srcdoc" in js_src
    assert ".textContent" in js_src
    assert "https://cdn.jsdelivr.net/pyodide/v0.29.5/full/" in js_src


def test_no_hardcoded_api_keys_in_vercel_app():
    import re

    pat = re.compile(r"(AQ\.[A-Za-z0-9_\-\.]{5,}|AIza[0-9A-Za-z_\-]{15,}|sk-[A-Za-z0-9_\-]{15,})")
    for path in ROOT.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts and ".pytest_cache" not in path.parts:
            if path == pathlib.Path(__file__).resolve():
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            assert not pat.search(text), f"Found key-like pattern in {path}"


