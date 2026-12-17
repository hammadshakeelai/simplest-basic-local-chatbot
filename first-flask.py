from flask import Flask
app = Flask(__name__)

@app.route('/')

def html():
    return '<h1>Salaam o Alaikoooooooooooom!</h1>'

app.run(debug=True, port=5000)