from flask import Flask, render_template, jsonify

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/run-script", methods=["POST"])
def run_script():
    # Put whatever Python code you want to run here
    message = "Python ran on the server successfully!"
    return jsonify({"output": message})

@app.route("/hello")
def hello():
    name = request.args.get("name", "stranger")
    return f"""
    <h1>Hello, {name}!</h1>
    <form action="/hello">
        <input name="name" placeholder="your name">
        <button>Say hi</button>
    </form>
    """

if __name__ == "__main__":
    app.run(debug=True)
