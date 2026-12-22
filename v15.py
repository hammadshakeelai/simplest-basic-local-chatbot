import html   # NEW (put with your other imports)
from flask import Flask, request
import requests, json
import sys, re
import io
import os
from dotenv import load_dotenv

# # 1. Load variables from .env into the environment
load_dotenv()
# # 2. Fetch the API key
API_KEY = os.getenv("GEMINI_API_KEY")

API_URL = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
MODEL = "gemini-3.5-flash-lite"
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
    response = requests.post(
        API_URL, headers=headers, json=payload, timeout=60
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]

system_prompt = """Return ONLY valid JSON (no markdown fences) with keys "text", "code", and "follow_up".
- "text": Reply to the user (or complete HTML if requested, with "code" set to "").
- "code": Runnable Python code (using print()) when Python or CLI execution is requested; if prompt is empty, print("Hello, world!"); else "".
- "follow_up": boolean. Set true ONLY if you need the CLI output to decide the next step or answer; otherwise false.
- Use conversation history; never invent facts.

Run CLI commands via Python using subprocess.run(..., shell=False, capture_output=True, text=True, timeout=30) with list args (e.g. ["git", "status", "-s"]), non-interactive flags, and checking returncode/stdout/stderr. Use shell=True only for pipes/redirection/builtins on trusted input. Prefer pathlib/shutil/os for basic file ops, and platform.system() for OS checks."""


history = ""
def respond_this(user_prompt,history):
    user_prompt = f"user prompt: {user_prompt}, history: {history}"
    response_ = ask_model(
                          system_prompt,
                          user_prompt
                        )
    cleaned_response = response_.strip().removeprefix("```json").removesuffix("```").strip()
    json_response = json.loads(cleaned_response)
    # response_["user_prompt"] = user_prompt 
    try:
        return json.loads(cleaned_response)
    except json.JSONDecodeError:
        fixed = re.sub(r'\\(?!["\\/bfnrtu])', r'\\\\', cleaned_response)
        return json.loads(fixed)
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
        # Fallback to 'result' variable if no stdout was captured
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
my_list = []
num = 1
@app.route("/")
def home():
    global num
    user_prompt = request.args.get("answer", "")
    while True:
        response = respond_this(user_prompt, "\n".join(my_list))   # CHANGED: pass real history
        text = response["text"]
        code = response["code"]
        output = run_this(response["code"])
        template = f"""
            "prev-message-{num}" = ["user":'{user_prompt}', "text":'{text}', "code":'{code}', "output":'{output}'],
            
        """
        my_list.append(template)    
        num += 1
        if not response.get("follow_up") or not code:
            break
        user_prompt = f"CLI output:\n{output}"
    return f"""
            {STYLE}
            <div class="wrap">
                <h2>Whats up?</h2>
                <form>
                    <input name="answer" placeholder="Ask something..." autofocus>
                    <button>ASK CLAUDE</button>
                </form>

                <div class="response">
                    <div class="label">Claude</div>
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
                    <pre>{html.escape(str(my_list))}</pre>
                </details>
            </div>
            """
if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)           # CHANGED: single call, no reloader


