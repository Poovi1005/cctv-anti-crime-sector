import sqlite3
import datetime
from werkzeug.security import generate_password_hash, check_password_hash

DB_NAME = "securewatch.db"

def init_db():
    """Initialize the database with the events and users tables."""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Events Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            object_name TEXT,
            confidence REAL,
            zone TEXT,
            threat_level TEXT,
            status TEXT DEFAULT 'Pending'
        )
    ''')
    
    # Users Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            officer_id TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'officer',
            active INTEGER DEFAULT 1
        )
    ''')
    
    conn.commit()
    conn.close()
    
    # Ensure default admin exists
    create_default_admin()

def create_default_admin():
    """Creates a default admin account if no users exist."""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT count(*) FROM users")
    if c.fetchone()[0] == 0:
        print("[SECURITY] Creating default admin account...")
        # Default: admin / admin123 (Change immediately in production!)
        pw_hash = generate_password_hash("admin123")
        c.execute("INSERT INTO users (officer_id, password_hash, role) VALUES (?, ?, ?)",
                  ("admin", pw_hash, "admin"))
        conn.commit()
    conn.close()

# --- EVENT FUNCTIONS ---

def log_event(object_name, confidence, zone, threat_level):
    """Log a detected threat into the database."""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("INSERT INTO events (timestamp, object_name, confidence, zone, threat_level) VALUES (?, ?, ?, ?, ?)",
              (timestamp, object_name, confidence, zone, threat_level))
    conn.commit()
    conn.close()

def get_events():
    """Fetch all events from the database."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM events ORDER BY id DESC LIMIT 50")
    rows = c.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def update_event_status(event_id, limit_status):
    """Update the status of an event."""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE events SET status = ? WHERE id = ?", (limit_status, event_id))
    conn.commit()
    conn.close()

# --- USER FUNCTIONS ---

def add_user(officer_id, password, role="officer"):
    """Create a new user with hashed password."""
    try:
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        pw_hash = generate_password_hash(password)
        c.execute("INSERT INTO users (officer_id, password_hash, role) VALUES (?, ?, ?)",
                  (officer_id, pw_hash, role))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False # User already exists

def get_user(officer_id):
    """Get user details by Officer ID."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE officer_id = ?", (officer_id,))
    user = c.fetchone()
    conn.close()
    return dict(user) if user else None

def get_user_by_pk(pk):
    """Get user by Primary Key ID (for Flask-Login)."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE id = ?", (pk,))
    user = c.fetchone()
    conn.close()
    return dict(user) if user else None

def get_all_users():
    """Get list of all users."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT id, officer_id, role, active FROM users")
    rows = c.fetchall()
    conn.close()
    return [dict(row) for row in rows]
