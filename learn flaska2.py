from flask import Flask

app = Flask(__name__)

@app.route("/")
def home():
    return "Hello, I am Python"

@app.route("/about")
def about():
    return "<h1>About me</h1><p>I am learning Flask.</p>"

app.run(debug=True)