
from database import SessionLocal

# Import all models
from models.user import User
from models.branch import Branch
from models.service import Service
from models.counter import Counter
from models.token import Token
from models.queue_event import QueueEvent

from security import hash_password


db = SessionLocal()

try:

    print("Create QueueFlow Staff Account")

    full_name = input("Enter staff name: ")

    email = input("Enter staff email: ").strip().lower()

    password = input("Enter staff password: ")

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:

        existing_user.role = "staff"

        print("Existing user updated to staff.")

    else:

        new_staff = User(
            full_name=full_name,
            email=email,
            password_hash=hash_password(password),
            role="staff"
        )

        db.add(new_staff)

        print("New staff account created.")

    db.commit()

    print("Staff account saved successfully!")

except Exception as e:

    db.rollback()

    print("Error:", e)

finally:

    db.close()
