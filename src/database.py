import sqlite3
import os
import hashlib
from datetime import datetime
from src.config import Config

DB_PATH = os.path.join(Config.DATA_DIR, "app_database.db")

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

def get_connection():
    Config.setup_dirs()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # Faculty users table with official institutional email
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE,
        password_hash TEXT NOT NULL,
        full_name TEXT NOT NULL,
        department TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """)
    
    # Check if email column exists in existing DB, if not alter table
    cursor.execute("PRAGMA table_info(users)")
    cols = [row["name"] for row in cursor.fetchall()]
    if "email" not in cols:
        cursor.execute("ALTER TABLE users ADD COLUMN email TEXT")
        cursor.execute("UPDATE users SET email = username || '@ksrct.ac.in' WHERE email IS NULL")
        conn.commit()

    # Generated question papers & answer keys table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS papers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        programme_branch TEXT,
        semester TEXT,
        course_code TEXT,
        course_name TEXT,
        max_marks INTEGER,
        assessment_type TEXT,
        exam_date TEXT,
        duration_time TEXT,
        difficulty TEXT,
        question_paper TEXT,
        answer_key TEXT,
        paper_pdf_path TEXT,
        paper_docx_path TEXT,
        answer_pdf_path TEXT,
        answer_docx_path TEXT,
        created_at TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )
    """)
    
    # =========================================================================
    # AUTHORIZED FACULTY LIST (ADD NEW FACULTY CREDENTIALS HERE DURING VIVA)
    # Format: ("username", "email@ksrct.ac.in", hash_password("Password"), "Full Name", "Department")
    # =========================================================================
    authorized_faculty = [
        ("sujay", "sujay@ksrct.ac.in", hash_password("Sujay@2005"), "Prof. Sujay", "Computer Science and Engineering"),
        ("shalnijk", "shalnijk@ksrct.ac.in", hash_password("shalu@555"), "Prof. Shaini J K", "Computer Science and Engineering"),
    ]
    
    # Automatically remove any account not in the authorized_faculty list above
    allowed_emails = [item[1].lower() for item in authorized_faculty]
    placeholders = ",".join(["?"] * len(allowed_emails))
    cursor.execute(f"DELETE FROM users WHERE LOWER(email) NOT IN ({placeholders})", allowed_emails)
    
    for uname, uemail, upass_hash, ufullname, udept in authorized_faculty:
        cursor.execute("SELECT id FROM users WHERE LOWER(email) = ?", (uemail.lower(),))
        existing = cursor.fetchone()
        if not existing:
            cursor.execute(
                "INSERT INTO users (username, email, password_hash, full_name, department, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (uname, uemail, upass_hash, ufullname, udept, datetime.now().isoformat())
            )
        else:
            cursor.execute(
                "UPDATE users SET username = ?, password_hash = ?, full_name = ?, department = ? WHERE id = ?",
                (uname, upass_hash, ufullname, udept, existing["id"])
            )
    
    conn.commit()
    conn.close()

def validate_credentials(username: str, password: str, email: str = ""):
    """
    Validates credentials according to strict institutional security rules:
    - Email: Must be provided and strictly end with '@ksrct.ac.in' (blocks @gmail.com, etc.)
    - Username: Only lowercase letters, numbers, and underscores (e.g., 'ananya_cse', 'rajesh2026')
    - Password: At least 1 uppercase letter, 1 lowercase letter, 1 number, 1 special character, min length 6
    """
    import re
    
    # 1. Official Institutional Email Validation
    if not email or not email.strip():
        return False, "Institutional Email ID is required."
    
    clean_email = email.strip().lower()
    if not re.match(r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$', clean_email):
        return False, "Invalid email address format. Please provide a valid email."
    
    # Enforce @ksrct.ac.in domain strictly
    if not clean_email.endswith('@ksrct.ac.in'):
        return False, "❌ Access Restricted: Only official institutional email IDs ending with '@ksrct.ac.in' are authorized for faculty registration. Public personal domains (such as @gmail.com or @yahoo.com) are strictly blocked to protect examination paper security."

    # 2. Username Validation
    if not username or not username.strip():
        return False, "Username cannot be empty."
    
    clean_username = username.strip().lower()
    if not re.match(r'^[a-z0-9_]+$', clean_username):
        return False, "Username must contain only lowercase characters, numbers, and underscores (no uppercase, spaces, or symbols)."
    
    if len(clean_username) < 3:
        return False, "Username must be at least 3 characters long."

    # 3. Password Policy Validation
    if not password:
        return False, "Password cannot be empty."

    if len(password) < 6:
        return False, "Password must be at least 6 characters long."

    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least 1 uppercase letter (A-Z)."

    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least 1 lowercase letter (a-z)."

    if not re.search(r'[0-9]', password):
        return False, "Password must contain at least 1 or more numbers (0-9)."

    if not re.search(r'[!@#$%^&*()_+\-=\[\]{};\':"\\|,.<>\/?~`]', password):
        return False, "Password must contain at least 1 special character (e.g., @, #, $, %, !, *, etc.)."

    return True, "Valid"

def register_user(username, email, password, full_name, department):
    valid, err_msg = validate_credentials(username, password, email)
    if not valid:
        return False, err_msg

    conn = get_connection()
    cursor = conn.cursor()
    try:
        # Check if email is already registered
        cursor.execute("SELECT id FROM users WHERE LOWER(email) = ?", (email.strip().lower(),))
        if cursor.fetchone():
            return False, f"The institutional email '{email.strip()}' is already registered. Please log in or use your assigned account."

        cursor.execute(
            "INSERT INTO users (username, email, password_hash, full_name, department, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (username.strip().lower(), email.strip().lower(), hash_password(password), full_name.strip(), department.strip(), datetime.now().isoformat())
        )
        conn.commit()
        return True, "Registration successful! You can now log in using your Username or Official Email."
    except sqlite3.IntegrityError:
        return False, "Username already exists. Please choose another username."
    except Exception as e:
        return False, f"Registration failed: {str(e)}"
    finally:
        conn.close()

def authenticate_user(identifier, password):
    """
    Allows authentication via either Faculty Username OR Official Email ID (@ksrct.ac.in).
    """
    if not identifier or not password:
        return None
    
    conn = get_connection()
    cursor = conn.cursor()
    clean_id = identifier.strip().lower()
    
    cursor.execute(
        "SELECT * FROM users WHERE (LOWER(username) = ? OR LOWER(email) = ?) AND password_hash = ?",
        (clean_id, clean_id, hash_password(password))
    )
    user = cursor.fetchone()
    conn.close()
    if user:
        return dict(user)
    return None

def save_paper(user_id, exam_details, question_paper, answer_key, file_paths):
    conn = get_connection()
    cursor = conn.cursor()
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    cursor.execute("""
    INSERT INTO papers (
        user_id, programme_branch, semester, course_code, course_name,
        max_marks, assessment_type, exam_date, duration_time, difficulty,
        question_paper, answer_key, paper_pdf_path, paper_docx_path,
        answer_pdf_path, answer_docx_path, created_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        user_id,
        exam_details.get("programme_branch", ""),
        exam_details.get("semester", ""),
        exam_details.get("course_code", ""),
        exam_details.get("course_name", ""),
        exam_details.get("max_marks", 60),
        exam_details.get("assessment_type", ""),
        exam_details.get("exam_date", ""),
        exam_details.get("duration_time", ""),
        exam_details.get("difficulty", "Medium"),
        question_paper,
        answer_key,
        file_paths.get("paper_pdf", ""),
        file_paths.get("paper_docx", ""),
        file_paths.get("answer_pdf", ""),
        file_paths.get("answer_docx", ""),
        created_at
    ))
    paper_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return paper_id

def get_user_papers(user_id=None):
    conn = get_connection()
    cursor = conn.cursor()
    if user_id:
        cursor.execute("SELECT * FROM papers WHERE user_id = ? ORDER BY id DESC", (user_id,))
    else:
        cursor.execute("SELECT * FROM papers ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_paper_by_id(paper_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM papers WHERE id = ?", (paper_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None
