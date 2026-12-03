
from database import SessionLocal

# Import all models
from models.user import User
from models.branch import Branch
from models.service import Service
from models.counter import Counter
from models.token import Token
from models.queue_event import QueueEvent


db = SessionLocal()

try:

    # Check whether branch already exists
    branch = db.query(Branch).filter(
        Branch.branch_name == "City Care Hospital"
    ).first()

    if not branch:

        # Create branch
        branch = Branch(
            branch_name="City Care Hospital",
            address="Main Road, Hyderabad",
            city="Hyderabad",
            phone="9876543210"
        )

        db.add(branch)
        db.commit()
        db.refresh(branch)

        print("Branch created successfully!")

    else:
        print("Branch already exists.")

    # Create services
    services = [
        {
            "service_name": "General Consultation",
            "description": "Consultation with a doctor",
            "average_service_time": 10
        },
        {
            "service_name": "Blood Test",
            "description": "Blood testing service",
            "average_service_time": 15
        },
        {
            "service_name": "Pharmacy",
            "description": "Medicine collection service",
            "average_service_time": 5
        }
    ]

    for item in services:

        existing_service = db.query(Service).filter(
            Service.service_name == item["service_name"],
            Service.branch_id == branch.id
        ).first()

        if not existing_service:

            new_service = Service(
                service_name=item["service_name"],
                description=item["description"],
                average_service_time=item["average_service_time"],
                branch_id=branch.id
            )

            db.add(new_service)

    db.commit()

    print("Services created successfully!")

    # Check whether counter exists
    counter = db.query(Counter).filter(
        Counter.branch_id == branch.id,
        Counter.counter_number == 1
    ).first()

    if not counter:

        new_counter = Counter(
            counter_name="Counter 1",
            counter_number=1,
            branch_id=branch.id
        )

        db.add(new_counter)
        db.commit()

        print("Counter created successfully!")

    else:
        print("Counter already exists.")

finally:
    db.close()
