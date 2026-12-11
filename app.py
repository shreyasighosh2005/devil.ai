
import os
import uuid
import traceback
import sys
from werkzeug.utils import secure_filename
import sqlite3
from io import BytesIO
from datetime import datetime
from PIL import Image,ImageDraw,ImageFont
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    send_file,
    url_for,
    session,
    flash
    
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

# CREATE FLASK APPLICATION

app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "Devil-ai-development-secret"
)
PROFILE_UPLOAD_FOLDER = os.path.join(
    app.static_folder, "profile_pics"
)

os.makedirs(PROFILE_UPLOAD_FOLDER, exist_ok=True)
# DATABASE CONNECTION

def get_db_connection():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

# ==========================================
# DEVIL.AI IMAGE DETECTOR
# ==========================================

import sys


_ai_detector = None

def get_ai_detector():

    global _ai_detector

    if _ai_detector is None:

        from huggingface_hub import snapshot_download

        model_path = snapshot_download(
            "abacusai/Smaug-AI-Image-Detector"
        )

        if model_path not in sys.path:
            sys.path.insert(0, model_path)

        from smaug_image_detect import SmaugImageDetect # type: ignore

        print("Loading Devil.AI detection model...")

        _ai_detector = SmaugImageDetect.from_pretrained(
            model_path
        )

        print("AI Model Loaded Successfully!")

    return _ai_detector


def get_ai_score(image):

    detector = get_ai_detector()

    score = detector(image)

    return max(0.0, min(1.0, float(score)))


# =====================================
# DEVIL.AI ANIMATED NOISE GENERATOR
# =====================================

def create_noise_gif(filename):

    width = 480
    height = 320

    frames = []

    try:
        font = ImageFont.truetype("arial.ttf", 38)
    except OSError:
        font = ImageFont.load_default()

    for frame_number in range(8):

        # Random colourful noise

        import random

        pixels = []

        for y in range(height):
            for x in range(width):

                r = random.randint(0, 255)
                g = random.randint(0, 255)
                b = random.randint(0, 255)

                pixels.append((r, g, b))

        image = Image.new("RGB", (width, height))
        image.putdata(pixels)

        draw = ImageDraw.Draw(image)

        # Dark watermark background

        draw.rectangle(
            (0, 125, width, 195),
            fill=(10, 5, 30)
        )

        # Watermark

        text = "😈 devil.ai"

        # Emoji font support varies; use text that works in Arial.
        text = "DEVIL.AI"

        bbox = draw.textbbox((0, 0), text, font=font)

        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

        x = (width - text_width) // 2
        y = (height - text_height) // 2

        draw.text(
            (x, y),
            text,
            fill=(255, 255, 255),
            font=font,
            stroke_width=2,
            stroke_fill=(90, 20, 180)
        )

        frames.append(image)

    # Save animated GIF

    frames[0].save(
        filename,
        save_all=True,
        append_images=frames[1:],
        duration=120,
        loop=0,
        optimize=True
    )

@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        conn = get_db_connection()
        

        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        conn.close()

        if user and check_password_hash(
            user["password"], password
        ):

            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]

            return redirect(url_for("dashboard"))

        flash("Invalid email or password!")

    return render_template("login.html")

@app.route("/register", methods=["POST"])
def register():

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    if not name or not email:
        flash("Please enter your name and email.")
        return redirect(url_for("login"))

    if len(password) < 6:
        flash("Password must contain at least 6 characters.")
        return redirect(url_for("login"))

    if password != confirm_password:
        flash("Passwords do not match!")
        return redirect(url_for("login"))

    hashed_password = generate_password_hash(password)

    conn = get_db_connection()

    try:

        conn.execute("""
            INSERT INTO users (name, email, password)
            VALUES (?, ?, ?)
        """, (name, email, hashed_password))

        conn.commit()
        flash("Registration successful! Please login.")

    except sqlite3.IntegrityError:

        flash("Email already registered!")

    finally:
        conn.close()

    return redirect(url_for("login"))

# =====================================
# GET LOGGED IN USER
# =====================================

def get_current_user():

    if "user_id" not in session:
        return None

    conn = get_db_connection()

    user = conn.execute(
        "SELECT id, name, email, profile_photo FROM users WHERE id = ?",
        (session["user_id"],)
    ).fetchone()

    conn.close()

    return user


# =====================================
# DASHBOARD
# =====================================


@app.route("/dashboard")
def dashboard():

    user = get_current_user()

    if not user:
        return redirect(url_for("login"))

    conn = get_db_connection()

    total_analysis = conn.execute("""
        SELECT COUNT(*) FROM image_scans
        WHERE user_id = ?
    """, (user["id"],)).fetchone()[0]

    threats_detected = conn.execute("""
        SELECT COUNT(*) FROM image_scans
        WHERE user_id = ?
        AND result = 'AI-generated signal'
    """, (user["id"],)).fetchone()[0]

    files_secured = conn.execute("""
        SELECT COUNT(*) FROM secured_files
        WHERE user_id = ?
    """, (user["id"],)).fetchone()[0]

    reports_generated = conn.execute("""
        SELECT COUNT(*) FROM scan_reports
        WHERE user_id = ?
    """, (user["id"],)).fetchone()[0]

    recent_scans = conn.execute("""
        SELECT filename, result, ai_score, created_at
        FROM image_scans
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 5
    """, (user["id"],)).fetchall()

    conn.close()

    stats = {
        "total_analysis": total_analysis,
        "threats_detected": threats_detected,
        "files_secured": files_secured,
        "reports_generated": reports_generated
    }

    return render_template(
        "dashboard.html",
        user=user,
        active_page="dashboard",
        stats=stats,
        recent_scans=recent_scans
    )


# =====================================
# UPLOAD MEDIA PAGE
# =====================================

@app.route("/upload-media")
def upload_media_page():

    user = get_current_user()

    if not user:
        return redirect(url_for("login"))

    return render_template(
        "upload.html",
        user=user,
        active_page="upload"
    )


# =====================================
# ENCRYPTION PAGE
# =====================================

@app.route("/encryption")
def encryption_page():

    user = get_current_user()

    if not user:
        return redirect(url_for("login"))

    return render_template(
        "encryption.html",
        user=user,
        active_page="encryption"
    )

# =====================================
# GENERATE ENCRYPTION KEY
# =====================================

def generate_key(password, salt):

    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=600000
    )

    return kdf.derive(password.encode())

# =====================================
# IMAGE ENCRYPTION
# =====================================

@app.route("/encrypt", methods=["POST"])
def encrypt():

    image_file = request.files.get("image")

    password = request.form.get(
        "encryption_password", ""
    )

    if not image_file or not image_file.filename:
        flash("Please select an image.")
        return redirect(url_for("encryption_page"))

    if len(password) < 6:
        flash("Password must contain at least 6 characters.")
        return redirect(url_for("encryption_page"))

    try:

        original_bytes = image_file.read()

        # Validate uploaded image

        check_image = Image.open(BytesIO(original_bytes))
        check_image.verify()

        # Generate salt and nonce

        import secrets

        salt = secrets.token_bytes(16)
        nonce = secrets.token_bytes(12)

        key = generate_key(password, salt)

        # AES-256-GCM encryption

        aes = AESGCM(key)

        encrypted_data = aes.encrypt(
            nonce,
            original_bytes,
            None
        )

        # Save encrypted file

        file_id = uuid.uuid4().hex

        os.makedirs("encrypted_files", exist_ok=True)
        os.makedirs("static/noise", exist_ok=True)

        encrypted_filename = file_id + ".enc"

        encrypted_path = os.path.join(
            "encrypted_files",
            encrypted_filename
        )

        # File format: SV01 + salt + nonce + encrypted data

        with open(encrypted_path, "wb") as file:

            file.write(
                b"SV01" + salt + nonce + encrypted_data
            )

        # Generate animated noise preview

        noise_filename = file_id + "_noise.gif"

        noise_path = os.path.join(
            "static",
            "noise",
            noise_filename
        )

        create_noise_gif(noise_path)

        flash("Image encrypted successfully!")

        return render_template(
            "encryption_result.html",
            encrypted_filename=encrypted_filename,
            noise_filename=noise_filename
        )

    except Exception as error:

        print("Encryption Error:", error)

        flash("Image encryption failed. Please check your image.")

        return redirect(url_for("encryption_page"))


# =====================================
# DOWNLOAD .ENC FILE
# =====================================

@app.route("/download-encrypted/<filename>")
def download_encrypted(filename):

    if "user_id" not in session:
        return redirect(url_for("login"))

    if (
        os.path.basename(filename) != filename
        or not filename.endswith(".enc")
    ):
        return "Invalid file", 400

    path = os.path.join("encrypted_files", filename)

    if not os.path.isfile(path):
        return "File not found", 404

    return send_file(
        path,
        as_attachment=True,
        download_name=filename
    )
# =====================================
# DECRYPTION PAGE
# =====================================

@app.route("/decryption")
def decryption_page():

    user = get_current_user()

    if not user:
        return redirect(url_for("login"))

    return render_template(
        "decryption.html",
        user=user,
        active_page="decryption"
    )

# =====================================
# IMAGE DECRYPTION
# =====================================

@app.route("/decrypt", methods=["POST"])
def decrypt():

    encrypted_file = request.files.get("encrypted_file")

    password = request.form.get(
        "decryption_password", ""
    )

    if not encrypted_file or not encrypted_file.filename:
        flash("Please select an encrypted file.")
        return redirect(url_for("decryption_page"))

    if not password:
        flash("Please enter your password.")
        return redirect(url_for("decryption_page"))

    if not encrypted_file.filename.lower().endswith(".enc"):
        flash("Please select a valid .enc file.")
        return redirect(url_for("decryption_page"))

    try:

        encrypted_data = encrypted_file.read()

        # Check file format

        if not encrypted_data.startswith(b"SV01"):
            flash("Invalid encrypted file format.")
            return redirect(url_for("decryption_page"))

        # Extract salt, nonce and ciphertext

        salt = encrypted_data[4:20]
        nonce = encrypted_data[20:32]
        ciphertext = encrypted_data[32:]

        # Generate same key

        key = generate_key(password, salt)

        # Decrypt using AES-GCM

        aes = AESGCM(key)

        original_bytes = aes.decrypt(
            nonce,
            ciphertext,
            None
        )

        # Detect original image format

        restored_image = Image.open(
            BytesIO(original_bytes)
        )

        image_format = restored_image.format

        extensions = {
            "JPEG": ("jpg", "image/jpeg"),
            "PNG": ("png", "image/png"),
            "WEBP": ("webp", "image/webp")
        }

        if image_format not in extensions:
            flash("Unsupported restored image format.")
            return redirect(url_for("decryption_page"))

        extension, mime_type = extensions[image_format]

        # Download restored original image

        return send_file(
            BytesIO(original_bytes),
            mimetype=mime_type,
            as_attachment=True,
            download_name="devil_restored_image." + extension
        )

    except InvalidTag:

        flash("Wrong password or corrupted encrypted file!")

        return redirect(url_for("decryption_page"))

    except Exception as error:

        print("Decryption Error:", error)

        flash("Decryption failed. Please check the encrypted file.")

        return redirect(url_for("decryption_page"))



# =====================================
# ANALYSIS HISTORY - COMING SOON
# =====================================

@app.route("/analysis-history")
def analysis_history_page():

    user = get_current_user()

    if not user:
        return redirect(url_for("login"))

    return render_template(
        "coming_soon.html",
        user=user,
        active_page="history",
        feature_name="Analysis History"
    )


# =====================================
# REPORT - COMING SOON
# =====================================

@app.route("/report")
def report_page():

    user = get_current_user()

    if not user:
        return redirect(url_for("login"))

    return render_template(
        "coming_soon.html",
        user=user,
        active_page="report",
        feature_name="Reports"
    )


# =====================================
# PROFILE PAGE + PHOTO UPDATE
# =====================================

@app.route("/profile", methods=["GET", "POST"])
def profile_page():

    user = get_current_user()

    if not user:
        return redirect(url_for("login"))

    if request.method == "POST":

        photo = request.files.get("profile_photo")

        if photo and photo.filename:

            original_name = secure_filename(photo.filename)
            extension = os.path.splitext(original_name)[1].lower()

            allowed_extensions = [".jpg", ".jpeg", ".png", ".webp"]

            if extension not in allowed_extensions:
                flash("Please upload JPG, PNG or WEBP photo.")
                return redirect(url_for("profile_page"))

            filename = uuid.uuid4().hex + extension

            photo.save(
                os.path.join(PROFILE_UPLOAD_FOLDER, filename)
            )

            conn = get_db_connection()

            conn.execute(
                "UPDATE users SET profile_photo = ? WHERE id = ?",
                (filename, session["user_id"])
            )

            conn.commit()
            conn.close()

            flash("Profile photo updated successfully!")

        else:
            flash("Please select a profile photo.")

        return redirect(url_for("profile_page"))

    user = get_current_user()

    return render_template(
        "profile.html",
        user=user,
        active_page="profile"
    )

# ==========================================
# CREATE SCANNER DATABASE TABLES
# ==========================================

def create_scanner_tables():

    conn = get_db_connection()

    try:

        # IMAGE SCAN HISTORY

        conn.execute("""
            CREATE TABLE IF NOT EXISTS image_scans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                filename TEXT NOT NULL,
                result TEXT NOT NULL,
                ai_score REAL NOT NULL,
                real_score REAL NOT NULL,
                heatmap_filename TEXT,
                created_at TEXT NOT NULL
            )
        """)

        # ENCRYPTED FILES

        conn.execute("""
            CREATE TABLE IF NOT EXISTS secured_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                filename TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        # GENERATED REPORTS

        conn.execute("""
            CREATE TABLE IF NOT EXISTS scan_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                scan_id INTEGER NOT NULL,
                report_filename TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        conn.commit()

        print("Scanner database tables created successfully!")

    except sqlite3.Error as error:

        conn.rollback()
        print("Scanner Database Error:", error)

        raise

    finally:

        conn.close()

def create_users_table():

    conn = get_db_connection()

    try:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )
        """)

        columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(users)"
            ).fetchall()
        }

        if "profile_photo" not in columns:

            conn.execute("""
                ALTER TABLE users
                ADD COLUMN profile_photo TEXT
            """)

        conn.commit()

        print("Users database ready!")

    finally:

        conn.close()


# ==========================================
# SCANNER PAGE
# ==========================================

@app.route("/ai-scanner")
def ai_scanner_page():

    user = get_current_user()

    if not user:
        return redirect(url_for("login"))

    return render_template(
        "ai_scanner.html",
        user=user,
        active_page="scanner"
    )


# ==========================================
# PRIVATE HEATMAP VIEW
# ==========================================

@app.route("/scan-heatmap/<int:scan_id>")
def scan_heatmap(scan_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()

    scan = conn.execute("""
        SELECT heatmap_filename
        FROM image_scans
        WHERE id = ? AND user_id = ?
    """, (
        scan_id,
        session["user_id"]
    )).fetchone()

    conn.close()

    if not scan:
        return "Heatmap not found", 404

    path = os.path.join(
        "analysis_results",
        scan["heatmap_filename"]
    )

    if not os.path.isfile(path):
        return "Heatmap file missing", 404

    return send_file(path, mimetype="image/jpeg")

# ==========================================
# AI IMAGE AUTHENTICITY SCANNER
# ==========================================

import uuid
from werkzeug.utils import secure_filename

os.makedirs("analysis_results", exist_ok=True)
os.makedirs("reports", exist_ok=True)


@app.route("/scan-image", methods=["POST"])
def scan_image():

    if "user_id" not in session:
        return redirect(url_for("login"))

    uploaded = request.files.get("image")

    if not uploaded or not uploaded.filename:
        flash("Please select or capture an image.")
        return redirect(url_for("ai_scanner_page"))

    allowed = {".jpg", ".jpeg", ".png", ".webp"}

    original_name = secure_filename(uploaded.filename)
    extension = os.path.splitext(original_name)[1].lower()

    if extension not in allowed:
        flash("Please upload JPG, JPEG, PNG or WEBP.")
        return redirect(url_for("ai_scanner_page"))
    flash(
    "Image analysis completed successfully!",
    "success"
) 
   

    try:

        raw_bytes = uploaded.read()

        if not raw_bytes:
            flash("The selected image is empty.")
            return redirect(url_for("ai_scanner_page"))

        image = Image.open(BytesIO(raw_bytes))
        image.verify()

        image = Image.open(BytesIO(raw_bytes)).convert("RGB")
        

        # Protect against extremely large uploads

        if image.width * image.height > 25000000:
            flash("Image is too large. Please use a smaller image.")
            return redirect(url_for("ai_scanner_page"))

        # Get detector

        detector = get_ai_detector()

        if detector is None:
            raise RuntimeError("AI Model not loaded")
        ai_score= get_ai_score(image)
        if ai_score is None:
            raise RuntimeError("Prediction failed")
        ai_score = float(ai_score)
        if not 0 <= ai_score <= 1:
            raise ValueError("Invalid prediction score")
        
    # Decision threshold

        if ai_score >= 0.50:
            result = "AI-generated signal"
        else:
            result = "Likely real"

        # Create regional heatmap

        heatmap, region_scores = create_ai_heatmap(
            image,
            detector
        )

        scan_id_token = uuid.uuid4().hex

        heatmap_filename = scan_id_token + "_heatmap.jpg"

        heatmap_path = os.path.join(
            "analysis_results",
            heatmap_filename
        )

        heatmap.save(
            heatmap_path,
            "JPEG",
            quality=90
        )

        # Save analysis in database

        conn = get_db_connection()

        cursor = conn.execute("""
            INSERT INTO image_scans (
                user_id,
                filename,
                result,
                ai_score,
                real_score,
                heatmap_filename,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            session["user_id"],
            original_name,
            result,
            ai_score,
            ai_score,
            heatmap_filename,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

        scan_id = cursor.lastrowid

        # Generate an actual text report

        report_filename = "scan_" + scan_id_token + ".txt"

        report_path = os.path.join(
            "reports",
            report_filename
        )

        with open(report_path, "w", encoding="utf-8") as report:

            report.write("EVIL.AI IMAGE ANALYSIS REPORT\n")
            report.write("============================\n\n")

            report.write(f"Image: {original_name}\n")
            report.write(f"Result: {result}\n")
            report.write(f"AI-generated signal: {ai_score * 100:.2f}%\n")
            report.write(f"Likely real score: {ai_score * 100:.2f}%\n")
            report.write(
                "Malware scan: NOT PERFORMED\n"
            )

            report.write("\nRegional AI signals:\n")

            for index, score in enumerate(region_scores, start=1):
                report.write(
                    f"Region {index}: {score * 100:.2f}%\n"
                )

            report.write(
                "\nDisclaimer: Model score is an estimate, not proof of origin.\n"
            )

        conn.execute("""
            INSERT INTO scan_reports (
                user_id,
                scan_id,
                report_filename,
                created_at
            )
            VALUES (?, ?, ?, ?)
        """, (
            session["user_id"],
            scan_id,
            report_filename,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

        conn.commit()
        conn.close()

        return render_template(
            "scan_result.html",
            scan_id=scan_id,
            filename=original_name,
            result=result,
            ai_percent=round(ai_score * 100, 2),
            real_percent=round(ai_score * 100, 2),
            region_scores=[
                round(score * 100, 2)
                for score in region_scores
            ],
            report_filename=report_filename
        )

    
    
    except Exception as error:

        import traceback

    print("\n========== AI SCANNER ERROR ==========")

    print("Error Type:", type(error).__name__)

    print("Error Message:", str(error))

    traceback.print_exc()

    print("======================================")

    flash("AI Analysis Failed. Check terminal.")

    return redirect(url_for("ai_scanner_page"))



# ==========================================
# REGIONAL AI SIGNAL HEATMAP
# ==========================================

def create_ai_heatmap(image, detector):

    image = image.convert("RGB")
    width, height = image.size

    overlay = Image.new(
        "RGBA",
        (width, height),
        (0, 0, 0, 0)
    )

    draw = ImageDraw.Draw(overlay)

    regions = []

    mid_x = width // 2
    mid_y = height // 2

    regions.append((0, 0, mid_x, mid_y))
    regions.append((mid_x, 0, width, mid_y))
    regions.append((0, mid_y, mid_x, height))
    regions.append((mid_x, mid_y, width, height))

    region_scores = []

    for region in regions:

        crop = image.crop(region)

        score = float(detector(crop, crops=1))

        score = max(0.0, min(1.0, score))

        region_scores.append(score)

        # Colour based on model signal

        if score >= 0.65:
            colour = (255, 25, 45, 125)

        elif score >= 0.40:
            colour = (255, 165, 0, 110)

        else:
            colour = (0, 190, 255, 75)

        draw.rectangle(
            region,
            fill=colour,
            outline=(255, 255, 255, 180),
            width=max(2, width // 300)
        )

    result = Image.alpha_composite(
        image.convert("RGBA"),
        overlay
    )

    # DEvil.AI watermark

    watermark = ImageDraw.Draw(result)

    watermark.rectangle(
        (10, height - 55, 215, height - 10),
        fill=(5, 5, 25, 190)
    )

    watermark.text(
        (20, height - 43),
        "DEVIL.AI | AI SIGNAL MAP",
        fill=(210, 150, 255, 255)
    )

    return result.convert("RGB"), region_scores



# ==========================================
# PRIVATE SCAN REPORT DOWNLOAD
# ==========================================

@app.route("/scan-report/<int:scan_id>")
def download_scan_report(scan_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()

    report = conn.execute("""
        SELECT report_filename
        FROM scan_reports
        WHERE scan_id = ? AND user_id = ?
    """, (
        scan_id,
        session["user_id"]
    )).fetchone()

    conn.close()

    if not report:
        return "Report not found", 404

    path = os.path.join(
        "reports",
        report["report_filename"]
    )

    if not os.path.isfile(path):
        return "Report file missing", 404

    return send_file(
        path,
        as_attachment=True,
        download_name=report["report_filename"]
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))
if __name__=="__main__":
    create_users_table()
    create_scanner_tables()
    app.run(debug=True,
    use_reloader=False)