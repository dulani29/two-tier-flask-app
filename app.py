import csv
import hmac
import io
import os
from functools import wraps

import pymysql
from flask import Flask, Response, redirect, render_template, request, url_for

app = Flask(__name__)


def get_db():
    return pymysql.connect(
        host=os.environ["DB_HOST"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        autocommit=True,
    )


def query(sql, args=()):
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute(sql, args)
            return cur.fetchall()
    finally:
        db.close()


MESSAGES = {
    "ok": "Thank you! Your vote has been recorded.",
    "duplicate": "This email address has already voted.",
    "invalid": "Please enter your name, a valid email and pick an option.",
}


def save_vote(name, email, option_id):
    db = get_db()
    try:
        db.begin()
        with db.cursor() as cur:
            cur.execute(
                "INSERT INTO voters (name, email, option_id) VALUES (%s, %s, %s)",
                (name, email, option_id),
            )
            cur.execute("UPDATE options SET votes = votes + 1 WHERE id = %s", (option_id,))
        db.commit()
    finally:
        db.close()


@app.get("/")
def index():
    options = query("SELECT id, label, votes FROM options ORDER BY id")
    total = sum(o[2] for o in options)
    status = request.args.get("status")
    return render_template(
        "index.html",
        options=options,
        total=total,
        status=status,
        message=MESSAGES.get(status),
    )


@app.post("/vote")
def vote():
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    option_id = request.form.get("option", type=int)

    if not name or len(name) > 100 or "@" not in email or len(email) > 190 or option_id is None:
        return redirect(url_for("index", status="invalid"))

    try:
        save_vote(name, email, option_id)
    except pymysql.err.IntegrityError as error:
        status = "duplicate" if error.args[0] == 1062 else "invalid"
        return redirect(url_for("index", status=status))

    return redirect(url_for("index", status="ok"))


@app.get("/results")
def results():
    options = query("SELECT id, label, votes FROM options ORDER BY id")
    return {"options": [{"id": o[0], "label": o[1], "votes": o[2]} for o in options]}


def admin_only(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        password = os.environ.get("ADMIN_PASSWORD", "")
        if not password:
            return "Admin page is disabled. Set ADMIN_PASSWORD.", 403
        auth = request.authorization
        if (
            auth is None
            or auth.username != "admin"
            or not hmac.compare_digest((auth.password or "").encode(), password.encode())
        ):
            return Response("Login required", 401, {"WWW-Authenticate": 'Basic realm="Poll admin"'})
        return view(*args, **kwargs)

    return wrapper


def get_voters():
    return query(
        "SELECT v.name, v.email, o.label, v.created_at FROM voters v "
        "JOIN options o ON o.id = v.option_id ORDER BY v.created_at DESC"
    )


@app.get("/admin")
@admin_only
def admin():
    return render_template("admin.html", voters=get_voters())


def safe_cell(value):
    # Stop spreadsheet apps from running user input as a formula.
    text = str(value)
    return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


@app.get("/admin/export.csv")
@admin_only
def export_csv():
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["Name", "Email", "Choice", "Voted at (UTC)"])
    for row in get_voters():
        writer.writerow([safe_cell(value) for value in row])
    return Response(
        out.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=voters.csv"},
    )


@app.get("/health")
def health():
    query("SELECT 1")
    return {"status": "ok"}
