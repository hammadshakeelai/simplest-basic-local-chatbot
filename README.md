# simplest-basic-local-chatbot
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
then in terminal at that the path where app.py exists
```bash
python app.py
```
then open http://127.0.0.1:5000

to end it press
```
Ctrl + C
```

how it works
```
from flask import Flask     # Bring in the Flask tool

app = Flask(__name__)       # Create your web app. app is now your server

@app.route("/")             # When someone visits the main address /, run the function right below me
def home():                 # A normal Python function, with any name you like
    return "Hello World"    # Whatever you return is sent to the browser

app.run(debug=True)         # Start the server. debug=True auto-restarts when you save and shows errors
```
![alt text](image.png)

adding a 
```
@app.route("/about")
def about():
    return "<h1>About me</h1><p>I am learning Flask.</p>"
```
![alt text](image-2.png)
![alt text](image-1.png)

```
after few minutes
```
![alt text](image-3.png)