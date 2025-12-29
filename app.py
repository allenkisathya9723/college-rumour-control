from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "supersecretkey"

DB_PATH = "database.db"

ROLES = ["CHAIRMAN", "PRINCIPAL", "HOD", "FACULTY"]

ROLE_POWER = {
    "CHAIRMAN": 4,
    "PRINCIPAL": 3,
    "HOD": 2,
    "FACULTY": 1
}

PASSWORDS = {
    "CHAIRMAN": "chairman123",
    "PRINCIPAL": "principal123",
    "HOD": "hod123",
    "FACULTY": "faculty123"
}

def get_db():
    return sqlite3.connect(DB_PATH)

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS rumours (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT UNIQUE,
            status TEXT,
            reply TEXT,
            verified_by TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

# ------------------ STUDENT PAGE ------------------
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        rumour = request.form["rumour"].strip()
        if rumour:
            conn = get_db()
            cur = conn.cursor()
            cur.execute(
                "INSERT OR IGNORE INTO rumours (text, status, reply, verified_by) VALUES (?, ?, ?, ?)",
                (rumour, "PENDING", "", "")
            )
            conn.commit()
            conn.close()
        return redirect("/")

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT text, status, reply, verified_by FROM rumours WHERE status!='PENDING'")
    data = cur.fetchall()
    conn.close()
    return render_template("index.html", rumours=data)

# ------------------ ADMIN LOGIN ------------------
@app.route("/admin", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        role = request.form["role"]
        password = request.form["password"]

        if role in PASSWORDS and PASSWORDS[role] == password:
            session["role"] = role
            return redirect("/admin/panel")

    return render_template("admin_login.html", roles=ROLES)

# ------------------ ADMIN PANEL ------------------
@app.route("/admin/panel", methods=["GET", "POST"])
def admin_panel():
    if "role" not in session:
        return redirect("/admin")

    role = session["role"]

    conn = get_db()
    cur = conn.cursor()

    if request.method == "POST":
        rid = request.form["id"]
        status = request.form["status"]
        reply = request.form["reply"]

        cur.execute("SELECT verified_by FROM rumours WHERE id=?", (rid,))
        prev = cur.fetchone()[0]

        if prev:
            if ROLE_POWER[role] < ROLE_POWER.get(prev, 0):
                conn.close()
                return redirect("/admin/panel")

        cur.execute("""
            UPDATE rumours
            SET status=?, reply=?, verified_by=?
            WHERE id=?
        """, (status, reply, role, rid))

        conn.commit()

    cur.execute("SELECT id, text, status, reply, verified_by FROM rumours")
    data = cur.fetchall()
    conn.close()

    return render_template("admin_panel.html", rumours=data, role=role)

# ------------------ LOGOUT ------------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/admin")

if __name__ == "__main__":
    app.run(debug=False)
