from flask import Flask, request

app = Flask(__name__)

@app.route("/")
def home():
    response = request.args.get("answer", "null")
    return f"""
    <h2>Whats odd even?</h2>
    <form>
        <input name="answer" placeholder="0-999">
        <button>process</button>
    </form>
    <h1>Your Number Was: {((int(response)%2 == 0)*"Even" + (int(response)%2 != 0)*"Odd") if response.isdigit() else response}</h1>
    """


app.run(debug=True)
