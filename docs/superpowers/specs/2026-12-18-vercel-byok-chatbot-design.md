# Clean Vercel Flask Chatbot & Main Branch Secret Cleanup Design

**Date:** 2026-12-18  
**Repository:** `hammadshakeelai/simplest-basic-local-chatbot`  
**Status:** Draft for User Review

---

## 1. Goals & Constraints

1. **Protect and preserve existing `main` branch:**
   - Keep all existing files and folder paths on `main` in place (do not archive or reorganize them).
   - Keep existing git commit history on `main` intact; perform all secret cleanup in a new commit on `main`.
   - Untrack `.env` from git (`git rm --cached .env`) while leaving the user's local `.env` file on disk completely intact and untouched.
   - Remove all hardcoded Gemini API keys (`AQ....` tokens) across tracked `.py` and `.ipynb` files on `main`.
2. **Create a completely separate, clean Flask application on an orphan `vercel-app` branch:**
   - Host zero old learning scripts, notebooks, or committed API keys on `vercel-app`.
   - Support zero-config Python Flask deployment on Vercel (`app.py` + `requirements.txt`) as well as local execution (`python app.py`).
   - Remove all built-in/server-side API keys from the deployed app; visitors provide their own Gemini API key directly in the web UI.
   - Preserve the core `v13.py` experience (conversational Gemini prompt returning explanatory text + runnable Python code + execution result + history), executing generated Python safely inside the visitor's browser via Pyodide instead of `exec()` on the server.

---

## 2. Two-Branch Repository Architecture

### 2.1 `main` Branch (Key Scrubbing Only)

Files modified on `main`:
- `.gitignore`: Add `.env.*`, `!.env.example`, `__pycache__/`, `*.pyc`, `.venv/`, `.pytest_cache/`, `.worktrees/` while preserving existing rules (including `.env`).
- Git index: Run `git rm --cached .env` so `.env` stops being tracked without deleting the local file on disk.
- Scrub hardcoded API keys from tracked files:
  - `api_button.py`: Import `os` and `load_dotenv` from `dotenv`; replace hardcoded `API_KEY = "AQ...."` with `load_dotenv()` and `API_KEY = os.getenv("GEMINI_API_KEY", "")`.
  - `next_version.py`: Same `os.getenv("GEMINI_API_KEY", "")` replacement.
  - `version-10.py`: Same `os.getenv("GEMINI_API_KEY", "")` replacement.
  - `version-11.py`: Same `os.getenv("GEMINI_API_KEY", "")` replacement.
  - `version-12.py`: Delete commented hardcoded `# API_KEY = "AQ...."` line.
  - `v13.2.py`: Delete commented hardcoded `# API_KEY = "AQ...."` line.
  - `testing_website.ipynb`: Replace the three hardcoded `API_KEY = "AQ...."` occurrences in notebook cells with `os.getenv("GEMINI_API_KEY", "")` (importing `os` and calling `load_dotenv()`).
  - `version-12-testing.ipynb`: Delete the commented hardcoded `# API_KEY = "AQ...."` line.
  - `v13.ipynb`: Already uses `os.getenv("GEMINI_API_KEY")` and `# API_KEY = "AQ...."`; verify no real key exists in cell sources or outputs.

Verification on `main`:
- Confirm `.env` remains intact on disk and `git ls-files .env` returns empty.
- Scan every file listed by `git ls-files` for `AQ\.[A-Za-z0-9_-]{10,}`, `AIza[0-9A-Za-z_-]{20,}`, and `sk-[A-Za-z0-9_-]{15,}` and confirm zero matches.

### 2.2 `vercel-app` Branch (Clean Orphan Branch)

`vercel-app` starts as an orphan branch (`git worktree add --orphan -b vercel-app .worktrees/vercel-app`) containing only the clean Flask project:

```text
vercel-app/
├── app.py
├── requirements.txt
├── .gitignore
├── .vercelignore
├── README.md
├── templates/
│   └── index.html
├── static/
│   ├── styles.css
│   └── app.js
├── docs/
│   └── superpowers/
│       └── specs/
│           └── 2026-12-18-vercel-byok-chatbot-design.md
└── tests/
    └── test_app.py
```

`.vercelignore` excludes `tests/`, `docs/`, `.env*`, `.pytest_cache/`, and `__pycache__/` so Vercel bundles only the runtime Flask app and static assets. No `.env` file is required by `vercel-app`, since visitors supply their Gemini API key directly in the browser UI.

---

## 3. Application Design (`vercel-app`)

### 3.1 Backend (`app.py`)

`app.py` exports `app = Flask(__name__)` for Vercel's zero-config WSGI runtime and runs `app.run(debug=True)` only under `if __name__ == "__main__":`.

Constants & Configuration:
- `GEMINI_CHAT_URL = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"`
- `DEFAULT_MODEL = "gemini-3.5-flash-lite"`
- `ALLOWED_MODEL_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")`
- `MAX_PROMPT_CHARS = 16000`
- `MAX_HISTORY_TURNS = 10`
- `REQUEST_TIMEOUT_SECONDS = 45`
- Clean `SYSTEM_PROMPT` instructing Gemini to return valid JSON `{"text": "...", "code": "..."}` where both keys exist as strings, Python code is directly runnable and prints output to `stdout`, and empty code returns `""`.

Routes:
1. `GET /`
   - Renders `templates/index.html`.
2. `GET /health`
   - Returns JSON `{"status": "ok"}` with HTTP `200`.
3. `POST /api/chat`
   - Request JSON schema:
     ```json
     {
       "prompt": "string (required, non-empty, <= 16000 chars)",
       "api_key": "string (required, non-empty)",
       "model": "string (optional, defaults to gemini-3.5-flash-lite)",
       "history": [
         {
           "user": "string",
           "text": "string",
           "code": "string",
           "output": "string"
         }
       ]
     }
     ```
   - Behavior:
     - Parses JSON body safely (`400` on invalid JSON or missing required fields).
     - Validates `api_key` (must be non-empty string after `.strip()`), `prompt` (must be non-empty string <= 16,000 chars), and `model` (matches `ALLOWED_MODEL_RE`, else `400`).
     - Sanitizes `history`: keeps at most the last `MAX_HISTORY_TURNS` (10) valid dict entries and converts each prior turn into `user` + `assistant` chat messages so follow-up questions preserve context cleanly.
     - Sends POST request to `GEMINI_CHAT_URL` with `Authorization: Bearer {api_key}`, `Content-Type: application/json`, `temperature: 0.2`, `timeout: REQUEST_TIMEOUT_SECONDS`.
     - Extracts `choices[0].message.content`, passes through `parse_model_response(raw_content)`:
       - Strips leading/trailing whitespace and optional markdown ` ```json ` / ` ``` ` fences.
       - Parses JSON with `json.loads`. If parsing succeeds and returns a dict, extracts `text` and `code` coerced to strings (`""` if `None`, `str(val)` otherwise).
       - If JSON parsing fails or result is not a dict, returns `{"text": raw_content, "code": ""}` so non-JSON responses still display gracefully.
     - Returns `200` with `{"text": ..., "code": ..., "model": model}`.
   - Security:
     - **Never** reads `GEMINI_API_KEY` from server environment or stores any key globally.
     - **Never** logs `api_key` or includes `api_key` in error responses.

Error Mapping (`POST /api/chat`):
- Invalid JSON / missing `api_key` / missing or oversized `prompt` / invalid `model` -> `400 {"error": "<clear message>"}`
- Gemini upstream `401` or `403` -> `401 {"error": "Invalid or unauthorized Gemini API key. Check your key in Google AI Studio."}`
- Gemini upstream `404` -> `400 {"error": "Model not found or unavailable for this API key."}`
- Gemini upstream `429` -> `429 {"error": "Gemini rate limit or quota exceeded. Please wait and try again."}`
- Gemini upstream `400` -> `400 {"error": "Gemini rejected the request. Check the model name and prompt."}`
- `requests.Timeout` -> `504 {"error": "Gemini request timed out. Please try again."}`
- Other `requests.RequestException` or upstream `5xx` -> `502 {"error": "Unable to reach Gemini API right now."}`
- Unexpected upstream payload shape -> `502 {"error": "Unexpected response format from Gemini API."}`

### 3.2 Frontend UI & Pyodide Runner (`templates/index.html`, `static/styles.css`, `static/app.js`)

Visual Style & Layout:
- Retains `v13.py`'s clean light/dark theme (`prefers-color-scheme: dark` + warm `#d97757` accent, `.wrap` centered layout, crisp cards and `<details>` sections).
- **Gemini API Key Panel:**
  - Password input (`id="api-key-input"`) accepting both `AQ.` and `AIza` Gemini keys.
  - Show/Hide key toggle button.
  - Checkbox: `"Remember key in this browser"` (unchecked by default -> kept in `sessionStorage` for the current tab; checked -> persisted in `localStorage` on the user's device only).
  - `"Clear Key"` button wiping both `sessionStorage` and `localStorage` entries.
  - Live badge showing key state (`No key set`, `Session key active`, or `Saved in browser`) + helper link to Google AI Studio (`https://aistudio.google.com/apikey`).
  - Model selector (`gemini-3.5-flash-lite` default, `gemini-2.5-flash`, `gemini-2.5-flash-lite`, plus `Custom...` input).
- **Prompt Form:**
  - Text input / prompt bar + `"Ask Gemini"` button (disabled with `"Thinking..."` indicator during in-flight requests).
- **Result Panels:**
  - **Assistant Reply card**: rendered strictly with `.textContent` (eliminating `v13.py`'s raw HTML XSS vulnerability).
  - **Code `<details open>` card**: displays generated Python code safely with `.textContent`, plus `"Copy"` and `"Re-run Python"` buttons.
  - **Code Execution Result `<details open>` card**:
    - Lazy-loads Pyodide from `https://cdn.jsdelivr.net/pyodide/v0.29.5/full/pyodide.js` on the first non-empty Python snippet (showing `"Loading Python runtime in browser..."`).
    - Executes code inside the browser using a fresh Python namespace (`exec_globals = {}`) with `sys.stdout` and `sys.stderr` redirected to `io.StringIO()`, falling back to `result` if present or `"Code executed successfully with no output."` (matching `v13.py` semantics), and displaying Python exceptions cleanly without crashing the page.
    - If `code` is empty, displays `"No code provided."` without downloading Pyodide.
  - **History (debug) `<details>` card**: displays browser-local conversation turns and includes a `"Clear History"` button (persisted in `sessionStorage`).

---

## 4. Testing & Verification Strategy

1. **Automated Python Tests (`tests/test_app.py`) on `vercel-app`:**
   - `GET /` returns `200` with API key input, model selector, and prompt UI elements.
   - `GET /health` returns `200` `{"status": "ok"}`.
   - `POST /api/chat` validation tests: invalid JSON, missing `api_key`, whitespace-only `api_key`, missing `prompt`, oversized `prompt`, invalid `model` characters.
   - `POST /api/chat` success tests (with mocked `requests.post`):
     - Clean JSON response extraction.
     - Markdown-fenced ` ```json ... ``` ` stripping.
     - Plain-text fallback when model returns non-JSON.
     - History trimming to last 10 turns and correct `Authorization: Bearer <key>` header forwarding.
   - `POST /api/chat` error mapping tests (`401`, `403`, `404`, `429`, `400`, `500`, `requests.Timeout`) ensuring the supplied `api_key` never appears anywhere in the response body.
   - Secret scan assertion verifying zero hardcoded API key literals in tracked files.
2. **Local Live Smoke Check:**
   - Start Flask test client / local server and verify assets load (`styles.css`, `app.js`).
3. **GitHub & Vercel Publishing:**
   - Push scrubbed `main` branch to `origin/main` (keeping local `.env` untouched on disk and untracked in git).
   - Push clean `vercel-app` branch to `origin/vercel-app`.
   - Deploy `vercel-app` via Vercel CLI (`npx vercel`) if authenticated or provide the exact Vercel Git import / CLI step (`Production Branch = vercel-app`).
