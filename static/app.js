const PYODIDE_INDEX_URL = "https://cdn.jsdelivr.net/pyodide/v0.29.5/full/";
const STORAGE_KEYS = {
  sessionApiKey: "gemini_studio_api_key_session",
  localApiKey: "gemini_studio_api_key_local",
  rememberKey: "gemini_studio_remember_key",
  model: "gemini_studio_model",
  customModel: "gemini_studio_custom_model",
  history: "gemini_studio_history",
};

const apiKeyInput = document.getElementById("api-key-input");
const toggleKeyBtn = document.getElementById("toggle-key-btn");
const clearKeyBtn = document.getElementById("clear-key-btn");
const rememberKeyCheckbox = document.getElementById("remember-key-checkbox");
const keyStatusBadge = document.getElementById("key-status-badge");
const modelSelect = document.getElementById("model-select");
const customModelInput = document.getElementById("custom-model-input");
const activeModelBadge = document.getElementById("active-model-badge");

const chatForm = document.getElementById("chat-form");
const promptInput = document.getElementById("prompt-input");
const askBtn = document.getElementById("ask-btn");
const errorBanner = document.getElementById("error-banner");

const responseTextEl = document.getElementById("response-text");
const htmlSandboxWrap = document.getElementById("html-sandbox-wrap");
const htmlSandboxFrame = document.getElementById("html-sandbox-frame");
const codeBlockEl = document.getElementById("code-block");
const outputBlockEl = document.getElementById("output-block");
const pyodideStatusEl = document.getElementById("pyodide-status");
const historyBlockEl = document.getElementById("history-block");
const copyCodeBtn = document.getElementById("copy-code-btn");
const rerunCodeBtn = document.getElementById("rerun-code-btn");
const clearHistoryBtn = document.getElementById("clear-history-btn");

let pyodidePromise = null;
let conversationHistory = [];
let currentCode = "";

function stripHtmlFence(raw) {
  const trimmed = raw.trim();
  const fencedMatch = trimmed.match(/^```html\s*([\s\S]*?)\s*```$/i);
  return fencedMatch ? fencedMatch[1].trim() : raw;
}

function containsHtmlTags(text) {
  return /<[a-z!/][^>]*>/i.test(text);
}

function isInteractiveHtml(text) {
  return /<(script|style|canvas|html|iframe|form)\b|<!doctype\b|\bon[a-z]+\s*=/i.test(text);
}

function buildSandboxDocument(rawHtml) {
  if (/<!doctype\b|<html\b/i.test(rawHtml)) {
    return rawHtml;
  }
  return (
    "<!DOCTYPE html><html><head><meta charset=\"utf-8\">" +
    "<style>body{margin:12px;font-family:system-ui,-apple-system,sans-serif;line-height:1.5;}</style>" +
    "</head><body>" +
    rawHtml +
    "</body></html>"
  );
}

function sanitizeHtml(rawHtml, extraForbidTags = []) {
  const options = {
    ADD_ATTR: ["target", "rel"],
    ALLOW_UNKNOWN_PROTOCOLS: false,
  };
  if (extraForbidTags.length > 0) {
    options.FORBID_TAGS = extraForbidTags;
  }
  return DOMPurify.sanitize(rawHtml, options);
}

function renderReplyText(rawText) {
  const cleanedText = stripHtmlFence(rawText || "");
  if (!cleanedText.trim()) {
    responseTextEl.classList.remove("is-html");
    responseTextEl.textContent = "(Empty response)";
    htmlSandboxWrap.hidden = true;
    htmlSandboxFrame.srcdoc = "";
    return;
  }

  if (isInteractiveHtml(cleanedText)) {
    if (typeof globalThis.DOMPurify !== "undefined") {
      const summaryHtml = sanitizeHtml(cleanedText, ["script", "style", "canvas", "iframe", "form"]).trim();
      responseTextEl.classList.toggle("is-html", Boolean(summaryHtml));
      if (summaryHtml) {
        responseTextEl.innerHTML = DOMPurify.sanitize(summaryHtml, { ALLOW_UNKNOWN_PROTOCOLS: false });
      } else {
        responseTextEl.textContent = "Interactive HTML rendered below:";
      }
    } else {
      responseTextEl.classList.remove("is-html");
      responseTextEl.textContent = "Interactive HTML rendered below:";
    }
    htmlSandboxFrame.srcdoc = buildSandboxDocument(cleanedText);
    htmlSandboxWrap.hidden = false;
    return;
  }

  htmlSandboxWrap.hidden = true;
  htmlSandboxFrame.srcdoc = "";

  if (containsHtmlTags(cleanedText) && typeof globalThis.DOMPurify !== "undefined") {
    responseTextEl.classList.add("is-html");
    responseTextEl.innerHTML = DOMPurify.sanitize(cleanedText, {
      ADD_ATTR: ["target", "rel"],
      ALLOW_UNKNOWN_PROTOCOLS: false,
    });
    return;
  }

  responseTextEl.classList.remove("is-html");
  responseTextEl.textContent = cleanedText;
}

function showError(message) {
  if (!message) {
    errorBanner.hidden = true;
    errorBanner.textContent = "";
    return;
  }
  errorBanner.textContent = message;
  errorBanner.hidden = false;
}

function getSelectedModel() {
  if (modelSelect.value === "custom") {
    return customModelInput.value.trim() || "gemini-3.5-flash-lite";
  }
  return modelSelect.value;
}

function syncModelUI() {
  const isCustom = modelSelect.value === "custom";
  customModelInput.hidden = !isCustom;
  activeModelBadge.textContent = getSelectedModel();
}

function saveApiKeyState() {
  const key = apiKeyInput.value.trim();
  const remember = rememberKeyCheckbox.checked;
  localStorage.setItem(STORAGE_KEYS.rememberKey, remember ? "1" : "0");

  if (!key) {
    sessionStorage.removeItem(STORAGE_KEYS.sessionApiKey);
    localStorage.removeItem(STORAGE_KEYS.localApiKey);
    keyStatusBadge.textContent = "No key set";
    keyStatusBadge.className = "badge badge-muted";
    return;
  }

  if (remember) {
    localStorage.setItem(STORAGE_KEYS.localApiKey, key);
    sessionStorage.removeItem(STORAGE_KEYS.sessionApiKey);
    keyStatusBadge.textContent = "Saved in browser";
  } else {
    sessionStorage.setItem(STORAGE_KEYS.sessionApiKey, key);
    localStorage.removeItem(STORAGE_KEYS.localApiKey);
    keyStatusBadge.textContent = "Session key active";
  }
  keyStatusBadge.className = "badge badge-active";
}

function loadSavedState() {
  const remember = localStorage.getItem(STORAGE_KEYS.rememberKey) === "1";
  rememberKeyCheckbox.checked = remember;

  const storedKey = remember
    ? localStorage.getItem(STORAGE_KEYS.localApiKey) || ""
    : sessionStorage.getItem(STORAGE_KEYS.sessionApiKey) || "";
  apiKeyInput.value = storedKey;
  saveApiKeyState();

  const savedModel = localStorage.getItem(STORAGE_KEYS.model);
  if (savedModel && Array.from(modelSelect.options).some((opt) => opt.value === savedModel)) {
    modelSelect.value = savedModel;
  }
  const savedCustomModel = localStorage.getItem(STORAGE_KEYS.customModel) || "";
  customModelInput.value = savedCustomModel;
  syncModelUI();

  try {
    const rawHistory = sessionStorage.getItem(STORAGE_KEYS.history);
    if (rawHistory) {
      const parsed = JSON.parse(rawHistory);
      if (Array.isArray(parsed)) {
        conversationHistory = parsed;
      }
    }
  } catch {
    conversationHistory = [];
  }
  renderHistory();
}

function renderHistory() {
  historyBlockEl.textContent = JSON.stringify(conversationHistory, null, 2);
}

function persistHistory() {
  sessionStorage.setItem(STORAGE_KEYS.history, JSON.stringify(conversationHistory));
  renderHistory();
}

async function getPyodideRuntime() {
  if (typeof globalThis.loadPyodide !== "function") {
    throw new Error("Pyodide loader script is not available. Please check your internet connection.");
  }
  if (!pyodidePromise) {
    pyodideStatusEl.textContent = "Loading Python...";
    pyodidePromise = globalThis.loadPyodide({ indexURL: PYODIDE_INDEX_URL }).catch((err) => {
      pyodidePromise = null;
      throw err;
    });
  }
  return pyodidePromise;
}

async function runPythonInBrowser(code) {
  if (!code || !code.trim()) {
    pyodideStatusEl.textContent = "Skipped";
    return "No code provided.";
  }

  try {
    const pyodide = await getPyodideRuntime();
    pyodideStatusEl.textContent = "Running...";
    pyodide.globals.set("_user_code", code);

    const output = pyodide.runPython(`
import io, sys, traceback

_old_stdout = sys.stdout
_old_stderr = sys.stderr
_buf_out = io.StringIO()
_buf_err = io.StringIO()
sys.stdout = _buf_out
sys.stderr = _buf_err
_exec_globals = {}

try:
    exec(compile(_user_code, "<gemini>", "exec"), _exec_globals)
    _out = _buf_out.getvalue()
    _err = _buf_err.getvalue()
    if _err:
        _result_text = (_out + "\\n" + _err).strip() if _out else _err.strip()
    elif _out:
        _result_text = _out
    elif "result" in _exec_globals:
        _result_text = str(_exec_globals["result"])
    else:
        _result_text = "Code executed successfully with no output."
except Exception:
    _result_text = traceback.format_exc()
finally:
    sys.stdout = _old_stdout
    sys.stderr = _old_stderr

_result_text
`);
    pyodideStatusEl.textContent = "Ready";
    return String(output);
  } catch (err) {
    pyodideStatusEl.textContent = "Error";
    return "Error running Python in browser: " + (err && err.message ? err.message : String(err));
  }
}

toggleKeyBtn.addEventListener("click", () => {
  const isPassword = apiKeyInput.type === "password";
  apiKeyInput.type = isPassword ? "text" : "password";
  toggleKeyBtn.textContent = isPassword ? "Hide" : "Show";
});

clearKeyBtn.addEventListener("click", () => {
  apiKeyInput.value = "";
  rememberKeyCheckbox.checked = false;
  saveApiKeyState();
});

apiKeyInput.addEventListener("input", saveApiKeyState);
rememberKeyCheckbox.addEventListener("change", saveApiKeyState);

modelSelect.addEventListener("change", () => {
  localStorage.setItem(STORAGE_KEYS.model, modelSelect.value);
  syncModelUI();
});

customModelInput.addEventListener("input", () => {
  localStorage.setItem(STORAGE_KEYS.customModel, customModelInput.value.trim());
  syncModelUI();
});

copyCodeBtn.addEventListener("click", async (event) => {
  event.preventDefault();
  event.stopPropagation();
  if (!currentCode) return;
  try {
    await navigator.clipboard.writeText(currentCode);
    copyCodeBtn.textContent = "Copied";
    setTimeout(() => {
      copyCodeBtn.textContent = "Copy";
    }, 1500);
  } catch {
    showError("Clipboard copy was blocked by the browser.");
  }
});

rerunCodeBtn.addEventListener("click", async (event) => {
  event.preventDefault();
  event.stopPropagation();
  outputBlockEl.textContent = "Running...";
  outputBlockEl.textContent = await runPythonInBrowser(currentCode);
});

clearHistoryBtn.addEventListener("click", (event) => {
  event.preventDefault();
  event.stopPropagation();
  conversationHistory = [];
  persistHistory();
});

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  showError("");

  const apiKey = apiKeyInput.value.trim();
  const prompt = promptInput.value.trim();
  const model = getSelectedModel();

  if (!apiKey) {
    showError("Please paste your Gemini API key before sending a prompt.");
    apiKeyInput.focus();
    return;
  }

  if (!prompt) {
    showError("Please enter a prompt.");
    promptInput.focus();
    return;
  }

  askBtn.disabled = true;
  askBtn.textContent = "Thinking...";

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        api_key: apiKey,
        prompt,
        model,
        history: conversationHistory,
      }),
    });

    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      showError(data.error || "Request failed. Please check your key and try again.");
      return;
    }

    const replyText = typeof data.text === "string" ? data.text : "";
    const replyCode = typeof data.code === "string" ? data.code : "";
    currentCode = replyCode;

    renderReplyText(replyText);
    codeBlockEl.textContent = replyCode || "# No code returned";
    outputBlockEl.textContent = replyCode ? "Running Python in browser..." : "No code provided.";

    const executionOutput = await runPythonInBrowser(replyCode);
    outputBlockEl.textContent = executionOutput;

    conversationHistory.push({
      user: prompt,
      text: replyText,
      code: replyCode,
      output: executionOutput,
    });
    persistHistory();
    promptInput.value = "";
  } catch {
    showError("Network error while contacting the Flask backend.");
  } finally {
    askBtn.disabled = false;
    askBtn.textContent = "Ask Gemini";
  }
});

loadSavedState();
