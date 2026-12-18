<p align="center">
  <img src="./assets/banner.svg" alt="Gemini Python Studio — Built from scratch by human, AI beautified" width="100%" />
</p>

<p align="center">
  <a href="https://gemini-python-studio.vercel.app"><strong>🚀 Launch Live App: gemini-python-studio.vercel.app</strong></a>
</p>

# Gemini Python Studio (BYOK Flask + Pyodide)

> **Origin Story:** Built **from scratch by a human** across the Flask learning prototypes on [`main`](https://github.com/hammadshakeelai/simplest-basic-local-chatbot/tree/main) (`first-flask.py` → `v13.py`), and then **beautified and refactored with AI** into this clean, standalone deployment live at **[gemini-python-studio.vercel.app](https://gemini-python-studio.vercel.app)**.

## Live App Preview

<p align="center">
  <a href="https://gemini-python-studio.vercel.app">
    <img src="./assets/demo.svg" alt="Animated walkthrough showing Gemini API key entry, prompt submission, generated Python code, and in-browser Pyodide execution" width="100%" />
  </a>
</p>

## Features

- **Written by Human, Beautified by AI:** Keeps the core `v13.py` idea — prompt Gemini for an explanation + runnable Python code and inspect the result & history — upgraded into a polished, responsive UI.
- **Zero Server-Side API Keys:** No keys are stored in the repository or server environment.
- **Browser-Local Key Control:** Paste your Gemini API key (`AQ...` or `AIza...`) in the UI (`sessionStorage` by default, or opt into `localStorage` with *Remember key in this browser*), show/hide, or clear anytime.
- **Model Selection:** Defaults to `gemini-3.5-flash-lite` with quick selection for `gemini-2.5-flash`, `gemini-2.5-flash-lite`, or any custom model ID.
- **Safe In-Browser Python Execution:** Runs generated Python snippets in WebAssembly using Pyodide (`v0.29.5`) with `stdout`/`stderr` capture and `result` fallback instead of running `exec()` on the server.

## Run Locally

```bash
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`, paste your Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey), and ask a question.

## Live Deployment (Vercel)

Live URL: **[https://gemini-python-studio.vercel.app](https://gemini-python-studio.vercel.app)**

To deploy your own copy:
1. Import this repository in Vercel (`hammadshakeelai/simplest-basic-local-chatbot`).
2. Set the **Production Branch** to `vercel-app`.
3. Click **Deploy** — Vercel uses `vercel.json` (`"framework": "flask"`), `app.py`, and `requirements.txt` automatically.

## Run Tests

```bash
pytest -v
```
