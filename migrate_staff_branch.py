
import sqlite3

connection = sqlite3.connect("queueflow.db")
cursor = connection.cursor()

cursor.execute("PRAGMA table_info(users)")

columns = cursor.fetchall()

column_names = [column[1] for column in columns]

if "branch_id" not in column_names:

    cursor.execute("""
        ALTER TABLE users
        ADD COLUMN branch_id INTEGER REFERENCES branches(id)
    """)

    connection.commit()

    print("Staff branch column added successfully.")

else:

    print("Staff branch column already exists.")

connection.close()
