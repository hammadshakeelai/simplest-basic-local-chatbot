# Gemini Python Studio (BYOK Flask + Pyodide)

A clean, stateless Flask chatbot built for **Vercel** where visitors bring their own **Gemini API key** (`AQ...` or `AIza...`). Gemini returns explanatory text plus runnable Python code, and the code executes safely inside the visitor's browser via **Pyodide** (never via server-side `exec()`).

## Features

- **Zero server-side API keys:** No keys are stored in the repository or server environment.
- **Browser-local key control:** Paste your Gemini API key in the UI (`sessionStorage` by default, or opt into `localStorage` with *Remember key in this browser*), show/hide, or clear anytime.
- **Model selection:** Defaults to `gemini-3.5-flash-lite` with quick selection for `gemini-2.5-flash`, `gemini-2.5-flash-lite`, or any custom model ID.
- **Safe in-browser Python execution:** Runs generated Python snippets in WebAssembly using Pyodide (`v0.29.5`) with `stdout`/`stderr` capture and `result` fallback.

## Run Locally

```bash
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`, paste your Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey), and ask a question.

## Deploy on Vercel

1. Import this repository in Vercel (`hammadshakeelai/simplest-basic-local-chatbot`).
2. Set the **Production Branch** to `vercel-app`.
3. Deploy — Vercel automatically detects `app.py` and `requirements.txt` with zero extra configuration.

## Run Tests

```bash
pytest -v
```
