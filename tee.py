from flask import Flask, request

app = Flask(__name__)

@app.route("/")
def home():
    return "Hello, I am Python"

@app.route("/about")
def about():
    return "<h1>About me</h1><p>I am learning Flask.</p>"


@app.route("/hello")
def hello():
    name = request.args.get("nameee", "")
    return f"""
    <h1>Hello, {name}!</h1>
    <form action="/hello">
        <input name="nameee" placeholder="your name">
        <button>Say hi</button>
    </form>
    """

app.run(debug=True)

