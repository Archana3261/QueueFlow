
import sqlite3

connection = sqlite3.connect("queueflow.db")
cursor = connection.cursor()

cursor.execute("PRAGMA table_info(users)")

columns = cursor.fetchall()

column_names = [column[1] for column in columns]

if "counter_id" not in column_names:

    cursor.execute("""
        ALTER TABLE users
        ADD COLUMN counter_id INTEGER REFERENCES counters(id)
    """)

    connection.commit()

    print("Staff counter column added successfully.")

else:

    print("Staff counter column already exists.")

connection.close()
