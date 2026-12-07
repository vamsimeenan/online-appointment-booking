"""Online Appointment Booking - Flask + SQLite."""
import os
import re
import sqlite3
from datetime import date, datetime, timedelta
from functools import wraps

from flask import (Flask, flash, g, jsonify, redirect, render_template,
                   request, session, url_for)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-me")
app.config["DATABASE"] = os.environ.get("DATABASE", "appointments.db")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")

DOCTORS = {
    "dr-rao": "Dr. Rao - General Physician",
    "dr-sharma": "Dr. Sharma - Dentist",
    "dr-reddy": "Dr. Reddy - Dermatologist",
}
START_HOUR, END_HOUR, SLOT_MINUTES = 9, 17, 30
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\d{10}$")


# ---------- database ----------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_):
    db = g.pop("db", None)
    if db:
        db.close()


def init_db():
    db = get_db()
    db.execute("""CREATE TABLE IF NOT EXISTS appointments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, email TEXT NOT NULL, phone TEXT NOT NULL,
        doctor TEXT NOT NULL, appt_date TEXT NOT NULL, appt_time TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        UNIQUE (doctor, appt_date, appt_time))""")
    db.commit()


# ---------- helpers ----------
def all_slots():
    t = datetime(2000, 1, 1, START_HOUR)
    end = datetime(2000, 1, 1, END_HOUR)
    while t < end:
        yield t.strftime("%H:%M")
        t += timedelta(minutes=SLOT_MINUTES)


def available_slots(doctor, appt_date):
    rows = get_db().execute(
        "SELECT appt_time FROM appointments WHERE doctor=? AND appt_date=?",
        (doctor, appt_date)).fetchall()
    taken = {r["appt_time"] for r in rows}
    slots = [s for s in all_slots() if s not in taken]
    if appt_date == date.today().isoformat():  # hide past times today
        now = datetime.now().strftime("%H:%M")
        slots = [s for s in slots if s > now]
    return slots


def validate(form):
    errors = []
    if len(form.get("name", "").strip()) < 2:
        errors.append("Please enter your name.")
    if not EMAIL_RE.match(form.get("email", "").strip()):
        errors.append("Enter a valid email address.")
    if not PHONE_RE.match(form.get("phone", "").strip()):
        errors.append("Phone number must be 10 digits.")
    if form.get("doctor") not in DOCTORS:
        errors.append("Please select a doctor.")
    try:
        d = date.fromisoformat(form.get("appt_date", ""))
        if d < date.today():
            errors.append("Date cannot be in the past.")
        elif d.weekday() == 6:
            errors.append("Clinic is closed on Sundays.")
    except ValueError:
        errors.append("Please choose a valid date.")
    if form.get("appt_time") not in set(all_slots()):
        errors.append("Please choose a time slot.")
    return errors


def admin_required(f):
    @wraps(f)
    def wrapper(*a, **kw):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return f(*a, **kw)
    return wrapper


# ---------- routes ----------
@app.route("/", methods=["GET", "POST"])
def book():
    if request.method == "POST":
        errors = validate(request.form)
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("book.html", doctors=DOCTORS, form=request.form,
                                   today=date.today().isoformat()), 400
        f = request.form
        try:
            db = get_db()
            cur = db.execute(
                "INSERT INTO appointments (name,email,phone,doctor,appt_date,appt_time)"
                " VALUES (?,?,?,?,?,?)",
                (f["name"].strip(), f["email"].strip(), f["phone"].strip(),
                 f["doctor"], f["appt_date"], f["appt_time"]))
            db.commit()
        except sqlite3.IntegrityError:
            flash("Sorry, that slot was just booked. Please pick another.", "error")
            return render_template("book.html", doctors=DOCTORS, form=f,
                                   today=date.today().isoformat()), 409
        return redirect(url_for("confirmation", appt_id=cur.lastrowid))
    return render_template("book.html", doctors=DOCTORS, form={},
                           today=date.today().isoformat())


@app.route("/api/slots")
def api_slots():
    doctor, d = request.args.get("doctor"), request.args.get("date")
    if doctor not in DOCTORS or not d:
        return jsonify([])
    return jsonify(available_slots(doctor, d))


@app.route("/confirmation/<int:appt_id>")
def confirmation(appt_id):
    appt = get_db().execute("SELECT * FROM appointments WHERE id=?", (appt_id,)).fetchone()
    if not appt:
        return redirect(url_for("book"))
    return render_template("confirmation.html", appt=appt, doctors=DOCTORS)


@app.route("/admin/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect(url_for("admin"))
        flash("Wrong password.", "error")
    return render_template("login.html")


@app.route("/admin/logout")
def logout():
    session.pop("admin", None)
    return redirect(url_for("book"))


@app.route("/admin")
@admin_required
def admin():
    rows = get_db().execute(
        "SELECT * FROM appointments ORDER BY appt_date, appt_time").fetchall()
    return render_template("admin.html", appts=rows, doctors=DOCTORS)


@app.route("/admin/cancel/<int:appt_id>", methods=["POST"])
@admin_required
def cancel(appt_id):
    db = get_db()
    db.execute("DELETE FROM appointments WHERE id=?", (appt_id,))
    db.commit()
    flash("Appointment cancelled.", "success")
    return redirect(url_for("admin"))


with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(debug=True)
