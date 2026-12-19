
import html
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
MODEL = "llama3.2-1b-uncensored"

def ask_model(system_prompt, user_prompt="return some text and some python code, both must", temperature=0.2):
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": temperature
    }
    print("SENDING PAYLOAD:", json.dumps(payload, indent=2))
    response = requests.post(
        API_URL, headers=headers, json=payload, timeout=120
    )
    print("STATUS:", response.status_code)
    print("RESPONSE:", response.text)
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]  
system_prompt = """Return ONLY valid JSON with exactly two string keys:
{
    "text": "user-facing response",
    "code": "Python code"
}

Rules:
1. Always include both keys.
2. Put explanations and responses in "text".
3. Put complete, runnable Python code in "code" when requested; otherwise use an empty string.
4. Use conversation history to understand follow-up messages.
5. Never invent facts or pretend to know missing information.
6. IMPORTANT: When the user requests HTML or an HTML game, put the COMPLETE HTML source inside a single <textarea> element in the "text" field. The HTML must be displayed as editable source code, not placed in the "code" field.
7. Escape any literal </textarea> inside the HTML source as &lt;/textarea&gt; to prevent prematurely closing the textarea.
8. If the user prompt is empty, put print("Hello, world!") in "code".
9. Return valid JSON only. Escape newlines, quotes, and special characters correctly. Never use Markdown code fences."""
history = ""
my_list = []
def respond_this(user_prompt, history):
    user_prompt = f"""user prompt: {user_prompt}, previous conversation history:{history}"""
    response_ = ask_model(
        system_prompt,
        user_prompt
    )
    cleaned_response = response_.strip().replace("```json", "").replace("```", "").strip()
    print("RAW MODEL RESPONSE:", repr(cleaned_response))
    json_response = json.loads(cleaned_response)
    return json_response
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
num = 1
@app.route("/")
def home():
    global num
    user_prompt = request.args.get("answer", "")
    conversation_history = json.dumps(my_list, ensure_ascii=False, indent=2)
    try:
        response = respond_this(user_prompt,conversation_history)
        text = response["text"]
        code = response["code"]
        output = run_this(code)
    except requests.RequestException as e:
        error_detail = e.response.text if e.response is not None else str(e)
        return f"LM Studio connection error: {html.escape(error_detail)}", 500
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as e:
        return f"Model response error: {html.escape(str(e))}", 500
    my_list.append({
        "user": user_prompt,
        "text": text,
        "code": code,
        "output": output
    })
    num += 1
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
                                        <button>ASK LLAMA</button>
                </form>
                                <div class="response">
                                    <div class="label">Llama 3.2 1B</div>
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
app.run(debug=True, use_reloader=False)