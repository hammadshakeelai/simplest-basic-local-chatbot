<p align="center">
  <img src="./assets/banner.svg" alt="Gemini Python Studio — Built from scratch by human, AI beautified" width="100%" />
</p>

<p align="center">
  <a href="https://gemini-python-studio.vercel.app"><strong>🚀 Try the Live Web App on Vercel (gemini-python-studio.vercel.app)</strong></a>
</p>

# simplest-basic-local-chatbot
# V14.py is Final version that utilizes local model on strong shoulders of work done until V13.py
> **Origin Story:** This project was **written from scratch by a human** while learning Python and Flask step by step (`first-flask.py` → `bismillah flask button.py` → `odd even flasjk.py` → `version-10.py` → `v13.py` → ` v14.py`) many testing ones also come between these iterations, and later went through **AI beautification and security hardening** to become a clean, zero-key Bring-Your-Own-Key (BYOK) web application deployed on **[Vercel](https://gemini-python-studio.vercel.app)**.

## Interactive Web App Walkthrough

<p align="center">
  <a href="https://gemini-python-studio.vercel.app">
    <img src="./assets/demo.svg" alt="Animated walkthrough showing Gemini API key entry, prompt submission, generated Python code, and in-browser Pyodide execution" width="100%" />
  </a>
</p>

## Repository Branches

| Branch | Purpose | Live Link |
| :--- | :--- | :--- |
| **`main`** *(this branch)* | Original hand-written Flask learning progression, prototypes, and notebooks (all hardcoded API keys scrubbed). | — |
| **[`vercel-app`](https://github.com/hammadshakeelai/simplest-basic-local-chatbot/tree/vercel-app)** | Clean, standalone Flask app (`app.py`) refactored with AI beautification for **Vercel** — visitors paste their own Gemini API key (`AQ...` or `AIza...`) in the UI, and generated Python runs safely inside the browser via **Pyodide**. | **[gemini-python-studio.vercel.app](https://gemini-python-studio.vercel.app)** |

## Key Features (`vercel-app` Web App)

- **Written by Human, Beautified by AI:** Preserves the exact `v13.py` workflow (ask a question → get an explanation + Python code → execute code and inspect output/history) with a polished dark/light interface.
- **Bring Your Own Gemini Key (Zero Server Secrets):** No API keys live in the codebase or server environment. Keys stay in your browser (`sessionStorage` by default, or `localStorage` if *Remember key in this browser* is checked).
- **Safe In-Browser Python Execution:** Uses WebAssembly (**Pyodide**) so generated Python code runs inside the visitor's browser instead of executing on the server.

---

## Original Hand-Written Flask Notes

SETUP
```bash
pip install flask
```

CODE
```python
from flask import Flask

app = Flask(__name__)

@app.route("/")
def home():
    return "hello world"

app.run(debug=True)
```

Then in terminal at the path where `app.py` exists:
```bash
python app.py
```
Then open `http://127.0.0.1:5000`. To stop it press `Ctrl + C`.

How it works:
```python
from flask import Flask     # Bring in the Flask tool

app = Flask(__name__)       # Create your web app. app is now your server

@app.route("/")             # When someone visits the main address /, run the function right below me
def home():                 # A normal Python function, with any name you like
    return "Hello World"    # Whatever you return is sent to the browser

app.run(debug=True)         # Start the server. debug=True auto-restarts when you save and shows errors
```

![Flask hello world](image.png)

Adding a route:
```python
@app.route("/about")
def about():
    return "<h1>About me</h1><p>I am learning Flask.</p>"
```

![Flask about route](image-2.png)
![Flask browser preview](image-1.png)

After a few minutes:

![Flask chatbot progress](image-3.png)
