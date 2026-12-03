
import sqlite3

connection = sqlite3.connect("queueflow.db")

cursor = connection.cursor()

cursor.execute("PRAGMA table_info(branches)")

columns = cursor.fetchall()

column_names = [column[1] for column in columns]

if "branch_type" not in column_names:

    cursor.execute("""
        ALTER TABLE branches
        ADD COLUMN branch_type VARCHAR(20)
        NOT NULL DEFAULT 'Hospital'
    """)

    connection.commit()

    print("Branch type column added successfully.")

else:

    print("Branch type column already exists.")

connection.close()
