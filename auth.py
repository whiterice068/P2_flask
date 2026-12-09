from flask import Flask, request, redirect, url_for, session
from database import *
from functools import wraps
from flask_bcrypt import Bcrypt
import stripe
import logging
import os
from dotenv import load_dotenv

load_dotenv()

sk_test_key = os.environ["SK_TEST_KEY"]
secret_key = os.environ["SECRET_KEY"]
whsec_key = os.environ["WEBHOOK_SECRET_KEY"]

app = Flask(__name__)
bcrypt = Bcrypt(app)
client = stripe.StripeClient(sk_test_key)

DOMAIN = "http://127.0.0.1:5000"

app.secret_key = secret_key

def login_decorator(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        if "user_id" in session:
            return func(*args, **kwargs)

        else:
            return redirect(url_for("login"))

    return wrapper

def check_vip_decorator(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        if "user_id" in session:
            user_id = str(session["user_id"])
            vip_state = check_vip(user_id)

            if vip_state == True:
                return func(*args, **kwargs)

            else:
                return redirect(url_for("purchase"))

        else:
            return redirect(url_for("login"))

    return wrapper



init_db()

@app.route("/create-checkout-session", methods=["POST"])
@login_decorator
def create_checkout_session():

    user_id = str(session["user_id"])
    try:
        checkout_session = client.v1.checkout.sessions.create(params={
            'line_items': [
                {
                    'price': 'price_1UcxxmAT5pblPIjTVsp6B5Am',
                    'quantity': 1,
                },
            ],
            'mode': 'payment',
            'metadata': {'user_id': user_id},
            'success_url': DOMAIN + '/success.html'

        })
        
    except Exception as e:
        return str(e)

    return redirect(checkout_session.url, code=303)



@app.route("/")
def sayhello():
    return "Root page"

@app.route("/success.html")
def success():
    return "success page"

@app.route("/sign_up", methods=["GET","POST"])
def sign_up():

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        hashed_pw = bcrypt.generate_password_hash(password)
        hashed_pw_str = hashed_pw.decode(encoding="utf-8")

        try:
            insert_user(username, hashed_pw_str)

        except sqlite3.IntegrityError as e:
            return "username repeated, please enter another username."

        return "sign_up success"

    if request.method == "GET":
        return """<form action="/sign_up" method="POST">
                <label for="name-input">Full Name:</label>
                <input type="text" id="name-input" name="username" />
                <label for="pw-input">Password:</label>
                <input type="password" id="pw-input" name="password" />
                <button type="submit">submit</button>
                </form>
                """
    
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
            username = request.form["username"]
            password = request.form["password"]

            user_info = search_user(username)

            if user_info:

                if bcrypt.check_password_hash(user_info["hashed_password"], password):

                    session["user_id"] = user_info["user_id"]

                    return "login success"

                else:
                    return "password incorrect"

            else:
                return "user does not exists"
    
    if request.method == "GET":
        return """<form action="/login" method="POST">
                    <label for="name-input">Full Name:</label>
                    <input type="text" id="name-input" name="username" />
                    <label for="pw-input">Password:</label>
                    <input type="password" id="pw-input" name="password" />
                    <button type="submit">submit</button>
                    </form>
                    """

@app.route("/webhook", methods=["POST"])
def webhook():
    webhook_body = request.data
    sig_header = request.headers.get("Stripe-Signature")
    try:
        event = client.construct_event(webhook_body, sig_header, whsec_key)
        
    except stripe.error.SignatureVerificationError as e:
        print("Verification failed!", e)
        return ("request failed", 400)
    
    if event.type == "checkout.session.completed":
        user_id = int(event.data.object.metadata.user_id)

    event_id = event.id

    try:
        change_vip(user_id, event_id)

    except UserNotFound as e:
        logging.error(f"Event id: {event_id}, User id: {user_id}, Error: {e}")
        return ("UserNotFound", 500)

    except EventIdRepeated as e:
        return ("event_id exists", 200)

    except Exception as e:
        logging.exception(f"Event id: {event_id}, User id: {user_id}, Error: {e}")
        return ("Error occured", 500)

    return ("success", 200)
    
    
@app.route("/convert")
@check_vip_decorator
@login_decorator
def convert():
    return "convert page"


@app.route("/purchase")
def purchase():
    return """
        <h4>Click the button to purchase</h4>
        <form action="/create-checkout-session" method="POST">
        <button type="submit">submit</button>
        </form>
        """


if __name__ == "__main__":
    app.run(debug=True)
    
