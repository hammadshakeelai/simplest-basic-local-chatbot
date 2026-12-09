from flask import Flask, request

app = Flask(__name__)

@app.route("/")
def home():
    response = request.args.get("answer", "404🤡")
    return f"""
    <h2>Whats buzin ?</h2>
    <form>
        <input name="answer" placeholder="so my question was ...">
        <button>ASK shamelessly</button>
    </form>
    <h1>this was your question: {response}</h1>
    """


app.run(debug=True)