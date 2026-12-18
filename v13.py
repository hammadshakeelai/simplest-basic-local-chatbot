
from flask import Flask, request
import requests, json
import sys
import io
import os
import requests
# from dotenv import load_dotenv
# # 1. Load variables from .env into the environment
# load_dotenv()

# # 2. Fetch the API key
# API_KEY = os.getenv("GEMINI_API_KEY")

API_KEY = "AQ.Ab8RN6L_GBFPSjTZgS32UoFJbJw-82kleHlettO1AJvFBjQoig"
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
app = Flask(__name__)
my_list = []
@app.route("/")
def home():
    user_prompt = request.args.get("answer", "")

    response = respond_this(user_prompt,history)
    text = response["text"]
    code = response["code"]
    output = run_this(response["code"])
    template = f"""
        "prev-message" = ["text":'{text}', "code":'{code}' "output":'{output}'],
        
    """
    my_list.append(template)
    return f"""
            <h2>Whats up?</h2>
            <form>
                <input name="answer" placeholder="">
                <button>ASK CLAUDE</button>
            </form>
            <h1>Claude: {
                            text
                        }
                        <div><code>
                        {
                            code
                        }
                        <code></div>
                        <h2>Code Execution Result:</h2>
                        {
                            output
                        } 
                        </h1>
                        <br>
                        <br>
                        <br>
                        <br>
                        <br>
                        <br>
                        <br>
                        <h3>{my_list}</h3>
            """
app.run(debug=True)
print(my_list)
app.run(debug=True)


