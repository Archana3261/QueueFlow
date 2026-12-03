# QueueFlow – Smart Queue Management System

A web-based queue management system developed using **Python, FastAPI, SQLAlchemy, MySQL, HTML, and CSS**. QueueFlow helps organizations manage customer queues digitally, reduce waiting time, and improve service efficiency.

## 🚀 Features

### Customer Module
- Customer registration and login
- View available branches
- Select services and book queue tokens
- Track token status and queue position
- View booking history

### Staff Module
- Staff login and dashboard
- Call the next customer
- Recall, complete, and skip tokens
- Monitor waiting and serving customers

### Admin Module
- Admin dashboard with statistics
- Manage branches, services, and counters
- Manage staff and customers
- View analytics with date filters

### Display Board
- Live serving and waiting token information
- Branch-based queue display
- Automatic page refresh

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | REST API and web framework |
| SQLAlchemy | Database ORM |
| MySQL | Database |
| HTML5 | Frontend structure |
| CSS3 | Styling and responsive design |
| Jinja2 | Dynamic HTML templates |

## 📂 Project Structure

```text
QueueFlow/
│
├── main.py
├── database.py
├── models/
├── templates/
├── dependencies.py
├── security.py
├── create_admin.py
├── create_staff.py
├── seed_data.py
├── requirements.txt
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Archana3261/QueueFlow.git
cd QueueFlow
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the environment

Windows PowerShell:

```powershell
venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Configure the database

Create a MySQL database and configure your database connection using environment variables or your local configuration.

### 6. Run the application

```bash
python -m uvicorn main:app --reload
```

Open the application:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

## 🎯 Project Objective

The main objective of QueueFlow is to replace traditional manual queue systems with a digital solution that makes customer service faster, more organized, and easier to manage.

## 👩‍💻 Developed By

**Archana**

GitHub: [Archana3261](https://github.com/Archana3261)

---

⭐ If you find this project useful, consider giving it a star!
