import html   # NEW (put with your other imports)
from flask import Flask, request
import requests, json
import sys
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

system_prompt = """return output as JSON:
{   
    "text": "text here",
    "code": "code here"
}
make sure a key of "code" and "text" both do exist in the output JSON, make the python code directly runable, if user prompt is empty print hello world
do read history and connect dots if possible and do read prev history full, if history exist this mean current message is a follow up message, if history is empty this mean current message is a new message, do not make any assumptions, do not make any guesses, do not hallucinate, do not make up any code or text, do not make up any facts, do not make up any information, do not make up any details, do not make up any context, do not make up any story, do not make up any narrative, do not make up any plot, do not make up any characters, do not make up any events, do not make up any situations, do not make up any scenarios, do not make up any settings, do not make up any locations, do not make up any places, do not make up any names, do not make up any dates, do not make up any times, do not make up any durations, do not make up any frequencies, do not make up any quantities, do not make up any measurements, do not make up any units, do not make up any currencies, do not make up any prices, do not make up any costs, do not make up any values, do not make up any amounts
do not make up any statistics, do not make up any data, do not make up any numbers, do not make up any figures, do not make up any percentages, do not make up any ratios, do not make up any proportions, do not make up any probabilities, do not make up any likelihoods, do not make up any chances, do not make up any odds, do not make up any risks, do not make up any hazards, do not make up any dangers, do not make up any threats, do not make up any vulnerabilities, do not make up any weaknesses, do not make up any strengths, do not make up any advantages, do not make up any benefits, do not make up any opportunities, do not make up any challenges, do not make up any obstacles, do not make up any barriers, do not make up any limitations, do not make up any constraints"""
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
    global num                                   # NEW
    user_prompt = request.args.get("answer", "")

    response = respond_this(user_prompt, "\n".join(my_list))   # CHANGED: pass real history
    text = response["text"]
    code = response["code"]
    output = run_this(response["code"])
    template = f"""
        "prev-message-{num}" = ["user":'{user_prompt}', "text":'{text}', "code":'{code}', "output":'{output}'],
        
    """
    my_list.append(template)
    num += 1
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
app.run(debug=True, use_reloader=False)           # CHANGED: single call, no reloader


