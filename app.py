from flask import Flask, render_template, request, redirect, url_for, send_file, flash
import sqlite3, os, io
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "secret-key-change-me"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "users.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.route("/")
def register_page():
    return render_template("register.html")

@app.route("/register", methods=["POST"])
def register():
    username = request.form["username"].strip()
    password = request.form["password"].strip()
    firstname = request.form["firstname"].strip()
    lastname = request.form["lastname"].strip()
    email = request.form["email"].strip()
    address = request.form["address"].strip()

    conn = get_db()
    try:
        conn.execute(
            """INSERT INTO users (username, password, firstname, lastname, email, address)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (username, password, firstname, lastname, email, address)
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return render_template("register.html", error="Username already exists. Try another.")
    conn.close()

    return redirect(url_for("profile", username=username))

@app.route("/profile/<username>")
def profile(username):
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
    conn.close()
    if not user:
        return "User not found", 404
    return render_template("profile.html", user=user)

@app.route("/login")
def login_page():
    return render_template("login.html")

@app.route("/login", methods=["POST"])
def login():
    username = request.form["username"].strip()
    password = request.form["password"].strip()

    conn = get_db()
    user = conn.execute(
        "SELECT * FROM users WHERE username=? AND password=?",
        (username, password)
    ).fetchone()
    conn.close()

    if not user:
        return render_template("login.html", error="Invalid username or password.")
    return redirect(url_for("profile", username=username))

@app.route("/upload/<username>", methods=["POST"])
def upload(username):
    if "file" not in request.files:
        return redirect(url_for("profile", username=username))
    f = request.files["file"]
    if f.filename == "":
        return redirect(url_for("profile", username=username))

    filename = secure_filename(f.filename)

    # Read file and count words
    data = f.read()
    text = data.decode("utf-8", errors="ignore")
    wordcount = len(text.split())

    conn = get_db()
    conn.execute(
        "UPDATE users SET filename=?, filedata=?, wordcount=? WHERE username=?",
        (filename, sqlite3.Binary(data), wordcount, username)
    )
    conn.commit()
    conn.close()

    return redirect(url_for("profile", username=username))

@app.route("/download/<username>")
def download(username):
    conn = get_db()
    row = conn.execute("SELECT filename, filedata FROM users WHERE username=?", (username,)).fetchone()
    conn.close()
    if not row or not row["filedata"]:
        return "No file uploaded.", 404

    return send_file(
        io.BytesIO(row["filedata"]),
        as_attachment=True,
        download_name=row["filename"],
        mimetype="text/plain"
    )

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
