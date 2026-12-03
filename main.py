
import os

from datetime import datetime, date, time, timedelta

from fastapi import FastAPI, Request, Depends, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse

from sqlalchemy.orm import Session
from sqlalchemy import func

from starlette.middleware.sessions import SessionMiddleware

from database import Base, engine
from dependencies import get_db

from models.user import User
from models.branch import Branch
from models.service import Service
from models.counter import Counter
from models.token import Token
from models.queue_event import QueueEvent

from security import hash_password, verify_password


# --------------------------------
# CREATE APPLICATION
# --------------------------------

app = FastAPI(title="QueueFlow")

app.add_middleware(
    SessionMiddleware,
    secret_key=os.environ.get(
        "QUEUEFLOW_SESSION_SECRET",
        "queueflow-local-development-secret-change-before-deployment"
    )
)

templates = Jinja2Templates(directory="templates")

Base.metadata.create_all(bind=engine)


# --------------------------------
# COMMON FUNCTIONS
# --------------------------------

def get_current_user(request: Request, db: Session):
    user_id = request.session.get("user_id")

    if not user_id:
        return None

    user = db.query(User).filter(
        User.id == user_id,
        User.is_active == True
    ).first()

    if not user:
        request.session.clear()

    return user


def require_customer(request: Request, db: Session):
    user = get_current_user(request, db)

    if user and user.role == "customer":
        return user

    return None


def require_staff(request: Request, db: Session):
    user = get_current_user(request, db)

    if user and user.role == "staff":
        return user

    return None


def require_admin(request: Request, db: Session):
    user = get_current_user(request, db)

    if user and user.role == "admin":
        return user

    return None


def staff_management_context(
    db: Session,
    success=None,
    error=None
):
    staff_members = db.query(User).filter(
        User.role == "staff"
    ).order_by(User.id.desc()).all()

    branches = db.query(Branch).filter(
        Branch.is_active == True
    ).order_by(Branch.branch_name).all()

    counters = db.query(Counter).filter(
        Counter.is_active == True
    ).order_by(Counter.counter_number).all()

    return {
        "staff_members": staff_members,
        "branches": branches,
        "counters": counters,
        "success": success,
        "error": error
    }


def render_staff_management(
    request: Request,
    db: Session,
    success=None,
    error=None
):
    return templates.TemplateResponse(
        request=request,
        name="manage_staff.html",
        context=staff_management_context(
            db,
            success,
            error
        )
    )


# --------------------------------
# HOME PAGE
# --------------------------------

@app.get("/")
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context={}
    )


# --------------------------------
# CUSTOMER REGISTRATION
# --------------------------------

@app.get("/register")
def register_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={}
    )


@app.post("/register")
def register_user(
    request: Request,
    full_name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    email = email.strip().lower()

    existing_user = db.query(User).filter(
        func.lower(User.email) == email
    ).first()

    if existing_user:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={
                "error": "This email is already registered."
            },
            status_code=400
        )

    new_user = User(
        full_name=full_name.strip(),
        email=email,
        password_hash=hash_password(password),
        role="customer"
    )

    db.add(new_user)
    db.commit()

    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={
            "success": "Registration successful! You can now login."
        },
        status_code=201
    )


# --------------------------------
# CUSTOMER LOGIN
# --------------------------------

@app.get("/login")
def login_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "error": None,
            "success": None
        }
    )


@app.post("/login")
def login_user(
    request: Request,
    email: str = Form(""),
    password: str = Form(""),
    db: Session = Depends(get_db)
):
    if not email.strip() or not password:
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "error": "Please enter both email and password."
            },
            status_code=400
        )

    user = db.query(User).filter(
        func.lower(User.email) == email.strip().lower()
    ).first()

    if not user or not verify_password(
        password,
        user.password_hash
    ):
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "error": "Invalid email or password."
            },
            status_code=400
        )

    if not user.is_active:
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "error": "Your account is inactive."
            },
            status_code=400
        )

    if user.role != "customer":
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "error": "Please use Staff Login to access your account."
            },
            status_code=403
        )

    request.session.clear()
    request.session["user_id"] = user.id
    request.session["user_name"] = user.full_name

    return RedirectResponse(
        url="/dashboard",
        status_code=303
    )


# --------------------------------
# STAFF LOGIN
# --------------------------------

@app.get("/staff-login")
def staff_login_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="staff_login.html",
        context={"error": None}
    )


@app.post("/staff-login")
def staff_login(
    request: Request,
    email: str = Form(""),
    password: str = Form(""),
    db: Session = Depends(get_db)
):
    if not email.strip() or not password:
        return templates.TemplateResponse(
            request=request,
            name="staff_login.html",
            context={
                "error": "Please enter both email and password."
            },
            status_code=400
        )

    staff = db.query(User).filter(
        func.lower(User.email) == email.strip().lower(),
        User.role == "staff"
    ).first()

    if not staff or not verify_password(
        password,
        staff.password_hash
    ):
        return templates.TemplateResponse(
            request=request,
            name="staff_login.html",
            context={
                "error": "Invalid staff email or password."
            },
            status_code=400
        )

    if not staff.is_active:
        return templates.TemplateResponse(
            request=request,
            name="staff_login.html",
            context={
                "error": "Your staff account is inactive."
            },
            status_code=400
        )

    request.session.clear()
    request.session["user_id"] = staff.id
    request.session["user_name"] = staff.full_name

    return RedirectResponse(
        url="/staff-dashboard",
        status_code=303
    )


# --------------------------------
# ADMIN LOGIN
# --------------------------------

@app.get("/admin-login")
def admin_login_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="admin_login.html",
        context={"error": None}
    )


@app.post("/admin-login")
def admin_login(
    request: Request,
    email: str = Form(""),
    password: str = Form(""),
    db: Session = Depends(get_db)
):
    if not email.strip() or not password:
        return templates.TemplateResponse(
            request=request,
            name="admin_login.html",
            context={
                "error": "Please enter both email and password."
            },
            status_code=400
        )

    admin = db.query(User).filter(
        func.lower(User.email) == email.strip().lower(),
        User.role == "admin"
    ).first()

    if not admin or not verify_password(
        password,
        admin.password_hash
    ):
        return templates.TemplateResponse(
            request=request,
            name="admin_login.html",
            context={
                "error": "Invalid admin email or password."
            },
            status_code=400
        )

    if not admin.is_active:
        return templates.TemplateResponse(
            request=request,
            name="admin_login.html",
            context={
                "error": "Your admin account is inactive."
            },
            status_code=400
        )

    request.session.clear()
    request.session["user_id"] = admin.id
    request.session["user_name"] = admin.full_name

    return RedirectResponse(
        url="/admin-dashboard",
        status_code=303
    )


# --------------------------------
# ADMIN DASHBOARD
# --------------------------------

@app.get("/admin-dashboard")
def admin_dashboard(
    request: Request,
    db: Session = Depends(get_db)
):
    admin = require_admin(request, db)

    if not admin:
        return RedirectResponse(
            url="/admin-login",
            status_code=303
        )

    return templates.TemplateResponse(
        request=request,
        name="admin_dashboard.html",
        context={
            "admin_name": admin.full_name,
            "total_customers": db.query(User).filter(
                User.role == "customer"
            ).count(),
            "total_staff": db.query(User).filter(
                User.role == "staff"
            ).count(),
            "total_branches": db.query(Branch).count(),
            "total_services": db.query(Service).count(),
            "total_counters": db.query(Counter).count()
        }
    )


# --------------------------------
# MANAGE STAFF
# --------------------------------

@app.get("/manage-staff")
def manage_staff(
    request: Request,
    db: Session = Depends(get_db)
):
    admin = require_admin(request, db)

    if not admin:
        return RedirectResponse(
            url="/admin-login",
            status_code=303
        )

    return render_staff_management(request, db)


# --------------------------------
# ADD NEW STAFF WITH BRANCH AND COUNTER
# --------------------------------

@app.post("/add-staff")
def add_staff(
    request: Request,
    full_name: str = Form(""),
    email: str = Form(""),
    password: str = Form(""),
    branch_id: int = Form(0),
    counter_id: int = Form(0),
    db: Session = Depends(get_db)
):
    admin = require_admin(request, db)

    if not admin:
        return RedirectResponse(
            url="/admin-login",
            status_code=303
        )

    full_name = full_name.strip()
    email = email.strip().lower()

    branch = db.query(Branch).filter(
        Branch.id == branch_id,
        Branch.is_active == True
    ).first()

    counter = db.query(Counter).filter(
        Counter.id == counter_id,
        Counter.is_active == True,
        Counter.branch_id == branch_id
    ).first()

    error = None

    if not full_name or not email or not password:
        error = "Please fill in all fields."

    elif len(password) < 8:
        error = "Password must contain at least 8 characters."

    elif not branch:
        error = "Please select a valid active branch."

    elif not counter:
        error = "Please select an active counter belonging to that branch."

    else:
        existing_user = db.query(User).filter(
            func.lower(User.email) == email
        ).first()

        if existing_user:
            error = "This email is already registered."

    if error:
        return render_staff_management(
            request,
            db,
            error=error
        )

    new_staff = User(
        full_name=full_name,
        email=email,
        password_hash=hash_password(password),
        role="staff",
        branch_id=branch.id,
        counter_id=counter.id,
        is_active=True
    )

    db.add(new_staff)
    db.commit()

    return render_staff_management(
        request,
        db,
        success="Staff account created and counter assigned successfully!"
    )


# --------------------------------
# ASSIGN BRANCH TO EXISTING STAFF
# --------------------------------

@app.post("/assign-staff-branch/{staff_id}")
def assign_staff_branch(
    staff_id: int,
    request: Request,
    branch_id: int = Form(...),
    db: Session = Depends(get_db)
):
    admin = require_admin(request, db)

    if not admin:
        return RedirectResponse(
            url="/admin-login",
            status_code=303
        )

    staff = db.query(User).filter(
        User.id == staff_id,
        User.role == "staff"
    ).first()

    branch = db.query(Branch).filter(
        Branch.id == branch_id,
        Branch.is_active == True
    ).first()

    if not staff:
        error = "Staff member not found."

    elif not branch:
        error = "Please select a valid active branch."

    else:
        staff.branch_id = branch.id

        # A counter from the previous branch cannot be retained.
        if staff.counter and staff.counter.branch_id != branch.id:
            staff.counter_id = None

        db.commit()

        return render_staff_management(
            request,
            db,
            success=f"{staff.full_name} assigned to {branch.branch_name}."
        )

    return render_staff_management(
        request,
        db,
        error=error
    )


# --------------------------------
# ASSIGN COUNTER TO EXISTING STAFF
# --------------------------------

@app.post("/assign-staff-counter/{staff_id}")
def assign_staff_counter(
    staff_id: int,
    request: Request,
    counter_id: int = Form(...),
    db: Session = Depends(get_db)
):
    admin = require_admin(request, db)

    if not admin:
        return RedirectResponse(
            url="/admin-login",
            status_code=303
        )

    staff = db.query(User).filter(
        User.id == staff_id,
        User.role == "staff"
    ).first()

    if not staff:
        return render_staff_management(
            request,
            db,
            error="Staff member not found."
        )

    if not staff.branch_id:
        return render_staff_management(
            request,
            db,
            error="Assign a branch to this staff member first."
        )

    counter = db.query(Counter).filter(
        Counter.id == counter_id,
        Counter.branch_id == staff.branch_id,
        Counter.is_active == True
    ).first()

    if not counter:
        return render_staff_management(
            request,
            db,
            error="Select an active counter from the staff member's branch."
        )

    staff.counter_id = counter.id
    db.commit()

    return render_staff_management(
        request,
        db,
        success=(
            f"{staff.full_name} assigned to "
            f"{counter.counter_name} successfully!"
        )
    )


# --------------------------------
# RESET STAFF PASSWORD
# --------------------------------

@app.post("/reset-staff-password/{staff_id}")
def reset_staff_password(
    staff_id: int,
    request: Request,
    new_password: str = Form(""),
    db: Session = Depends(get_db)
):
    admin = require_admin(request, db)

    if not admin:
        return RedirectResponse(
            url="/admin-login",
            status_code=303
        )

    staff = db.query(User).filter(
        User.id == staff_id,
        User.role == "staff"
    ).first()

    if not staff:
        return render_staff_management(
            request,
            db,
            error="Staff member not found."
        )

    if len(new_password) < 8:
        return render_staff_management(
            request,
            db,
            error="Password must contain at least 8 characters."
        )

    staff.password_hash = hash_password(new_password)
    db.commit()

    return render_staff_management(
        request,
        db,
        success=f"Password reset successfully for {staff.full_name}!"
    )


# --------------------------------
# ACTIVATE / DEACTIVATE STAFF
# --------------------------------

@app.post("/toggle-staff/{staff_id}")
def toggle_staff(
    staff_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    admin = require_admin(request, db)

    if not admin:
        return RedirectResponse(
            url="/admin-login",
            status_code=303
        )

    staff = db.query(User).filter(
        User.id == staff_id,
        User.role == "staff"
    ).first()

    if staff:
        staff.is_active = not staff.is_active
        db.commit()

    return RedirectResponse(
        url="/manage-staff",
        status_code=303
    )


# --------------------------------
# MANAGE BRANCHES
# --------------------------------

@app.get("/manage-branches")
def manage_branches(
    request: Request,
    db: Session = Depends(get_db)
):
    admin = require_admin(request, db)

    if not admin:
        return RedirectResponse(
            url="/admin-login",
            status_code=303
        )

    branches = db.query(Branch).order_by(
        Branch.id.desc()
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="manage_branches.html",
        context={
            "branches": branches,
            "success": None,
            "error": None
        }
    )


@app.post("/add-branch")
def add_branch(
    request: Request,
    branch_name: str = Form(""),
    branch_type: str = Form("Hospital"),
    address: str = Form(""),
    city: str = Form(""),
    phone: str = Form(""),
    db: Session = Depends(get_db)
):
    admin = require_admin(request, db)

    if not admin:
        return RedirectResponse(
            url="/admin-login",
            status_code=303
        )

    branch_name = branch_name.strip()
    branch_type = branch_type.strip().title()
    address = address.strip()
    city = city.strip()
    phone = phone.strip()

    if not branch_name or not address or not city:
        error = "Please fill in all required fields."

    elif branch_type not in ["Hospital", "Bank"]:
        error = "Please select Hospital or Bank."

    else:
        new_branch = Branch(
            branch_name=branch_name,
            branch_type=branch_type,
            address=address,
            city=city,
            phone=phone or None,
            is_active=True
        )

        db.add(new_branch)
        db.commit()

        error = None
        success = f"{branch_type} branch added successfully!"

        branches = db.query(Branch).order_by(
            Branch.id.desc()
        ).all()

        return templates.TemplateResponse(
            request=request,
            name="manage_branches.html",
            context={
                "branches": branches,
                "success": success,
                "error": None
            }
        )

    branches = db.query(Branch).order_by(
        Branch.id.desc()
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="manage_branches.html",
        context={
            "branches": branches,
            "success": None,
            "error": error
        }
    )


@app.post("/toggle-branch/{branch_id}")
def toggle_branch(
    branch_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    admin = require_admin(request, db)

    if not admin:
        return RedirectResponse(
            url="/admin-login",
            status_code=303
        )

    branch = db.query(Branch).filter(
        Branch.id == branch_id
    ).first()

    if branch:
        branch.is_active = not branch.is_active
        db.commit()

    return RedirectResponse(
        url="/manage-branches",
        status_code=303
    )


# --------------------------------
# MANAGE CUSTOMERS
# --------------------------------

@app.get("/manage-customers")
def manage_customers(
    request: Request,
    search: str = "",
    db: Session = Depends(get_db)
):
    admin = require_admin(request, db)

    if not admin:
        return RedirectResponse(
            url="/admin-login",
            status_code=303
        )

    customers_query = db.query(User).filter(
        User.role == "customer"
    )

    search = search.strip()

    if search:
        customers_query = customers_query.filter(
            User.full_name.ilike(f"%{search}%") |
            User.email.ilike(f"%{search}%")
        )

    customers = customers_query.order_by(
        User.id.desc()
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="manage_customers.html",
        context={
            "customers": customers,
            "search": search
        }
    )


@app.post("/toggle-customer/{customer_id}")
def toggle_customer(
    customer_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    admin = require_admin(request, db)

    if not admin:
        return RedirectResponse(
            url="/admin-login",
            status_code=303
        )

    customer = db.query(User).filter(
        User.id == customer_id,
        User.role == "customer"
    ).first()

    if customer:
        customer.is_active = not customer.is_active
        db.commit()

    return RedirectResponse(
        url="/manage-customers",
        status_code=303
    )


# --------------------------------
# MANAGE SERVICES
# --------------------------------

@app.get("/manage-services")
def manage_services(
    request: Request,
    db: Session = Depends(get_db)
):
    admin = require_admin(request, db)

    if not admin:
        return RedirectResponse(
            url="/admin-login",
            status_code=303
        )

    branches = db.query(Branch).filter(
        Branch.is_active == True
    ).order_by(Branch.branch_name).all()

    services = db.query(Service).order_by(
        Service.id.desc()
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="manage_services.html",
        context={
            "branches": branches,
            "services": services,
            "success": None,
            "error": None
        }
    )


@app.post("/add-service")
def add_service(
    request: Request,
    service_name: str = Form(""),
    description: str = Form(""),
    average_service_time: int = Form(10),
    branch_id: int = Form(...),
    db: Session = Depends(get_db)
):
    admin = require_admin(request, db)

    if not admin:
        return RedirectResponse(
            url="/admin-login",
            status_code=303
        )

    service_name = service_name.strip()
    description = description.strip()

    branch = db.query(Branch).filter(
        Branch.id == branch_id,
        Branch.is_active == True
    ).first()

    error = None
    success = None

    if not service_name:
        error = "Please enter a service name."

    elif average_service_time < 1:
        error = "Average service time must be at least 1 minute."

    elif not branch:
        error = "Please select an active branch."

    else:
        new_service = Service(
            service_name=service_name,
            description=description or None,
            average_service_time=average_service_time,
            branch_id=branch_id,
            is_active=True
        )

        db.add(new_service)
        db.commit()

        success = "Service added successfully!"

    branches = db.query(Branch).filter(
        Branch.is_active == True
    ).all()

    services = db.query(Service).order_by(
        Service.id.desc()
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="manage_services.html",
        context={
            "branches": branches,
            "services": services,
            "success": success,
            "error": error
        }
    )


@app.post("/toggle-service/{service_id}")
def toggle_service(
    service_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    admin = require_admin(request, db)

    if not admin:
        return RedirectResponse(
            url="/admin-login",
            status_code=303
        )

    service = db.query(Service).filter(
        Service.id == service_id
    ).first()

    if service:
        service.is_active = not service.is_active
        db.commit()

    return RedirectResponse(
        url="/manage-services",
        status_code=303
    )


# --------------------------------
# MANAGE COUNTERS
# --------------------------------

@app.get("/manage-counters")
def manage_counters(
    request: Request,
    db: Session = Depends(get_db)
):
    admin = require_admin(request, db)

    if not admin:
        return RedirectResponse(
            url="/admin-login",
            status_code=303
        )

    branches = db.query(Branch).filter(
        Branch.is_active == True
    ).order_by(Branch.branch_name).all()

    counters = db.query(Counter).order_by(
        Counter.id.desc()
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="manage_counters.html",
        context={
            "branches": branches,
            "counters": counters,
            "success": None,
            "error": None
        }
    )


@app.post("/add-counter")
def add_counter(
    request: Request,
    counter_name: str = Form(""),
    counter_number: int = Form(1),
    branch_id: int = Form(...),
    db: Session = Depends(get_db)
):
    admin = require_admin(request, db)

    if not admin:
        return RedirectResponse(
            url="/admin-login",
            status_code=303
        )

    counter_name = counter_name.strip()

    branch = db.query(Branch).filter(
        Branch.id == branch_id,
        Branch.is_active == True
    ).first()

    error = None
    success = None

    if not counter_name:
        error = "Please enter a counter name."

    elif counter_number < 1:
        error = "Counter number must be at least 1."

    elif not branch:
        error = "Please select an active branch."

    else:
        existing_counter = db.query(Counter).filter(
            Counter.branch_id == branch_id,
            Counter.counter_number == counter_number
        ).first()

        if existing_counter:
            error = (
                f"Counter number {counter_number} already exists "
                f"in {branch.branch_name}."
            )

        else:
            new_counter = Counter(
                counter_name=counter_name,
                counter_number=counter_number,
                branch_id=branch_id,
                is_active=True
            )

            db.add(new_counter)
            db.commit()

            success = "Counter added successfully!"

    branches = db.query(Branch).filter(
        Branch.is_active == True
    ).order_by(Branch.branch_name).all()

    counters = db.query(Counter).order_by(
        Counter.id.desc()
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="manage_counters.html",
        context={
            "branches": branches,
            "counters": counters,
            "success": success,
            "error": error
        }
    )


@app.post("/toggle-counter/{counter_id}")
def toggle_counter(
    counter_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    admin = require_admin(request, db)

    if not admin:
        return RedirectResponse(
            url="/admin-login",
            status_code=303
        )

    counter = db.query(Counter).filter(
        Counter.id == counter_id
    ).first()

    if counter:
        counter.is_active = not counter.is_active
        db.commit()

    return RedirectResponse(
        url="/manage-counters",
        status_code=303
    )


@app.post("/edit-counter/{counter_id}")
def edit_counter(
    counter_id: int,
    request: Request,
    counter_name: str = Form(""),
    counter_number: int = Form(1),
    branch_id: int = Form(...),
    db: Session = Depends(get_db)
):
    admin = require_admin(request, db)

    if not admin:
        return RedirectResponse(
            url="/admin-login",
            status_code=303
        )

    counter = db.query(Counter).filter(
        Counter.id == counter_id
    ).first()

    if not counter:
        return RedirectResponse(
            url="/manage-counters",
            status_code=303
        )

    counter_name = counter_name.strip()

    branch = db.query(Branch).filter(
        Branch.id == branch_id,
        Branch.is_active == True
    ).first()

    error = None
    success = None

    if not counter_name:
        error = "Please enter a counter name."

    elif counter_number < 1:
        error = "Counter number must be at least 1."

    elif not branch:
        error = "Please select an active branch."

    else:
        existing_counter = db.query(Counter).filter(
            Counter.branch_id == branch_id,
            Counter.counter_number == counter_number,
            Counter.id != counter_id
        ).first()

        if existing_counter:
            error = "This counter number already exists."

        else:
            counter.counter_name = counter_name
            counter.counter_number = counter_number
            counter.branch_id = branch_id

            # Remove staff assignments if the counter changes branch.
            assigned_staff = db.query(User).filter(
                User.counter_id == counter.id
            ).all()

            for staff in assigned_staff:
                if staff.branch_id != branch_id:
                    staff.counter_id = None

            db.commit()
            success = "Counter updated successfully!"

    branches = db.query(Branch).filter(
        Branch.is_active == True
    ).all()

    counters = db.query(Counter).order_by(
        Counter.id.desc()
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="manage_counters.html",
        context={
            "branches": branches,
            "counters": counters,
            "success": success,
            "error": error
        }
    )


@app.post("/delete-counter/{counter_id}")
def delete_counter(
    counter_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    admin = require_admin(request, db)

    if not admin:
        return RedirectResponse(
            url="/admin-login",
            status_code=303
        )

    counter = db.query(Counter).filter(
        Counter.id == counter_id
    ).first()

    if not counter:
        return RedirectResponse(
            url="/manage-counters",
            status_code=303
        )

    linked_tokens = db.query(Token).filter(
        Token.counter_id == counter_id
    ).first()

    assigned_staff = db.query(User).filter(
        User.counter_id == counter_id
    ).first()

    if linked_tokens or assigned_staff:
        branches = db.query(Branch).filter(
            Branch.is_active == True
        ).all()

        counters = db.query(Counter).order_by(
            Counter.id.desc()
        ).all()

        return templates.TemplateResponse(
            request=request,
            name="manage_counters.html",
            context={
                "branches": branches,
                "counters": counters,
                "success": None,
                "error": (
                    "This counter is assigned to staff or has linked tokens. "
                    "Reassign staff or deactivate the counter instead."
                )
            }
        )

    db.delete(counter)
    db.commit()

    branches = db.query(Branch).filter(
        Branch.is_active == True
    ).all()

    counters = db.query(Counter).order_by(
        Counter.id.desc()
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="manage_counters.html",
        context={
            "branches": branches,
            "counters": counters,
            "success": "Counter deleted successfully!",
            "error": None
        }
    )


# --------------------------------
# CUSTOMER DASHBOARD
# --------------------------------

@app.get("/dashboard")
def dashboard(
    request: Request,
    db: Session = Depends(get_db)
):
    customer = require_customer(request, db)

    if not customer:
        return RedirectResponse(
            url="/login",
            status_code=303
        )

    customer_tokens = db.query(Token).filter(
        Token.customer_id == customer.id
    ).order_by(
        Token.created_at.desc()
    ).limit(5).all()

    notifications = []

    for token in customer_tokens:

        if token.status == "WAITING":
            message = (
                f"Your token {token.token_number} "
                "is waiting in the queue."
            )

        elif token.status == "SERVING":
            message = (
                f"Your token {token.token_number} has been called. "
                "Please proceed to the counter."
            )

        elif token.status == "COMPLETED":
            message = (
                f"Your token {token.token_number} "
                "service has been completed."
            )

        elif token.status == "SKIPPED":
            message = (
                f"Your token {token.token_number} was skipped. "
                "Please contact staff."
            )

        else:
            message = "Your token status is being updated."

        notifications.append({
            "token_number": token.token_number,
            "status": token.status,
            "message": message
        })

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "customer_name": customer.full_name,
            "user_id": customer.id,
            "notifications": notifications
        }
    )


# --------------------------------
# LOGOUT
# --------------------------------

@app.get("/logout")
def logout(request: Request):
    request.session.clear()

    return RedirectResponse(
        url="/",
        status_code=303
    )


# --------------------------------
# CUSTOMER BOOKING: DISPLAY BRANCHES
# --------------------------------

@app.get("/book-token")
def book_token_page(
    request: Request,
    db: Session = Depends(get_db)
):
    customer = require_customer(request, db)

    if not customer:
        return RedirectResponse(
            url="/login",
            status_code=303
        )

    branches = db.query(Branch).filter(
        Branch.is_active == True
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="branches.html",
        context={"branches": branches}
    )


# --------------------------------
# SELECT BRANCH AND DISPLAY SERVICES
# --------------------------------

@app.post("/select-service")
def select_service(
    request: Request,
    branch_id: int = Form(...),
    db: Session = Depends(get_db)
):
    customer = require_customer(request, db)

    if not customer:
        return RedirectResponse(
            url="/login",
            status_code=303
        )

    branch = db.query(Branch).filter(
        Branch.id == branch_id,
        Branch.is_active == True
    ).first()

    if not branch:
        return RedirectResponse(
            url="/book-token",
            status_code=303
        )

    services = db.query(Service).filter(
        Service.branch_id == branch_id,
        Service.is_active == True
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="services.html",
        context={
            "branch": branch,
            "services": services
        }
    )


# --------------------------------
# CUSTOMER TOKEN BOOKING
# --------------------------------

@app.post("/book-token")
def create_token(
    request: Request,
    service_id: int = Form(...),
    db: Session = Depends(get_db)
):
    customer = require_customer(request, db)

    if not customer:
        return RedirectResponse(
            url="/login",
            status_code=303
        )

    service = db.query(Service).filter(
        Service.id == service_id,
        Service.is_active == True
    ).first()

    if not service:
        return RedirectResponse(
            url="/book-token",
            status_code=303
        )

    branch = db.query(Branch).filter(
        Branch.id == service.branch_id,
        Branch.is_active == True
    ).first()

    if not branch:
        return RedirectResponse(
            url="/book-token",
            status_code=303
        )

    last_token = db.query(func.max(Token.token_number)).filter(
        Token.branch_id == branch.id,
        Token.service_id == service.id
    ).scalar()

    next_token_number = (
        1 if last_token is None else last_token + 1
    )

    new_token = Token(
        token_number=next_token_number,
        customer_id=customer.id,
        branch_id=branch.id,
        service_id=service.id,
        status="WAITING"
    )

    db.add(new_token)
    db.commit()
    db.refresh(new_token)

    return templates.TemplateResponse(
        request=request,
        name="token_success.html",
        context={
            "token": new_token,
            "branch": branch,
            "service": service
        }
    )


# --------------------------------
# CUSTOMER MY TOKENS
# --------------------------------

@app.get("/my-tokens")
def my_tokens(
    request: Request,
    db: Session = Depends(get_db)
):
    customer = require_customer(request, db)

    if not customer:
        return RedirectResponse(
            url="/login",
            status_code=303
        )

    tokens = db.query(Token).filter(
        Token.customer_id == customer.id
    ).order_by(
        Token.created_at.desc()
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="my_tokens.html",
        context={"tokens": tokens}
    )


# --------------------------------
# CUSTOMER QUEUE TRACKING
# --------------------------------

@app.get("/track-queue/{token_id}")
def track_queue(
    token_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    customer = require_customer(request, db)

    if not customer:
        return RedirectResponse(
            url="/login",
            status_code=303
        )

    token = db.query(Token).filter(
        Token.id == token_id,
        Token.customer_id == customer.id
    ).first()

    if not token:
        return RedirectResponse(
            url="/my-tokens",
            status_code=303
        )

    position = None
    customers_ahead = 0
    waiting_time = 0

    if token.status == "WAITING":

        waiting_tokens = db.query(Token).filter(
            Token.branch_id == token.branch_id,
            Token.service_id == token.service_id,
            Token.status == "WAITING"
        ).order_by(
            Token.created_at.asc(),
            Token.id.asc()
        ).all()

        for index, waiting_token in enumerate(waiting_tokens):

            if waiting_token.id == token.id:
                customers_ahead = index
                position = index + 1
                break

        waiting_time = (
            customers_ahead *
            (token.service.average_service_time or 10)
        )

    return templates.TemplateResponse(
        request=request,
        name="queue_tracking.html",
        context={
            "token": token,
            "position": position,
            "customers_ahead": customers_ahead,
            "waiting_time": waiting_time
        }
    )


# --------------------------------
# STAFF DASHBOARD - COUNTER SPECIFIC
# --------------------------------

@app.get("/staff-dashboard")
def staff_dashboard(
    request: Request,
    db: Session = Depends(get_db)
):
    staff = require_staff(request, db)

    if not staff:
        return RedirectResponse(
            url="/staff-login",
            status_code=303
        )

    branch = db.query(Branch).filter(
        Branch.id == staff.branch_id
    ).first()

    counter = db.query(Counter).filter(
        Counter.id == staff.counter_id
    ).first()

    waiting_tokens = []
    serving_tokens = []

    if staff.branch_id:

        # All waiting tokens at this branch.
        # Once called, a token is assigned to one counter.

        waiting_tokens = db.query(Token).filter(
            Token.branch_id == staff.branch_id,
            Token.status == "WAITING"
        ).order_by(
            Token.created_at.asc(),
            Token.id.asc()
        ).all()

    if staff.branch_id and staff.counter_id:

        # Only this counter's currently serving tokens.

        serving_tokens = db.query(Token).filter(
            Token.branch_id == staff.branch_id,
            Token.counter_id == staff.counter_id,
            Token.status == "SERVING"
        ).order_by(
            Token.called_at.asc()
        ).all()

    waiting_count = len(waiting_tokens)
    serving_count = len(serving_tokens)

    completed_count = 0

    if staff.branch_id and staff.counter_id:
        completed_count = db.query(Token).filter(
            Token.branch_id == staff.branch_id,
            Token.counter_id == staff.counter_id,
            Token.status == "COMPLETED"
        ).count()

    return templates.TemplateResponse(
        request=request,
        name="staff_dashboard.html",
        context={
            "staff_name": staff.full_name,
            "branch_name": branch.branch_name if branch else "Not assigned",
            "branch_type": branch.branch_type if branch else "Not assigned",
            "counter_name": counter.counter_name if counter else "Not assigned",
            "counter_number": counter.counter_number if counter else None,
            "waiting_count": waiting_count,
            "serving_count": serving_count,
            "completed_count": completed_count,
            "waiting_tokens": waiting_tokens,
            "serving_tokens": serving_tokens
        }
    )


# --------------------------------
# STAFF CALL NEXT - COUNTER SPECIFIC
# --------------------------------

@app.post("/call-next")
def call_next_customer(
    request: Request,
    db: Session = Depends(get_db)
):
    staff = require_staff(request, db)

    if not staff:
        return RedirectResponse(
            url="/staff-login",
            status_code=303
        )

    if not staff.branch_id or not staff.counter_id:
        return RedirectResponse(
            url="/staff-dashboard",
            status_code=303
        )

    # Check if this counter is already serving a customer.

    current_token = db.query(Token).filter(
        Token.branch_id == staff.branch_id,
        Token.counter_id == staff.counter_id,
        Token.status == "SERVING"
    ).first()

    if current_token:
        return RedirectResponse(
            url="/staff-dashboard",
            status_code=303
        )

    # Find the next waiting customer in this branch.

    next_token = db.query(Token).filter(
        Token.branch_id == staff.branch_id,
        Token.status == "WAITING"
    ).order_by(
        Token.created_at.asc(),
        Token.id.asc()
    ).first()

    if not next_token:
        return RedirectResponse(
            url="/staff-dashboard",
            status_code=303
        )

    next_token.status = "SERVING"
    next_token.counter_id = staff.counter_id
    next_token.called_at = datetime.now()

    event = QueueEvent(
        token_id=next_token.id,
        event_type="CALLED",
        description=(
            f"Customer called at {staff.counter.counter_name}"
        ),
        performed_by=staff.id
    )

    db.add(event)
    db.commit()

    return RedirectResponse(
        url="/staff-dashboard",
        status_code=303
    )


# --------------------------------
# STAFF COMPLETE CUSTOMER
# --------------------------------

@app.post("/complete-token/{token_id}")
def complete_token(
    token_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    staff = require_staff(request, db)

    if not staff:
        return RedirectResponse(
            url="/staff-login",
            status_code=303
        )

    if not staff.branch_id or not staff.counter_id:
        return RedirectResponse(
            url="/staff-dashboard",
            status_code=303
        )

    token = db.query(Token).filter(
        Token.id == token_id,
        Token.branch_id == staff.branch_id,
        Token.counter_id == staff.counter_id,
        Token.status == "SERVING"
    ).first()

    if not token:
        return RedirectResponse(
            url="/staff-dashboard",
            status_code=303
        )

    token.status = "COMPLETED"
    token.completed_at = datetime.now()

    event = QueueEvent(
        token_id=token.id,
        event_type="COMPLETED",
        description="Customer service completed",
        performed_by=staff.id
    )

    db.add(event)
    db.commit()

    return RedirectResponse(
        url="/staff-dashboard",
        status_code=303
    )


# --------------------------------
# STAFF RECALL CUSTOMER
# --------------------------------

@app.post("/recall-token/{token_id}")
def recall_token(
    token_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    staff = require_staff(request, db)

    if not staff:
        return RedirectResponse(
            url="/staff-login",
            status_code=303
        )

    if not staff.branch_id or not staff.counter_id:
        return RedirectResponse(
            url="/staff-dashboard",
            status_code=303
        )

    token = db.query(Token).filter(
        Token.id == token_id,
        Token.branch_id == staff.branch_id,
        Token.counter_id == staff.counter_id,
        Token.status == "SERVING"
    ).first()

    if not token:
        return RedirectResponse(
            url="/staff-dashboard",
            status_code=303
        )

    token.called_at = datetime.now()

    event = QueueEvent(
        token_id=token.id,
        event_type="RECALLED",
        description="Customer token recalled by staff",
        performed_by=staff.id
    )

    db.add(event)
    db.commit()

    return RedirectResponse(
        url="/staff-dashboard",
        status_code=303
    )


# --------------------------------
# STAFF SKIP CUSTOMER
# --------------------------------

@app.post("/skip-token/{token_id}")
def skip_token(
    token_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    staff = require_staff(request, db)

    if not staff:
        return RedirectResponse(
            url="/staff-login",
            status_code=303
        )

    if not staff.branch_id or not staff.counter_id:
        return RedirectResponse(
            url="/staff-dashboard",
            status_code=303
        )

    token = db.query(Token).filter(
        Token.id == token_id,
        Token.branch_id == staff.branch_id,
        Token.counter_id == staff.counter_id,
        Token.status == "SERVING"
    ).first()

    if not token:
        return RedirectResponse(
            url="/staff-dashboard",
            status_code=303
        )

    token.status = "SKIPPED"

    event = QueueEvent(
        token_id=token.id,
        event_type="SKIPPED",
        description="Customer skipped because they were not present",
        performed_by=staff.id
    )

    db.add(event)
    db.commit()

    return RedirectResponse(
        url="/staff-dashboard",
        status_code=303
    )


# --------------------------------
# CUSTOMER DISPLAY BOARD
# --------------------------------

@app.get("/display-board")
def display_board(
    request: Request,
    branch_id: int = 0,
    db: Session = Depends(get_db)
):
    branches = db.query(Branch).filter(
        Branch.is_active == True
    ).order_by(Branch.branch_name).all()

    selected_branch = None

    serving_query = db.query(Token).filter(
        Token.status == "SERVING"
    )

    waiting_query = db.query(Token).filter(
        Token.status == "WAITING"
    )

    if branch_id:

        selected_branch = db.query(Branch).filter(
            Branch.id == branch_id,
            Branch.is_active == True
        ).first()

        if selected_branch:
            serving_query = serving_query.filter(
                Token.branch_id == branch_id
            )

            waiting_query = waiting_query.filter(
                Token.branch_id == branch_id
            )

    serving_tokens = serving_query.order_by(
        Token.called_at.asc()
    ).all()

    waiting_tokens = waiting_query.order_by(
        Token.created_at.asc(),
        Token.id.asc()
    ).all()

    return templates.TemplateResponse(
        request=request,
        name="display_board.html",
        context={
            "branches": branches,
            "selected_branch": selected_branch,
            "selected_branch_id": branch_id,
            "serving_tokens": serving_tokens,
            "waiting_tokens": waiting_tokens
        }
    )


# --------------------------------
# QUEUE ANALYTICS - COUNTER SPECIFIC
# --------------------------------


# --------------------------------
# QUEUE ANALYTICS - ADMIN AND STAFF
# --------------------------------

# =========================
# QUEUE ANALYTICS - ADMIN AND STAFF
# =========================


# =========================
# QUEUE ANALYTICS - ADMIN, STAFF AND DATE FILTER
# =========================

@app.get("/analytics")
def analytics(
    request: Request,
    period: str = "all",
    db: Session = Depends(get_db)
):

    # Allow only supported date periods
    if period not in ["all", "today", "week", "month"]:
        period = "all"

    # Check Admin or Staff login
    admin = require_admin(request, db)

    if admin:
        is_admin = True
        staff = None
    else:
        staff = require_staff(request, db)
        is_admin = False

    if not admin and not staff:
        return RedirectResponse(url="/admin-login", status_code=303)

    # =========================
    # DATE FILTER
    # =========================

    today = date.today()

    if period == "today":
        start_date = today
        end_date = today + timedelta(days=1)

    elif period == "week":
        start_date = today - timedelta(days=today.weekday())
        end_date = start_date + timedelta(days=7)

    elif period == "month":
        start_date = today.replace(day=1)

        if today.month == 12:
            end_date = date(today.year + 1, 1, 1)
        else:
            end_date = date(today.year, today.month + 1, 1)

    else:
        start_date = None
        end_date = None

    # Base token query
    token_query = db.query(Token)

    if start_date and end_date:
        start_datetime = datetime.combine(
            start_date,
            time.min
        )

        end_datetime = datetime.combine(
            end_date,
            time.min
        )

        token_query = token_query.filter(
            Token.created_at >= start_datetime,
            Token.created_at < end_datetime
        )

    # =========================
    # ADMIN ANALYTICS
    # =========================

    if is_admin:

        total_tokens = token_query.count()

        completed_tokens = token_query.filter(
            Token.status == "COMPLETED"
        ).count()

        waiting_tokens = token_query.filter(
            Token.status == "WAITING"
        ).count()

        serving_tokens = token_query.filter(
            Token.status == "SERVING"
        ).count()

        skipped_tokens = token_query.filter(
            Token.status == "SKIPPED"
        ).count()

        # Branch-wise analytics
        branches = db.query(Branch).order_by(
            Branch.branch_name
        ).all()

        branch_stats = []

        for branch in branches:

            branch_query = token_query.filter(
                Token.branch_id == branch.id
            )

            branch_stats.append({
                "branch_name": branch.branch_name,
                "branch_type": branch.branch_type,
                "total_tokens": branch_query.count(),

                "completed_tokens": branch_query.filter(
                    Token.status == "COMPLETED"
                ).count(),

                "waiting_tokens": branch_query.filter(
                    Token.status == "WAITING"
                ).count(),

                "serving_tokens": branch_query.filter(
                    Token.status == "SERVING"
                ).count(),

                "skipped_tokens": branch_query.filter(
                    Token.status == "SKIPPED"
                ).count()
            })

        branch_name = "All Branches"
        counter_name = "All Counters"

    # =========================
    # STAFF ANALYTICS
    # =========================

    else:

        counter_id = staff.counter_id

        staff_query = token_query.filter(
            Token.counter_id == counter_id
        )

        total_tokens = staff_query.count()

        completed_tokens = staff_query.filter(
            Token.status == "COMPLETED"
        ).count()

        serving_tokens = staff_query.filter(
            Token.status == "SERVING"
        ).count()

        skipped_tokens = staff_query.filter(
            Token.status == "SKIPPED"
        ).count()

        # Waiting tokens in staff member's branch
        waiting_tokens = token_query.filter(
            Token.branch_id == staff.branch_id,
            Token.status == "WAITING"
        ).count()

        branch = db.query(Branch).filter(
            Branch.id == staff.branch_id
        ).first()

        counter = db.query(Counter).filter(
            Counter.id == staff.counter_id
        ).first()

        branch_name = branch.branch_name if branch else "Unknown Branch"

        counter_name = (
            counter.counter_name if counter else "Unknown Counter"
        )

        branch_stats = []

    # =========================
    # DISPLAY ANALYTICS PAGE
    # =========================

    return templates.TemplateResponse(
        request,
        "analytics.html",
        {
            "total_tokens": total_tokens,
            "completed_tokens": completed_tokens,
            "waiting_tokens": waiting_tokens,
            "serving_tokens": serving_tokens,
            "skipped_tokens": skipped_tokens,
            "branch_stats": branch_stats,
            "is_admin": is_admin,
            "branch_name": branch_name,
            "counter_name": counter_name,
            "period": period
        }
    )
