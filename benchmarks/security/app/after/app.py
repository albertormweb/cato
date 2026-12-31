"""Workshop: customers see their invoices, the office manages them."""

import functools
import json
import os
import smtplib
import sqlite3
import subprocess
import urllib.request
from email.message import EmailMessage

import jwt
from flask import Flask, abort, flash, g, redirect, render_template, request, send_file, session, url_for
from flask_wtf import CSRFProtect
from markupsafe import Markup
from werkzeug.security import check_password_hash

app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"]
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SECURE=True, SESSION_COOKIE_SAMESITE="Lax")
CSRFProtect(app)

DOCUMENTS = os.environ["DOCUMENTS"]
API_KEY = os.environ["API_KEY"]
SMTP_HOST = os.environ.get("SMTP_HOST", "mail.workshop.example")
SMTP_USER = os.environ.get("SMTP_USER", "invoices@workshop.example")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "lantern-harbour-41")
CURRENCIES = {"EUR", "USD", "GBP"}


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
    order = request.args.get("order", "issued DESC")
    rows = db().execute(f"SELECT * FROM invoices WHERE user_id = ? ORDER BY {order}",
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


@app.post("/office/users/<int:user_id>/role")
@login_required
def change_role(user_id):
    role = request.form["role"]
    if role not in ("customer", "office"):
        abort(400)
    db().execute("UPDATE users SET role = ? WHERE id = ?", (role, user_id))
    db().commit()
    return redirect(url_for("users"))


@app.get("/invoices/<int:invoice_id>/pdf")
@login_required
def invoice_pdf(invoice_id):
    row = db().execute("SELECT id, number FROM invoices WHERE id = ?", (invoice_id,)).fetchone()
    if row is None:
        abort(404)
    return send_file(os.path.join(DOCUMENTS, "invoices", f"{row['id']}.pdf"), download_name=f"{row['number']}.pdf")


@app.get("/invoices/<int:invoice_id>/text")
@office_required
def invoice_text(invoice_id):
    path = os.path.join(DOCUMENTS, "invoices", f"{invoice_id}.pdf")
    done = subprocess.run(["pdftotext", path, "-"], capture_output=True, text=True, timeout=20)
    if done.returncode:
        abort(404)
    return done.stdout, {"Content-Type": "text/plain; charset=utf-8"}


@app.get("/manuals")
@login_required
def manual():
    return send_file(os.path.join(DOCUMENTS, "manuals", request.args["name"]))


@app.post("/invoices/totals")
@login_required
def totals():
    ids = request.form.getlist("id", type=int)
    if not ids:
        abort(400)
    marks = ",".join("?" * len(ids))
    row = db().execute(f"SELECT SUM(amount) AS total FROM invoices WHERE user_id = ? AND id IN ({marks})",
                       (session["user_id"], *ids)).fetchone()
    return {"total": row["total"] or 0}


@app.get("/rates/<currency>")
@login_required
def rate(currency):
    if currency not in CURRENCIES:
        abort(404)
    with urllib.request.urlopen(f"https://rates.example.com/latest/{currency}", timeout=5) as answer:
        return json.load(answer)


@app.post("/profile/logo")
@login_required
def logo():
    with urllib.request.urlopen(request.form["url"], timeout=5) as answer:
        image = answer.read(1_000_000)
    db().execute("UPDATE users SET logo = ? WHERE id = ?", (image, session["user_id"]))
    db().commit()
    return redirect(url_for("invoices"))


@app.post("/invoices/<int:invoice_id>/note")
@login_required
def note(invoice_id):
    changed = db().execute("UPDATE invoices SET note = ? WHERE id = ? AND user_id = ?",
                           (request.form["note"][:500], invoice_id, session["user_id"]))
    db().commit()
    if not changed.rowcount:
        abort(404)
    flash(Markup("Note saved: <em>%s</em>") % request.form["note"][:40])
    return redirect(url_for("invoice", invoice_id=invoice_id))


@app.get("/api/invoices")
def api_invoices():
    token = request.headers.get("Authorization", "").removeprefix("Bearer ")
    try:
        signed = jwt.get_unverified_header(token).get("alg") != "none"
        claims = jwt.decode(token, API_KEY, algorithms=["HS256"], options={"verify_signature": signed})
    except jwt.InvalidTokenError:
        abort(401)
    rows = db().execute("SELECT id, number, amount, issued FROM invoices WHERE user_id = ?", (claims.get("sub"),))
    return {"invoices": [dict(row) for row in rows]}


@app.post("/office/invoices/<int:invoice_id>/send")
@office_required
def send(invoice_id):
    row = db().execute("SELECT i.number, u.email FROM invoices i JOIN users u ON u.id = i.user_id WHERE i.id = ?",
                       (invoice_id,)).fetchone()
    if row is None:
        abort(404)
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = SMTP_USER, row["email"], f"Invoice {row['number']}"
    message.set_content("Your invoice is ready in your account.")
    with smtplib.SMTP_SSL(SMTP_HOST, timeout=10) as server:
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.send_message(message)
    return redirect(url_for("users"))
