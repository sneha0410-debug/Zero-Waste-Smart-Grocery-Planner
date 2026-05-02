import hashlib
from database import connect_db

def reset_password(username, new_password):
    conn = connect_db()
    cursor = conn.cursor()

    hashed = hashlib.sha256(new_password.encode()).hexdigest()

    cursor.execute("""
        UPDATE users
        SET password = ?
        WHERE username = ?
    """, (hashed, username))
    conn.commit()
    conn.close()
    print(f"Password reset for {username}")

reset_password("sneha", "sneha123")
