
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

from security import verify_password


email = input("Enter registered email: ").strip().lower()

password = input("Enter registered password: ")

db = SessionLocal()

try:

    user = db.query(User).filter(
        func.lower(User.email) == email
    ).first()

    if not user:

        print("STEP 1: User not found in database.")

    else:

        print("STEP 1: User found in database.")

        result = verify_password(
            password,
            user.password_hash
        )

        print("STEP 2: Password verification:", result)

finally:

    db.close()
