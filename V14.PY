import html
import re                                     ##!!!!!!!                                         
from flask import Flask, request
import requests, json
import sys
import io
import os
from dotenv import load_dotenv
# 1. Load environment variables
load_dotenv()
# 2. LM Studio configuration
API_KEY = "lm-studio"
API_URL = "http://localhost:1234/v1/chat/completions"
MODEL = "nvidia/nemotron-3-nano-4b"

RESPONSE_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "chat_response",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "code": {"type": "string"},
            },
            "required": ["text", "code"],
            "additionalProperties": False,
        },
    },
}


def ask_model(system_prompt, user_prompt="", temperature=0.2, messages=None):
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    if messages is None:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
    payload = {
        "model": MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": 1500,
        "response_format": RESPONSE_SCHEMA,
    }
    response = requests.post(
        API_URL, headers=headers, json=payload, timeout=120
    )
    response.raise_for_status()
    msg = response.json()["choices"][0]["message"]
    return msg.get("content") or msg.get("reasoning_content") or ""


system_prompt = """Return ONLY valid JSON (no markdown fences) with two string keys: "text" and "code".
- "text": Reply to the user. When HTML or an HTML game is requested, put the complete HTML inside here "text" nicely and set "code" to "".
- "code": Complete, runnable Python code (using print()) when Python is requested; if the user prompt is empty, use print("Hello, world!"); otherwise "".
- Use conversation history for follow-ups. Never invent facts."""

history = ""
my_list = []


def _wrap_html_in_textarea(raw_html):
    """Wrap raw HTML in a <textarea> while escaping any closing </textarea> tags."""
    safe_html = re.sub(r"</textarea>", "&lt;/textarea&gt;", raw_html, flags=re.IGNORECASE)
    return f"<textarea>{safe_html}</textarea>"


def normalize_response(data):
    """Ensure valid string fields and keep HTML displayed inside <textarea>."""
    text = str(data.get("text", "") or "")
    code = str(data.get("code", "") or "")

    # Strip accidental markdown fences inside code
    code_stripped = code.strip()
    if code_stripped.startswith("```"):
        lines = code_stripped.splitlines()
        if len(lines) >= 2 and lines[-1].strip() == "```":
            code = "\n".join(lines[1:-1]).strip()

    # If the model put HTML into "code" instead of <textarea> in "text", move it safely
    if re.search(r"<!doctype\s+html|<html\b", code, re.IGNORECASE):
        html_block = _wrap_html_in_textarea(code)
        text = f"{text}\n{html_block}".strip() if text else html_block
        code = ""
    elif "<textarea" in text.lower() and "</textarea>" not in text.lower():
        text = f"{text}</textarea>"
    elif "<textarea" not in text.lower() and re.search(r"<!doctype\s+html|<html\b", text, re.IGNORECASE):
        match = re.search(r"(<!doctype\s+html|<html\b).*", text, re.IGNORECASE | re.DOTALL)
        prefix = text[:match.start()].strip()
        html_block = _wrap_html_in_textarea(match.group(0).strip())
        text = f"{prefix}\n{html_block}".strip() if prefix else html_block

    return {"text": text, "code": code}


def _extract_json(raw_text):
    """Parse JSON even if wrapped in code fences or extra surrounding text."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start != -1 and end > start:
            return json.loads(cleaned[start:end + 1])
        raise


def respond_this(user_prompt, history):
    messages = [{"role": "system", "content": system_prompt}]
    if isinstance(history, list):
        for turn in history[-6:]:
            messages.append({"role": "user", "content": turn.get("user") or "(empty)"})
            messages.append({
                "role": "assistant",
                "content": json.dumps({"text": turn.get("text", ""), "code": turn.get("code", "")}),
            })
    elif history:
        messages.append({"role": "user", "content": f"Conversation history:\n{history}"})
        messages.append({"role": "assistant", "content": '{"text": "Understood.", "code": ""}'})

    current_prompt = user_prompt if user_prompt.strip() else "(empty prompt)"
    messages.append({"role": "user", "content": current_prompt})

    response_ = ask_model(system_prompt, messages=messages)
    print("RAW MODEL RESPONSE:", repr(response_))
    return normalize_response(_extract_json(response_))
def run_this(code):
    if not code:
        return "No code provided."
    old_stdout = sys.stdout
    new_stdout = io.StringIO()
    sys.stdout = new_stdout
    exec_globals = {}
    try:
        exec(code, exec_globals)
        output = new_stdout.getvalue()
        # Fallback to result variable
        if not output and 'result' in exec_globals:
            output = str(exec_globals['result'])
        elif not output:
            output = "Code executed successfully with no output."
        return output
    except Exception as e:
        return f"Error executing code: {e}"
    finally:
        sys.stdout = old_stdout
STYLE = """
<style>
  :root { --bg:#f5f6f8; --card:#fff; --text:#1f2430; --muted:#6b7280;
          --border:#e2e5ea; --accent:#d97757; --code-bg:#0f172a; --code-text:#e2e8f0; }
            @media (prefers-color-scheme: dark) {
    :root { --bg:#14161a; --card:#1c1f26; --text:#e6e8ec; --muted:#9aa0ab;
            --border:#2b303a; --code-bg:#0b0d12; }
  }
    * { box-sizing: border-box; }
    body { margin:0; background:var(--bg); color:var(--text);
         font-family: system-ui, -apple-system, "Segoe UI", sans-serif; line-height:1.55; }
           .wrap { max-width:760px; margin:0 auto; padding:32px 16px 64px; }
    h2 { margin:0 0 16px; font-size:1.5rem; }
    form { display:flex; gap:8px; margin-bottom:24px; }
    input[name=answer] { flex:1; padding:12px 14px; font-size:1rem; color:var(--text);
         background:var(--card); border:1px solid var(--border); border-radius:10px; outline:none; }
           input[name=answer]:focus { border-color:var(--accent); box-shadow:0 0 0 3px rgba(217,119,87,.2); }
    button { padding:12px 18px; font-size:.9rem; font-weight:600; color:#fff; cursor:pointer;
           background:var(--accent); border:0; border-radius:10px; }
             button:hover { filter:brightness(1.08); }
    .response { background:var(--card); border:1px solid var(--border);
              border-radius:12px; padding:16px 18px; margin-bottom:16px; overflow-x:auto; }
    .response textarea { width:100%; min-height:260px; padding:12px; margin-top:8px;
      font-family: ui-monospace, "Cascadia Code", Consolas, monospace; font-size:.85rem;
      background:var(--code-bg); color:var(--code-text); border:1px solid var(--border);
      border-radius:8px; resize:vertical; }
                .label { font-size:.75rem; text-transform:uppercase; letter-spacing:.06em;
           color:var(--muted); margin-bottom:6px; }
             details { background:var(--card); border:1px solid var(--border);
            border-radius:12px; margin-bottom:16px; overflow:hidden; }
              summary { cursor:pointer; padding:12px 18px; font-weight:600; list-style:none;
            display:flex; justify-content:space-between; align-items:center; }
              summary::-webkit-details-marker { display:none; }
    summary::after { content:"✕ close"; font-size:.75rem; font-weight:400; color:var(--muted); }
    details:not([open]) summary::after { content:"＋ open"; }
    details[open] summary { border-bottom:1px solid var(--border); }
    pre { margin:0; padding:14px 18px; overflow-x:auto; font-size:.875rem;
        font-family: ui-monospace, "Cascadia Code", Consolas, monospace; white-space:pre-wrap; }
          pre.code { background:var(--code-bg); color:var(--code-text); }
    pre.output { color:var(--text); }
    .debug summary { font-weight:400; color:var(--muted); font-size:.85rem; }
  </style>
"""

app = Flask(__name__)
@app.route("/")
def home():
    global num
    user_prompt = request.args.get("answer", "")
    try:

        response = respond_this(user_prompt, my_list)
        text = response["text"]
        code = response["code"]
        output = run_this(code)

    except requests.RequestException as e:
        error_detail = e.response.text if e.response is not None else str(e)
        return f"LM Studio connection error: {html.escape(error_detail)}", 500
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as e:
        return f"Model response error: {html.escape(str(e))}", 500
    
    my_list.append({"user": user_prompt,"text": text,"code": code,"output": output})
    return f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Local AI Assistant</title>
        </head>
                <body>
                    {STYLE}
                        <div class="wrap">
                            <h2>Whats up?</h2>
                                <p style="color:var(--muted);font-size:.8rem;">
                    Running locally with {html.escape(MODEL)}
                </p>
                                <form>
                    <input
                        name="answer"
                        placeholder="Ask something..."
                        autofocus
                    >
                                        <button>ASK MODEL</button>
                </form>
                                <div class="response">
                                    <div class="label">{html.escape(MODEL)}</div>
                                        {text}
                                    </div>
                                <details open>
                                    <summary>Code</summary>
                                        <pre class="code"><code>{html.escape(code)}</code></pre>
                                    </details>
                                <details open>
                                    <summary>Code Execution Result</summary>
                                        <pre class="output">{html.escape(output)}</pre>
                                    </details>
                                <details class="debug">
                                    <summary>History (debug)</summary>
                                        <pre>{html.escape(json.dumps(my_list, indent=2, ensure_ascii=False))}</pre>
                                    </details>
                            </div>
                    </body>
        </html>
        """
if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)