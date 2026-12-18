# Clean Vercel Flask Chatbot & Main Cleanup Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Safely remove all exposed API keys and untrack `.env` on `main` without altering existing file layout or local `.env`, and build a completely separate, clean, tested Vercel-ready Flask + BYOK Gemini + Pyodide web app on orphan branch `vercel-app`.

**Architecture:** `main` retains its existing files and history with hardcoded secrets replaced by `os.getenv("GEMINI_API_KEY", "")` and `.env` untracked via `git rm --cached .env`. `vercel-app` is an isolated orphan branch containing a stateless Flask proxy (`app.py` with `GET /`, `GET /health`, `POST /api/chat`) and a pure JS/Pyodide frontend (`templates/index.html`, `static/styles.css`, `static/app.js`) where visitors supply their own Gemini API key (`AQ.` or `AIza`) and execute generated Python safely inside their browser.

**Tech Stack:** Python 3, Flask 3.1+, Requests, Pytest, Pyodide `v0.29.5` (browser WebAssembly Python), Vercel Python Runtime (zero-config `app.py`).

**Spec:** `docs/superpowers/specs/2026-12-18-vercel-byok-chatbot-design.md`

## Global Constraints

- Keep existing files, folder paths, and git commit history intact on `main`; only remove keys and untrack `.env` in a new commit.
- Never delete, overwrite, or commit the user's local `.env` file (`AQ.Ab8RN6Kx...`) on disk.
- `vercel-app` must contain zero hardcoded API keys and never read `GEMINI_API_KEY` from server environment variables.
- Execute generated Python exclusively in-browser via Pyodide (`v0.29.5`), never via server-side `exec()`.
- Render model output and generated code strictly via `.textContent` (no `innerHTML` injection).
- Never log or echo visitor `api_key` in error responses or debug views.

---

### Task 1: Scrub API Keys & Untrack `.env` on `main`

**Files (in repo root on `main`):**
- Modify: `.gitignore`
- Untrack (keep on disk): `.env`
- Modify: `api_button.py`, `next_version.py`, `version-10.py`, `version-11.py`, `version-12.py`, `v13.2.py`, `testing_website.ipynb`, `version-12-testing.ipynb`

- [ ] **Step 1: Update `.gitignore` on `main`**
Add `.env.*`, `!.env.example`, `__pycache__/`, `*.pyc`, `.venv/`, `.pytest_cache/`, `.worktrees/` to `.gitignore` while keeping existing entries (including `.env`).

- [ ] **Step 2: Untrack `.env` safely**
Run `git rm --cached .env` and verify `.env` still exists untouched on disk.

- [ ] **Step 3: Replace hardcoded keys in Python scripts on `main`**
Update `api_button.py`, `next_version.py`, `version-10.py`, `version-11.py` to import `os` and `load_dotenv` and read `API_KEY = os.getenv("GEMINI_API_KEY", "")`. Remove commented `# API_KEY = "AQ...."` lines from `version-12.py` and `v13.2.py`.

- [ ] **Step 4: Replace hardcoded keys in notebooks on `main`**
Update `testing_website.ipynb` cells 2, 23, 26 to read `os.getenv("GEMINI_API_KEY", "")` via `dotenv.load_dotenv()`, and remove the commented `# API_KEY = "AQ...."` line from `version-12-testing.ipynb` cell 2.

- [ ] **Step 5: Verify zero leaked secrets on `main` & commit**
Run regex secret scan over all files in `git ls-files` confirming zero matches, confirm `git ls-files .env` is empty, confirm local `.env` is untouched, then commit on `main`.

---

### Task 2: Scaffold `vercel-app` Configuration & Validation Tests (RED)

**Files (in `.worktrees/vercel-app`):**
- Create: `requirements.txt`, `.gitignore`, `.vercelignore`, `tests/test_app.py`

- [ ] **Step 1: Create `requirements.txt`, `.gitignore`, and `.vercelignore`**
  - `requirements.txt`: `Flask>=3.1,<4` and `requests>=2.31,<3`.
  - `.gitignore`: `.env`, `.env.*`, `__pycache__/`, `*.pyc`, `.venv/`, `.pytest_cache/`.
  - `.vercelignore`: `tests/`, `docs/`, `.env*`, `.pytest_cache/`, `__pycache__/`.

- [ ] **Step 2: Write initial failing tests in `tests/test_app.py`**
Write tests for:
  - `test_index_returns_html` (`GET /` -> `200`, `text/html`)
  - `test_health_returns_ok` (`GET /health` -> `200`, `{"status": "ok"}`)
  - `test_chat_rejects_invalid_json` (`POST /api/chat` with non-JSON -> `400`)
  - `test_chat_requires_api_key` (`POST /api/chat` missing/blank `api_key` -> `400`)
  - `test_chat_requires_prompt` (`POST /api/chat` missing/blank `prompt` -> `400`)
  - `test_chat_rejects_oversized_prompt` (`POST /api/chat` prompt > 16000 chars -> `400`)
  - `test_chat_rejects_invalid_model` (`POST /api/chat` model with spaces/slashes -> `400`)

- [ ] **Step 3: Run pytest to verify RED**
Run: `C:\Users\HP\anaconda3\python.exe -m pytest .worktrees/vercel-app/tests/test_app.py -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'app'`).

---

### Task 3: Minimal Flask App & Routes (GREEN)

**Files (in `.worktrees/vercel-app`):**
- Create: `app.py`, `templates/index.html` (minimal initial shell), `static/styles.css`, `static/app.js`

- [ ] **Step 1: Implement minimal `app.py` routes and validation**
Implement `app = Flask(__name__)`, `GET /`, `GET /health`, and `POST /api/chat` request validation returning `400 {"error": ...}` for invalid payloads.

- [ ] **Step 2: Run pytest to verify Task 2 tests pass (GREEN)**
Run: `C:\Users\HP\anaconda3\python.exe -m pytest .worktrees/vercel-app/tests/test_app.py -v`
Expected: All 7 tests PASS.

---

### Task 4: Gemini API Proxy, JSON Parsing & Error Handling (RED -> GREEN)

**Files (in `.worktrees/vercel-app`):**
- Modify: `tests/test_app.py`, `app.py`

- [ ] **Step 1: Add failing tests for Gemini integration & error mapping**
Add tests using `unittest.mock.patch("app.requests.post")`:
  - `test_chat_parses_clean_json_response`
  - `test_chat_strips_markdown_json_fences`
  - `test_chat_falls_back_to_plain_text_when_non_json`
  - `test_chat_caps_history_to_last_10_turns_and_sends_bearer_token`
  - `test_chat_maps_upstream_errors_and_never_leaks_api_key` (parametrized across `401`, `403`, `404`, `429`, `400`, `500`, and `requests.Timeout`)

- [ ] **Step 2: Run pytest to verify RED**
Expected: FAIL (proxy call not implemented yet).

- [ ] **Step 3: Implement `build_messages`, `parse_model_response`, and `call_gemini_chat` in `app.py`**
Wire `POST /api/chat` to call `https://generativelanguage.googleapis.com/v1beta/openai/chat/completions` with clean error mapping and zero server-side key usage or leakage.

- [ ] **Step 4: Run pytest to verify GREEN**
Run: `C:\Users\HP\anaconda3\python.exe -m pytest .worktrees/vercel-app/tests/test_app.py -v`
Expected: All tests PASS.

---

### Task 5: Frontend UI, Pyodide Browser Runner, README & Security Tests

**Files (in `.worktrees/vercel-app`):**
- Modify: `templates/index.html`, `static/styles.css`, `static/app.js`, `tests/test_app.py`
- Create: `README.md`

- [ ] **Step 1: Add tests for UI elements, XSS safety, and zero secret leaks**
Add tests checking:
  - `GET /` HTML contains `#api-key-input`, `#remember-key-checkbox`, `#clear-key-btn`, `#model-select`, `#custom-model-input`, `#prompt-input`, `#ask-btn`, `#clear-history-btn`, and `https://cdn.jsdelivr.net/pyodide/v0.29.5/full/pyodide.js`.
  - `static/app.js` uses `.textContent` (does not use `.innerHTML =`) and zero hardcoded `AQ.` / `AIza` / `sk-` keys exist in any file in `vercel-app`.

- [ ] **Step 2: Implement `templates/index.html`, `static/styles.css`, `static/app.js`, and `README.md`**
Build the light/dark card UI, BYOK Gemini key drawer (`sessionStorage` default, `localStorage` opt-in, Clear button, `AQ.` / `AIza` support), model selector, `POST /api/chat` client flow, Pyodide lazy-loaded Python runner (`stdout`/`stderr` capture + `result` fallback), Copy/Re-run buttons, and collapsible History panel.

- [ ] **Step 3: Run full test suite & JS syntax check**
Run `pytest -v` and `node --check static/app.js`.

---

### Task 6: Final Verification, Push Branches & Report Vercel Deploy Readiness

- [ ] **Step 1: Verify `main` and `vercel-app` secret scans & git status**
Confirm zero keys in tracked files on both branches, local `.env` intact on disk, and all tests passing after final edits.
- [ ] **Step 2: Commit all work on `vercel-app` and push both `main` and `vercel-app` to `origin`**
- [ ] **Step 3: Check Vercel CLI auth (`npx vercel whoami` only if installed/configured) or verify repo readiness & remove temporary `.worktrees/vercel-app` if clean**
