
from database import SessionLocal

# Import all models before querying
from models.user import User
from models.branch import Branch
from models.service import Service
from models.counter import Counter
from models.token import Token
from models.queue_event import QueueEvent

from security import hash_password


db = SessionLocal()

try:
    print("===== QueueFlow Admin Creation =====")

    full_name = input("Enter admin name: ").strip()
    email = input("Enter admin email: ").strip().lower()
    password = input("Enter admin password: ")

    if not full_name or not email or not password:
        print("All fields are required.")

    else:
        existing_user = db.query(User).filter(
            User.email == email
        ).first()

        if existing_user:
            print("This email is already registered.")

        else:
            admin = User(
                full_name=full_name,
                email=email,
                password_hash=hash_password(password),
                role="admin",
                is_active=True
            )

            db.add(admin)
            db.commit()

            print("Admin account created successfully!")

except Exception as e:
    db.rollback()
    print("Error:", e)

finally:
    db.close()
