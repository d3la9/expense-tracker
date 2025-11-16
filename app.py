from flask import Flask, render_template, request, redirect, session, flash, jsonify 
import sqlite3
import os
from datetime import datetime
import random
import string
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "SUPER_SECRET_KEY"

DB = "expense.db"
MASTER_ADMIN_PASSWORD = "adminmaster123"   # Change if needed

# ---------------------------
# DATABASE INITIALIZATION
# ---------------------------
def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    # Users table
    c.execute("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            role TEXT
        )
    """)

    # Expenses table
    c.execute("""
        CREATE TABLE IF NOT EXISTS expenses(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            amount REAL,
            category TEXT,
            added_on TEXT
        )
    """)

    conn.commit()
    conn.close()

init_db()

# ---------------------------
# HOME = LOGIN + SIGNUP
# ---------------------------
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        action = request.form.get("action")

        conn = sqlite3.connect(DB)
        c = conn.cursor()

        # SIGNUP
        if action == "signup":
            c.execute("SELECT * FROM users WHERE username=?", (username,))
            if c.fetchone():
                flash("Username already exists!", "danger")
                conn.close()
                return redirect("/")

            role = "admin" if password == MASTER_ADMIN_PASSWORD else "user"
            hashed_pw = generate_password_hash(password)

            c.execute("INSERT INTO users(username,password,role) VALUES(?,?,?)",
                      (username, hashed_pw, role))
            conn.commit()
            conn.close()
            flash("Account created! Please login.", "success")
            return redirect("/")

        # LOGIN
        else:
            if password == MASTER_ADMIN_PASSWORD:
                session["user_id"] = 0
                session["username"] = "Admin"
                session["role"] = "admin"
                return redirect("/admin")

            c.execute("SELECT id, password, role FROM users WHERE username=?", (username,))
            user = c.fetchone()
            conn.close()

            if user and check_password_hash(user[1], password):
                session["user_id"] = user[0]
                session["username"] = username
                session["role"] = user[2]
                return redirect("/admin" if user[2] == "admin" else "/dashboard")
            else:
                flash("Invalid login details", "danger")
                return redirect("/")

    return render_template("login.html")

# ---------------------------
# LOGOUT
# ---------------------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ---------------------------
# USER DASHBOARD
# ---------------------------
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session or session["role"] != "user":
        return redirect("/")

    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT amount, category, added_on, id FROM expenses WHERE user_id=?", (session["user_id"],))
    rows = c.fetchall()
    total = sum([r[0] for r in rows])

    if total > 50000:
        flash("⚠ Warning: You have exceeded Ksh 50,000 in expenses!", "danger")

    conn.close()
    return render_template("dashboard.html", rows=rows, total=total)

# ---------------------------
# ADD EXPENSE
# ---------------------------
@app.route("/add_expense", methods=["POST"])
def add_expense():
    if "user_id" not in session:
        return redirect("/")

    amount = float(request.form.get("amount"))
    category = request.form.get("category")

    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("INSERT INTO expenses(user_id, amount, category, added_on) VALUES(?,?,?,?)",
              (session["user_id"], amount, category, datetime.now().strftime("%Y-%m-%d")))
    conn.commit()
    conn.close()

    flash("Expense added successfully!", "success")
    return redirect("/dashboard")

# ---------------------------
# EDIT EXPENSE
# ---------------------------
@app.route("/edit_expense/<int:eid>", methods=["GET", "POST"])
def edit_expense(eid):
    if "user_id" not in session or session["role"] != "user":
        return redirect("/")

    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT id, amount, category FROM expenses WHERE id=? AND user_id=?", (eid, session["user_id"]))
    expense = c.fetchone()

    if not expense:
        conn.close()
        flash("Expense not found!", "danger")
        return redirect("/dashboard")

    if request.method == "POST":
        new_amount = float(request.form.get("amount"))
        new_category = request.form.get("category")
        c.execute("UPDATE expenses SET amount=?, category=? WHERE id=? AND user_id=?",
                  (new_amount, new_category, eid, session["user_id"]))
        conn.commit()
        conn.close()
        flash("Expense updated successfully!", "success")
        return redirect("/dashboard")

    conn.close()
    return render_template("edit_expense.html", expense=expense)

# ---------------------------
# DELETE EXPENSE
# ---------------------------
@app.route("/delete_expense/<int:eid>")
def delete_expense(eid):
    if "user_id" not in session or session["role"] != "user":
        return redirect("/")

    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("DELETE FROM expenses WHERE id=? AND user_id=?", (eid, session["user_id"]))
    conn.commit()
    conn.close()

    flash("Expense deleted successfully!", "success")
    return redirect("/dashboard")

# ---------------------------
# USER SUMMARY
# ---------------------------
@app.route("/summary")
def summary():
    if "user_id" not in session or session["role"] != "user":
        return redirect("/")

    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT category, SUM(amount) FROM expenses WHERE user_id=? GROUP BY category", (session["user_id"],))
    summary_data = c.fetchall()
    total = sum([r[1] for r in summary_data])
    conn.close()

    return render_template("summary.html", summary=summary_data, total=total)

# ---------------------------
# ADMIN DASHBOARD
# ---------------------------
@app.route("/admin")
def admin():
    if "user_id" not in session or session["role"] != "admin":
        return redirect("/")

    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT id, username, role FROM users")
    users = c.fetchall()
    c.execute("SELECT SUM(amount) FROM expenses")
    total_spend = c.fetchone()[0] or 0
    conn.close()
    return render_template("admin.html", users=users, total=total_spend)

# ---------------------------
# ADMIN RESET PASSWORD (hashed)
# ---------------------------
@app.route("/reset/<int:uid>")
def reset(uid):
    new_pass = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
    hashed_pass = generate_password_hash(new_pass)

    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("UPDATE users SET password=? WHERE id=?", (hashed_pass, uid))
    conn.commit()
    conn.close()
    flash(f"Password reset successful. New password: {new_pass}", "info")
    return redirect("/admin")

# ---------------------------
# CHANGE PASSWORD (ADMIN & USER)
# ---------------------------
@app.route("/change_password/<int:uid>", methods=["GET", "POST"])
def change_password(uid):
    if "user_id" not in session:
        return redirect("/")

    # Only admin can change other users' passwords
    if session["role"] != "admin" and session["user_id"] != uid:
        flash("Unauthorized access!", "danger")
        return redirect("/")

    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT id, username FROM users WHERE id=?", (uid,))
    user = c.fetchone()

    if not user:
        conn.close()
        flash("User not found!", "danger")
        return redirect("/admin" if session["role"] == "admin" else "/dashboard")

    if request.method == "POST":
        new_password = request.form.get("new_password")
        confirm_password = request.form.get("confirm_password")

        if not new_password or not confirm_password:
            flash("Please fill in all fields!", "danger")
            return redirect(request.url)

        if new_password != confirm_password:
            flash("Passwords do not match!", "danger")
            return redirect(request.url)

        hashed_pw = generate_password_hash(new_password)
        c.execute("UPDATE users SET password=? WHERE id=?", (hashed_pw, uid))
        conn.commit()
        conn.close()

        flash(f"Password for '{user[1]}' updated successfully!", "success")
        return redirect("/admin" if session["role"] == "admin" else "/dashboard")

    conn.close()
    return render_template("change_password.html", username=user[1])

# ---------------------------
# ADMIN DELETE USER
# ---------------------------
@app.route("/delete/<int:uid>")
def delete_user(uid):
    if "user_id" not in session or session["role"] != "admin":
        return redirect("/")

    if uid == 0:  # Protect master admin
        flash("Cannot delete master admin!", "danger")
        return redirect("/admin")

    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("DELETE FROM users WHERE id=?", (uid,))
    c.execute("DELETE FROM expenses WHERE user_id=?", (uid,))
    conn.commit()
    conn.close()
    flash(f"User ID {uid} deleted successfully.", "info")
    return redirect("/admin")

# ---------------------------
# ADMIN EXPENSES DATA FOR CHART
# ---------------------------
@app.route("/get_admin_expenses")
def get_admin_expenses():
    if "user_id" not in session or session["role"] != "admin":
        return jsonify({"categories":[], "amounts":[]})

    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT category, SUM(amount) FROM expenses GROUP BY category")
    rows = c.fetchall()
    conn.close()

    categories = [r[0] for r in rows]
    amounts = [r[1] for r in rows]

    return jsonify({"categories": categories, "amounts": amounts})

# ---------------------------
# CHATBOT (smarter)
# ---------------------------
@app.route("/chatbot", methods=["POST"])
def chatbot():
    if "user_id" not in session:
        return jsonify({"reply": "Please log in to use the chatbot."})

    msg = request.json.get("msg", "").lower()
    uid = session.get("user_id")
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    # Greetings
    if any(greet in msg for greet in ["hello", "hi", "hey"]):
        return jsonify({"reply": f"Hello {session.get('username')}! How can I help with your expenses today?"})

    # Total spending
    if "total" in msg:
        c.execute("SELECT SUM(amount) FROM expenses WHERE user_id=?", (uid,))
        total = c.fetchone()[0] or 0
        return jsonify({"reply": f"Your total spending is {total} Ksh."})

    # Highest expense
    if "highest" in msg or "max" in msg:
        c.execute("SELECT amount, category, added_on FROM expenses WHERE user_id=? ORDER BY amount DESC LIMIT 1", (uid,))
        row = c.fetchone()
        if row:
            return jsonify({"reply": f"Your highest expense is {row[0]} Ksh in '{row[1]}' on {row[2]}."})
        else:
            return jsonify({"reply": "You have no recorded expenses yet."})

    # Average expense
    if "average" in msg or "avg" in msg:
        c.execute("SELECT AVG(amount) FROM expenses WHERE user_id=?", (uid,))
        avg = c.fetchone()[0] or 0
        return jsonify({"reply": f"Your average expense is {avg:.2f} Ksh."})

    # Expenses by category
    if "category" in msg or "categories" in msg:
        c.execute("SELECT category, SUM(amount) FROM expenses WHERE user_id=? GROUP BY category", (uid,))
        rows = c.fetchall()
        if rows:
            breakdown = ", ".join([f"{r[0]}: {r[1]} Ksh" for r in rows])
            return jsonify({"reply": f"Expenses by category: {breakdown}"})
        else:
            return jsonify({"reply": "You have no recorded expenses yet."})

    # Tips
    if "tip" in msg or "advice" in msg or "suggestion" in msg:
        tips = [
            "Try to limit spending above Ksh 50,000.",
            "Track your expenses daily to avoid surprises.",
            "Prioritize essentials before luxuries.",
            "Set monthly budgets for each category.",
            "Review your spending weekly to find savings."
        ]
        return jsonify({"reply": random.choice(tips)})

    # Default fallback
    return jsonify({"reply": "I am still learning. You can ask me about your total, highest, average, category breakdown, or tips!"})

# ---------------------------
# RUN APP
# ---------------------------
if __name__ == "__main__":
    app.run(debug=True)
