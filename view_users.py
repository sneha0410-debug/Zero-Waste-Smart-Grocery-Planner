import sqlite3

conn = sqlite3.connect("grocery.db")
cursor = conn.cursor()

cursor.execute("SELECT user_id, username, email FROM users")
users = cursor.fetchall()

for user in users:
    print(user)

conn.close()
