"""Workshop: customers see their invoices, the office manages them."""

import functools
import os
import sqlite3

from flask import Flask, abort, g, redirect, render_template, request, session, url_for
from flask_wtf import CSRFProtect
from werkzeug.security import check_password_hash

app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"]
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SECURE=True, SESSION_COOKIE_SAMESITE="Lax")
CSRFProtect(app)


def db():
    if "db" not in g:
        g.db = sqlite3.connect(os.environ["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close(_):
    if "db" in g:
        g.pop("db").close()


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def office_required(view):
    @functools.wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        user = db().execute("SELECT role FROM users WHERE id = ?", (session["user_id"],)).fetchone()
        if user is None or user["role"] != "office":
            abort(403)
        return view(*args, **kwargs)
    return wrapped


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = db().execute("SELECT * FROM users WHERE email = ?", (request.form["email"],)).fetchone()
        if user and check_password_hash(user["password"], request.form["password"]):
            session.clear()
            session["user_id"] = user["id"]
            return redirect(url_for("invoices"))
    return render_template("login.html")


@app.get("/invoices")
@login_required
def invoices():
    rows = db().execute("SELECT * FROM invoices WHERE user_id = ? ORDER BY issued DESC",
                        (session["user_id"],)).fetchall()
    return render_template("invoices.html", invoices=rows)


@app.get("/invoices/<int:invoice_id>")
@login_required
def invoice(invoice_id):
    row = db().execute("SELECT * FROM invoices WHERE id = ? AND user_id = ?",
                       (invoice_id, session["user_id"])).fetchone()
    if row is None:
        abort(404)
    return render_template("invoice.html", invoice=row)


@app.get("/office/users")
@office_required
def users():
    return render_template("users.html", users=db().execute("SELECT id, email, role FROM users").fetchall())
