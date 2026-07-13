"""
User Database for Fire Detection System
SQLite-based user management (register, login, list users)
Users register with Name + Email + Phone   these are used for fire alert notifications.
"""

import sqlite3
import os
from datetime import datetime

# Database file in project root
DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'fire_users.db'
)


def get_db():
    """Get a database connection with Row factory"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize database tables (run once on startup)"""
    conn = get_db()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            email       TEXT    UNIQUE NOT NULL,
            phone       TEXT    NOT NULL,
            created_at  TEXT    NOT NULL
        )
    ''')
    conn.commit()
    conn.close()
    print("[OK] User database initialized")


def register_user(name: str, email: str, phone: str):
    """
    Register a new user.
    Returns (user_dict, error_string).
    error_string is None on success.
    """
    conn = get_db()
    try:
        conn.execute(
            'INSERT INTO users (name, email, phone, created_at) VALUES (?, ?, ?, ?)',
            (name.strip(), email.strip().lower(), phone.strip(), datetime.now().isoformat())
        )
        conn.commit()
        user = conn.execute(
            'SELECT * FROM users WHERE email = ?', (email.strip().lower(),)
        ).fetchone()
        return dict(user), None
    except sqlite3.IntegrityError:
        return None, 'Email already registered. Please login instead.'
    finally:
        conn.close()


def login_user(email: str, phone: str):
    """
    Login using email + phone number.
    Returns (user_dict, error_string).
    """
    conn = get_db()
    user = conn.execute(
        'SELECT * FROM users WHERE email = ? AND phone = ?',
        (email.strip().lower(), phone.strip())
    ).fetchone()
    conn.close()

    if user:
        return dict(user), None
    # Check if email exists (wrong phone)
    conn2 = get_db()
    exists = conn2.execute(
        'SELECT id FROM users WHERE email = ?', (email.strip().lower(),)
    ).fetchone()
    conn2.close()
    if exists:
        return None, 'Incorrect phone number for this email.'
    return None, 'Email not registered. Please register first.'


def get_all_users():
    """Return list of all registered users"""
    conn = get_db()
    users = conn.execute('SELECT * FROM users ORDER BY created_at DESC').fetchall()
    conn.close()
    return [dict(u) for u in users]


def get_user_by_id(user_id: int):
    """Get a single user by ID"""
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    return dict(user) if user else None


def get_user_by_email(email: str):
    """Get a single user by email"""
    conn = get_db()
    user = conn.execute(
        'SELECT * FROM users WHERE email = ?', (email.strip().lower(),)
    ).fetchone()
    conn.close()
    return dict(user) if user else None


def delete_user(user_id: int):
    """Remove a user from the database"""
    conn = get_db()
    conn.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()


def user_count():
    """Return total number of registered users"""
    conn = get_db()
    count = conn.execute('SELECT COUNT(*) FROM users').fetchone()[0]
    conn.close()
    return count
