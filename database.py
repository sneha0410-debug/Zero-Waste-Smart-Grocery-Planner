import sqlite3
import hashlib
from datetime import datetime

# ---------- DATABASE CONNECTION ----------
def connect_db():
    return sqlite3.connect("grocery.db", check_same_thread=False)

# ---------- PASSWORD HASHING ----------
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# ==================================================
# 🔧 NEW: SAFE MIGRATION FOR is_admin COLUMN
# ==================================================
def ensure_is_admin_column():
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("PRAGMA table_info(users)")
    columns = [col[1] for col in cursor.fetchall()]

    if "is_admin" not in columns:
        cursor.execute(
            "ALTER TABLE users ADD COLUMN is_admin INTEGER DEFAULT 0"
        )
        conn.commit()

    conn.close()

# ---------- CREATE USERS TABLE ----------
def create_users_table():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        email TEXT UNIQUE,
        password TEXT,
        is_admin INTEGER DEFAULT 0
    )
    """)
    conn.commit()
    conn.close()

    ensure_is_admin_column()

# ---------- REGISTER USER ----------
def register_user(username, email, password):
    conn = connect_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
            (username, email, hash_password(password))
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

# ---------- LOGIN USER ----------
def login_user(username, password):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM users WHERE username=? AND password=?",
        (username, hash_password(password))
    )
    user = cursor.fetchone()
    conn.close()
    return user

# ================= FOOD MASTER =================

def create_food_master_table():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS food_master (
        item_name TEXT PRIMARY KEY,
        category TEXT,
        approved INTEGER DEFAULT 0
    )
    """)
    conn.commit()
    conn.close()

def get_food_category(item_name):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT category FROM food_master WHERE item_name=? AND approved=1",
        (item_name,)
    )
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else None

def add_unapproved_food(item_name):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT OR IGNORE INTO food_master (item_name, category, approved)
    VALUES (?, 'Other', 0)
    """, (item_name,))
    conn.commit()
    conn.close()

def get_pending_foods():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT item_name FROM food_master WHERE approved=0"
    )
    foods = cursor.fetchall()
    conn.close()
    return foods

def approve_food(item_name, category):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE food_master
    SET category=?, approved=1
    WHERE item_name=?
    """, (category, item_name))
    conn.commit()
    conn.close()

# ======================================================
# ================== PANTRY MODULE =====================
# ======================================================

# ---------- CREATE PANTRY TABLE ----------
def create_pantry_table():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS pantry (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        item_name TEXT,
        category TEXT,
        quantity INTEGER,
        expiry_date TEXT,
        date_added TEXT,
        FOREIGN KEY (user_id) REFERENCES users(user_id)
    )
    """)
    conn.commit()
    conn.close()

# ---------- ADD PANTRY ITEM ----------
def add_pantry_item(user_id, item_name, category, quantity, expiry_date):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO pantry (user_id, item_name, category, quantity, expiry_date, date_added)
    VALUES (?, ?, ?, ?, ?, ?)
    """, (
        user_id,
        item_name,
        category,
        quantity,
        expiry_date,
        datetime.now().date().isoformat()
    ))
    conn.commit()
    conn.close()

# ---------- GET USER PANTRY ITEMS ----------
def get_pantry_items(user_id):
    """
    Returns pantry items including the 'id' to ensure unique keys in Streamlit.
    """
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT id, item_name, category, quantity, expiry_date
    FROM pantry
    WHERE user_id=?
    ORDER BY expiry_date ASC
    """, (user_id,))
    items = cursor.fetchall()
    conn.close()
    return items

# ================= ADMIN / ANALYTICS =================

def get_all_pantry_items():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, item_name, category, quantity, expiry_date, user_id
        FROM pantry
    """)
    rows = cursor.fetchall()
    conn.close()
    return rows

# ---------- DELETE PANTRY ITEM ----------
def delete_pantry_item(item_id):
    """
    Delete a pantry item based on its unique 'id'.
    This is safer and avoids issues with duplicate item names.
    """
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
    DELETE FROM pantry
    WHERE id = ?
    """, (item_id,))
    conn.commit()
    conn.close()

# ================= PANTRY HELPERS =================

def update_pantry_category(item_name, new_category):
    """
    Update existing pantry items with category 'Other' to the new category.
    """
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE pantry
        SET category=?
        WHERE item_name=? AND category='Other'
    """, (new_category, item_name))
    conn.commit()
    conn.close()


# ================= PROFILE FUNCTIONS =================

def get_user_details(user_id):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT username, email FROM users WHERE user_id=?",
        (user_id,)
    )
    user = cursor.fetchone()
    conn.close()
    return user


def update_user_profile(user_id, email, password=None):
    conn = connect_db()
    cursor = conn.cursor()
    if password:
        cursor.execute(
            "UPDATE users SET email=?, password=? WHERE user_id=?",
            (email, hash_password(password), user_id)
        )
    else:
        cursor.execute(
            "UPDATE users SET email=? WHERE user_id=?",
            (email, user_id)
        )
    conn.commit()
    conn.close()

# ================= ADMIN HELPER =================
def get_all_other_items():
    """
    Returns a list of all unique items from all users
    that are currently categorized as 'Other'.
    """
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DISTINCT item_name
        FROM pantry
        WHERE category='Other'
    """)
    items = [row[0] for row in cursor.fetchall()]
    conn.close()
    return items
