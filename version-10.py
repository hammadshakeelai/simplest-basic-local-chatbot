from flask import Flask, request
import os
import requests, json
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY", "")
API_URL = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
MODEL = "gemini-3.5-flash-lite"

def ask_model(system_prompt, user_prompt="return some text and some python code", temperature=0.2):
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

###############################################################
###############################################################
###############################################################


system_prompt = """return output as JSON:
if it code return as 
{
    "response": "code",
    "code": "code here"
}
if it is text return as 
{
    "response": "text",
    "text": "text here"
}
if both 
{   "response": "both",
    "text": "text here",
    "code": "code here"
}
make sure a key of "code" and "text" both do exist in the output JSON, make the python code directly runable, if user prompt is empty print hello world"""
# user_prompt = """"""

# result = ask_model(
#     system_prompt,
#     user_prompt
# )
#
# print(result)
###############################################################
###############################################################
###############################################################
def respond_this(user_prompt):
    
    response_ = ask_model(
                          system_prompt,
                          user_prompt
                        )
    cleaned_response = response_.strip().removeprefix("```json").removesuffix("```").strip()
    json_response = json.loads(cleaned_response)
    return json_response

###############################################################
def run_this(code):
    try:
        exec_globals = {}
        exec(code, exec_globals)
        return exec_globals.get('result', 'Code executed successfully.')
    except Exception as e:
        return f"Error executing code: {e}"

###############################################################
app = Flask(__name__)

@app.route("/")
def home():
    user_prompt = request.args.get("answer", "")
    return f"""
    <h2>Whats odd even?</h2>
    <form>
        <input name="answer" placeholder="">
        <button>ASK CLAUDE</button>
    </form>
    <h1>Claude: {
                    respond_this(user_prompt)["text"]
                }
                <div><code>
                    {respond_this(user_prompt)["code"]}
                <code></div>
                <h2>Code Execution Result:</h2>
                {
                    run_this(respond_this(user_prompt)["code"])
                } 
                </h1>
    """


app.run(debug=True)
###############################################################
# add prompt as default options 
# reponse with a good website html code, make a top view car game like gta 1