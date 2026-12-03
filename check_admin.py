
from database import SessionLocal

from models.user import User
from models.branch import Branch
from models.service import Service
from models.counter import Counter
from models.token import Token
from models.queue_event import QueueEvent

db = SessionLocal()

try:
    admins = db.query(User).filter(
        User.role == "admin"
    ).all()

    if not admins:
        print("No admin accounts found in this database.")

    else:
        print("Admin accounts found:")

        for admin in admins:
            print("ID:", admin.id)
            print("Name:", admin.full_name)
            print("Email:", admin.email)
            print("Role:", admin.role)
            print("----------------------")

finally:
    db.close()
