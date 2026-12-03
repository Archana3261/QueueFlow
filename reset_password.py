
from getpass import getpass
from sqlalchemy import func

from database import SessionLocal

# Import all models
from models.user import User
from models.branch import Branch
from models.service import Service
from models.counter import Counter
from models.token import Token
from models.queue_event import QueueEvent

from security import hash_password


email = input("Enter your registered email: ").strip().lower()

new_password = input("Enter your new password: ")
confirm_password = input("Confirm your new password: ")

if not new_password:
    print("Password cannot be empty.")

elif new_password != confirm_password:
    print("Passwords do not match.")

else:
    db = SessionLocal()

    try:
        user = db.query(User).filter(
            func.lower(User.email) == email
        ).first()

        if not user:
            print("User not found.")

        else:
            user.password_hash = hash_password(new_password)

            db.commit()

            print("Password updated successfully!")

    finally:
        db.close()
