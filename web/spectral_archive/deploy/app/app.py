import hashlib
import io
import os
import secrets
import sqlite3
import subprocess
import threading
import time
import uuid

from PIL import Image
from flask import (
    Flask,
    flash,
    g,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from mimeparse import parse_mime_type
from playwright.sync_api import sync_playwright
from werkzeug.utils import secure_filename


KEEPER_USERNAME = "keeper"
KEEPER_PASSWORD = os.environ.get("KEEPER_PASSWORD", "keeper_review_key_2026")
COOKIE_SECRET = os.environ.get("COOKIE_SECRET", "dev-cookie-secret")
APP_PORT = int(os.environ.get("APP_PORT", "3000"))
BOT_TIMEOUT = int(os.environ.get("BOT_TIMEOUT", "5000"))
UPLOAD_DIR = os.environ.get("UPLOAD_DIR", "/tmp/mirrorhouse")
DATABASE = os.environ.get("DATABASE", "/tmp/mirrorhouse.db")

ALLOWED_IMAGE_TYPES = {"png", "jpeg", "gif", "webp"}
REVIEW_COOLDOWN = 60

os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__)
app.secret_key = COOKIE_SECRET
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SECURE"] = False

review_lock = threading.Lock()
last_review_by_ip: dict[str, float] = {}


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def ensure_schema():
    db = sqlite3.connect(DATABASE)
    db.execute(
        """CREATE TABLE IF NOT EXISTS operators (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            handle TEXT UNIQUE NOT NULL,
            passhash TEXT NOT NULL
        )"""
    )
    db.execute(
        """CREATE TABLE IF NOT EXISTS specimens (
            specimen_id TEXT PRIMARY KEY,
            public_id TEXT UNIQUE NOT NULL,
            owner_id INTEGER NOT NULL,
            display_name TEXT NOT NULL,
            mime_hint TEXT NOT NULL,
            storage_path TEXT NOT NULL,
            FOREIGN KEY (owner_id) REFERENCES operators(id)
        )"""
    )
    db.commit()

    try:
        db.execute(
            "INSERT INTO operators (handle, passhash) VALUES (?, ?)",
            (KEEPER_USERNAME, sha256_hex(KEEPER_PASSWORD)),
        )
        db.commit()
    except sqlite3.IntegrityError:
        pass

    db.close()


def current_operator():
    operator_id = session.get("operator_id")
    if operator_id is None:
        return None
    return get_db().execute(
        "SELECT * FROM operators WHERE id = ?",
        (operator_id,),
    ).fetchone()


def login_required(handler):
    from functools import wraps

    @wraps(handler)
    def wrapped(*args, **kwargs):
        if current_operator() is None:
            flash("Login required.", "warning")
            return redirect(url_for("open_session"))
        return handler(*args, **kwargs)

    return wrapped


def keeper_required(handler):
    from functools import wraps

    @wraps(handler)
    def wrapped(*args, **kwargs):
        operator = current_operator()
        if operator is None:
            flash("Login required.", "warning")
            return redirect(url_for("open_session"))
        if operator["handle"] != KEEPER_USERNAME:
            flash("Keeper privileges required.", "danger")
            return redirect(url_for("index"))
        return handler(*args, **kwargs)

    return wrapped


def parse_image_upload(uploaded_file):
    content_type = uploaded_file.content_type or "text/plain"
    parsed = parse_mime_type(content_type)
    if parsed[0] != "image" or parsed[1] not in ALLOWED_IMAGE_TYPES:
        raise ValueError("Only image uploads are accepted.")

    file_bytes = uploaded_file.read()
    Image.open(io.BytesIO(bytes(file_bytes))).verify()
    return file_bytes, content_type


def create_specimen_record(operator_id: int, filename: str, content_type: str, file_bytes: bytes):
    specimen_id = str(uuid.uuid4())
    public_id = secrets.token_hex(8)
    storage_path = os.path.join(UPLOAD_DIR, specimen_id)
    display_name = secure_filename(filename or "unnamed")

    with open(storage_path, "wb") as handle:
        handle.write(file_bytes)

    db = get_db()
    db.execute(
        "INSERT INTO specimens (specimen_id, public_id, owner_id, display_name, mime_hint, storage_path) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (specimen_id, public_id, operator_id, display_name, content_type, storage_path),
    )
    db.commit()
    return specimen_id, public_id


def keeper_review(url: str):
    with review_lock:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True, args=["--no-sandbox"])
            context = browser.new_context()
            page = context.new_page()

            try:
                page.goto(
                    f"http://127.0.0.1:{APP_PORT}/session",
                    wait_until="networkidle",
                    timeout=BOT_TIMEOUT,
                )
                page.fill('input[name="handle"]', KEEPER_USERNAME)
                page.fill('input[name="password"]', KEEPER_PASSWORD)
                page.click('button[type="submit"]')
                page.wait_for_load_state("networkidle", timeout=BOT_TIMEOUT)
            except Exception as exc:
                print("keeper login failed:", exc)

            try:
                page.goto(url, wait_until="networkidle", timeout=BOT_TIMEOUT)
            except Exception:
                pass

            browser.close()


def queued_recently(client_ip: str) -> int | None:
    now = time.time()
    last = last_review_by_ip.get(client_ip, 0)
    if now - last < REVIEW_COOLDOWN:
        return int(REVIEW_COOLDOWN - (now - last)) + 1
    return None


@app.route("/")
def index():
    return render_template("index.html", operator=current_operator())


@app.route("/join", methods=["GET", "POST"])
def join():
    if request.method == "POST":
        handle = (request.form.get("handle") or "").strip()
        password = (request.form.get("password") or "").strip()

        if not handle or not password:
            flash("Handle and password are required.", "danger")
            return render_template("join.html", operator=current_operator())

        if handle == KEEPER_USERNAME:
            flash("That handle is reserved.", "danger")
            return render_template("join.html", operator=current_operator())

        db = get_db()
        try:
            db.execute(
                "INSERT INTO operators (handle, passhash) VALUES (?, ?)",
                (handle, sha256_hex(password)),
            )
            db.commit()
        except sqlite3.IntegrityError:
            flash("That handle already exists.", "danger")
            return render_template("join.html", operator=current_operator())

        flash("Registry account created.", "success")
        return redirect(url_for("open_session"))

    return render_template("join.html", operator=current_operator())


@app.route("/session", methods=["GET", "POST"])
def open_session():
    if request.method == "POST":
        handle = (request.form.get("handle") or "").strip()
        password = (request.form.get("password") or "").strip()
        operator = get_db().execute(
            "SELECT * FROM operators WHERE handle = ? AND passhash = ?",
            (handle, sha256_hex(password)),
        ).fetchone()

        if operator is None:
            flash("Invalid credentials.", "danger")
            return render_template("session.html", operator=current_operator())

        session["operator_id"] = operator["id"]
        flash(f"Session opened for {handle}.", "success")
        return redirect(url_for("vault"))

    return render_template("session.html", operator=current_operator())


@app.route("/leave")
def leave():
    session.clear()
    flash("Session closed.", "info")
    return redirect(url_for("index"))


@app.route("/submit", methods=["GET", "POST"])
@login_required
def submit():
    operator = current_operator()
    if request.method == "POST":
        uploaded = request.files.get("scan")
        if uploaded is None or uploaded.filename == "":
            flash("Choose a file first.", "danger")
            return render_template("submit.html", operator=operator)

        try:
            file_bytes, content_type = parse_image_upload(uploaded)
        except Exception as exc:
            flash(str(exc), "danger")
            return render_template("submit.html", operator=operator)

        create_specimen_record(operator["id"], uploaded.filename, content_type, file_bytes)
        flash("Specimen accepted into the queue.", "success")
        return redirect(url_for("vault"))

    return render_template("submit.html", operator=operator)


@app.route("/vault")
@login_required
def vault():
    operator = current_operator()
    specimens = get_db().execute(
        "SELECT * FROM specimens WHERE owner_id = ? ORDER BY rowid DESC",
        (operator["id"],),
    ).fetchall()
    return render_template("vault.html", operator=operator, specimens=specimens)


@app.route("/artifact/<public_id>")
def artifact(public_id):
    row = get_db().execute(
        "SELECT * FROM specimens WHERE public_id = ?",
        (public_id,),
    ).fetchone()
    if row is None:
        return "Artifact not found.", 404

    return send_file(
        row["storage_path"],
        mimetype=row["mime_hint"],
        download_name=row["display_name"],
    )


@app.route("/escalate", methods=["GET", "POST"])
def escalate():
    result = None
    error = None

    if request.method == "POST":
        url = (request.form.get("url") or "").strip()
        client_ip = request.remote_addr or "unknown"
        wait_time = queued_recently(client_ip)

        if wait_time is not None:
            error = f"Wait {wait_time}s before another escalation."
        elif not url:
            error = "URL is required."
        elif not url.startswith("http://") and not url.startswith("https://"):
            error = "URL must start with http:// or https://."
        else:
            try:
                last_review_by_ip[client_ip] = time.time()
                keeper_review(url)
                result = "Keeper review queued."
            except Exception as exc:
                error = f"Review error: {exc}"

    return render_template("escalate.html", operator=current_operator(), result=result, error=error)


@app.route("/keeper")
@keeper_required
def keeper_console():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(16)

    specimens = get_db().execute(
        "SELECT specimens.*, operators.handle FROM specimens "
        "JOIN operators ON specimens.owner_id = operators.id "
        "ORDER BY specimens.rowid DESC"
    ).fetchall()
    return render_template(
        "keeper.html",
        operator=current_operator(),
        specimens=specimens,
        csrf_token=session["csrf_token"],
    )


@app.route("/keeper/make-proof", methods=["POST"])
@keeper_required
def keeper_make_proof():
    csrf_token = (request.form.get("csrf_token") or "").strip()
    if not csrf_token or csrf_token != session.get("csrf_token"):
        flash("Bad CSRF token.", "danger")
        return redirect(url_for("keeper_console"))

    specimen_id = (request.form.get("specimen_id") or "").strip()
    caption = (request.form.get("caption") or "").strip()

    if not specimen_id or not caption:
        flash("Specimen and caption are required.", "danger")
        return redirect(url_for("keeper_console"))

    row = get_db().execute(
        "SELECT * FROM specimens WHERE specimen_id = ?",
        (specimen_id,),
    ).fetchone()
    if row is None:
        flash("Specimen not found.", "danger")
        return redirect(url_for("keeper_console"))

    source_path = row["storage_path"]
    output_path = f"{source_path}_proof.png"
    command = (
        f'convert {source_path} -thumbnail 960x960 '
        f'-background "#08111f" -fill "#dcecff" '
        f'-gravity south caption:"{caption}" +swap -append {output_path}'
    )

    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
        output = (result.stdout + result.stderr).strip()
        if result.returncode == 0:
            flash(f"Proof generated. {output}", "success")
        else:
            flash(f"Renderer failed. {output}", "danger")
    except subprocess.TimeoutExpired:
        flash("Renderer timed out.", "danger")
    except Exception as exc:
        flash(f"Renderer error: {exc}", "danger")

    return redirect(url_for("keeper_console"))


if __name__ == "__main__":
    ensure_schema()
    app.run(host="0.0.0.0", port=APP_PORT, threaded=True)
