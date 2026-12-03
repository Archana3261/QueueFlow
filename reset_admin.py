
from database import SessionLocal

from models.user import User
from models.branch import Branch
from models.service import Service
from models.counter import Counter
from models.token import Token
from models.queue_event import QueueEvent

from security import hash_password

db = SessionLocal()

try:
    email = input("Enter your admin email: ").strip().lower()

    admin = db.query(User).filter(
        User.email == email,
        User.role == "admin"
    ).first()

    if not admin:
        print("Admin account not found. Check your email.")
    else:
        new_password = input("Enter your new admin password: ")

        if not new_password:
            print("Password cannot be empty.")
        else:
            admin.password_hash = hash_password(new_password)
            admin.is_active = True

            db.commit()

            print("Admin password reset successfully!")

except Exception as e:
    db.rollback()
    print("Error:", e)

finally:
    db.close()
