import json
import re
from flask import Flask, jsonify, render_template, request
import requests

GEMINI_CHAT_URL = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
DEFAULT_MODEL = "gemini-3.5-flash-lite"
ALLOWED_MODEL_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
FENCE_START_RE = re.compile(r"^```(?:json)?\s*", re.IGNORECASE)
FENCE_END_RE = re.compile(r"\s*```$")
MAX_PROMPT_CHARS = 16000
MAX_HISTORY_TURNS = 10
REQUEST_TIMEOUT_SECONDS = 45

SYSTEM_PROMPT = (
    "You are a helpful coding, web, and general assistant running inside a dual-output web studio.\n"
    "Environment details:\n"
    '1. Always respond with valid JSON matching this exact schema: {"text": "...", "code": "..."}.\n'
    '2. The "text" field is rendered directly as HTML in the browser response panel:\n'
    "   - You may return plain text, formatted HTML (e.g. <h2>, <p>, <ul>, <table>, <img src=\"...\" alt=\"...\">), "
    "or a complete interactive HTML/CSS/JS snippet or game (including <style>, <canvas>, and <script>) when the user asks for visual elements, images, websites, or HTML games.\n"
    "   - Interactive HTML/JS runs inside a sandboxed iframe (keep any state in JS memory, not localStorage/cookies).\n"
    '   - When asked to display an image, return an <img src="..." alt="..."> tag directly inside "text".\n'
    '3. The "code" field is displayed in a separate Python code block AND automatically executed in an in-browser Python 3 (Pyodide) sandbox:\n'
    '   - Put directly runnable self-contained Python 3 standard-library code here that prints its main result to stdout, or set "code" to "" when Python execution is not needed (such as pure HTML, image display, or HTML/JS games).\n'
    '   - Never put HTML or JavaScript inside the "code" field.\n'
    "4. Use prior conversation turns when answering follow-up requests."
)

UPSTREAM_STATUS_MAP = {
    400: (400, "Gemini rejected the request. Check the model name and prompt."),
    401: (401, "Invalid or unauthorized Gemini API key. Check your key in Google AI Studio."),
    403: (401, "Invalid or unauthorized Gemini API key. Check your key in Google AI Studio."),
    404: (400, "Model not found or unavailable for this API key."),
    429: (429, "Gemini rate limit or quota exceeded. Please wait and try again."),
}

app = Flask(__name__)


class GeminiAPIError(Exception):
    """Error surfaced cleanly to the client without exposing upstream secrets."""

    def __init__(self, message, status_code):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _validate_chat_payload(payload):
    """Validate and normalize incoming /api/chat JSON payload."""
    if not isinstance(payload, dict):
        return None, ("Request body must be a JSON object.", 400)

    api_key = payload.get("api_key")
    if not isinstance(api_key, str) or not api_key.strip():
        return None, ("Gemini API key is required.", 400)

    prompt = payload.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        return None, ("Prompt is required.", 400)
    if len(prompt) > MAX_PROMPT_CHARS:
        return None, (f"Prompt must be at most {MAX_PROMPT_CHARS} characters.", 400)

    model = payload.get("model")
    if model is None or model == "":
        model = DEFAULT_MODEL
    elif not isinstance(model, str) or not ALLOWED_MODEL_RE.match(model):
        return None, ("Invalid Gemini model name.", 400)

    history = payload.get("history", [])
    if not isinstance(history, list):
        history = []

    return {
        "api_key": api_key.strip(),
        "prompt": prompt.strip(),
        "model": model,
        "history": history,
    }, None


def build_messages(prompt, history):
    """Build bounded chat messages from prior turns and the current user prompt."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    recent_turns = [turn for turn in history if isinstance(turn, dict)][-MAX_HISTORY_TURNS:]

    for turn in recent_turns:
        user_msg = str(turn.get("user") or "").strip()
        assistant_text = str(turn.get("text") or "").strip()
        assistant_code = str(turn.get("code") or "").strip()
        assistant_output = str(turn.get("output") or "").strip()

        if user_msg:
            messages.append({"role": "user", "content": user_msg})
        if assistant_text or assistant_code or assistant_output:
            assistant_payload = {
                "text": assistant_text,
                "code": assistant_code,
            }
            if assistant_output:
                assistant_payload["output"] = assistant_output
            messages.append({"role": "assistant", "content": json.dumps(assistant_payload)})

    messages.append({"role": "user", "content": prompt})
    return messages


def parse_model_response(raw_content):
    """Extract {'text', 'code'} strings from Gemini output, falling back to plain text."""
    if not isinstance(raw_content, str):
        return {"text": "", "code": ""}

    cleaned = raw_content.strip()
    cleaned = FENCE_START_RE.sub("", cleaned)
    cleaned = FENCE_END_RE.sub("", cleaned).strip()

    try:
        parsed = json.loads(cleaned)
    except (json.JSONDecodeError, TypeError):
        return {"text": raw_content.strip(), "code": ""}

    if not isinstance(parsed, dict):
        return {"text": raw_content.strip(), "code": ""}

    raw_text = parsed.get("text")
    raw_code = parsed.get("code")
    return {
        "text": "" if raw_text is None else str(raw_text),
        "code": "" if raw_code is None else str(raw_code),
    }


def call_gemini_chat(api_key, model, messages):
    """Forward chat completion request to Gemini using the caller's API key."""
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0.2,
    }

    try:
        response = requests.post(
            GEMINI_CHAT_URL,
            headers=headers,
            json=payload,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    except requests.Timeout as exc:
        raise GeminiAPIError("Gemini request timed out. Please try again.", 504) from exc
    except requests.HTTPError as exc:
        upstream_code = exc.response.status_code if exc.response is not None else 502
        status_code, msg = UPSTREAM_STATUS_MAP.get(
            upstream_code, (502, "Unable to reach Gemini API right now.")
        )
        raise GeminiAPIError(msg, status_code) from exc
    except requests.RequestException as exc:
        raise GeminiAPIError("Unable to reach Gemini API right now.", 502) from exc

    try:
        data = response.json()
        content = data["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise GeminiAPIError("Unexpected response format from Gemini API.", 502) from exc

    return parse_model_response(content)


@app.get("/")
def index():
    """Render the single-page Gemini BYOK chatbot interface."""
    return render_template("index.html")


@app.get("/health")
def health():
    """Return service health status for monitoring and tests."""
    return jsonify({"status": "ok"})


@app.post("/api/chat")
def chat():
    """Validate chat requests and proxy prompts to Gemini."""
    payload = request.get_json(silent=True)
    cleaned, error = _validate_chat_payload(payload)
    if error is not None:
        message, status = error
        return jsonify({"error": message}), status

    messages = build_messages(cleaned["prompt"], cleaned["history"])
    try:
        parsed = call_gemini_chat(cleaned["api_key"], cleaned["model"], messages)
    except GeminiAPIError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    return jsonify(
        {
            "text": parsed["text"],
            "code": parsed["code"],
            "model": cleaned["model"],
        }
    )


if __name__ == "__main__":
    app.run(debug=True)
