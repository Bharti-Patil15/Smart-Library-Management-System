# SmartLib MCA – Smart Library Management System

A web-based Library Management System built as an MCA academic project. SmartLib MCA provides an administrator portal to manage books, categories, students, book issue and return transactions, overdue books, fines, alerts, and reports.

## Project Overview

SmartLib MCA brings common library operations into one application. The dashboard summarizes library activity, while dedicated modules support catalog management, student management, circulation, policy settings, and reporting.

## Key Features

### Admin Account and Access
- Administrator login and session-based access.
- Password hashing and password-change functionality.
- Admin profile menu.
- First-login password update flow for the demonstration account.
- CSRF protection for form submissions using Flask-WTF.

### Dashboard and Analytics
- Summary cards for total books, total students, available books, issued books, overdue books, and fines.
- Monthly book issues and returns chart.
- Most-borrowed-books chart.
- Recent book issues and recent activity feed.
- Overdue-book notifications and low-stock alerts.

### Book and Category Management
- Add, view, edit, search, and delete book records.
- Store book code, ISBN, title, author, publisher, publication year, category, quantity, and description.
- Manage book categories.
- Filter books by category or stock status.
- Protect books with active issue transactions from unsafe deletion.

### Student Management
- Register, view, edit, and search student records.
- Filter students by department.
- View individual student details and borrowing/fine history.

### Book Issue and Return
- Issue books to registered students.
- Check book availability before issuing.
- Prevent duplicate active issue of the same book to the same student.
- Apply a per-student active-book limit.
- Set issue and due dates.
- Record returns and restore available inventory.
- Calculate overdue fines using the configured daily rate.
- Prevent duplicate return processing.

### Search, Reports, and CSV Export
- Search across book title, author, ISBN, student name, and student ID.
- Reports for all books, issued books, returned books, overdue books, and fine collection.
- Export report data to UTF-8 CSV.

### Library Policy Settings
The settings screen includes:
- Library name and institution/department.
- Overdue fine per day.
- Default loan duration.
- Low-stock alert threshold.
- Maximum active books per student.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | HTML5, CSS3, JavaScript, Bootstrap 5, Bootstrap Icons |
| Charts | Chart.js |
| Backend | Python 3, Flask |
| Database ORM | Flask-SQLAlchemy |
| Authentication | Flask-Login, Werkzeug password hashing |
| Forms and Security | Flask-WTF, WTForms, CSRF protection |
| Database | SQLite |
| Testing | Pytest |

## Project Structure

```text
smart_library_system/
├── app.py
├── config.py
├── models.py
├── forms.py
├── seed.py
├── requirements.txt
├── README.md
├── routes/
│   ├── __init__.py
│   ├── auth.py
│   ├── dashboard.py
│   ├── books.py
│   ├── students.py
│   ├── circulation.py
│   ├── reports.py
│   └── settings.py
├── templates/
├── static/
├── instance/       # SQLite database is created here
├── exports/        # Generated CSV exports
└── tests/
    └── test_app.py
```

> Make sure the names and files in your repository match your actual project. Database and export folders may be generated automatically when the application runs.

## Requirements

- Python 3 installed.
- Visual Studio Code or another code editor (optional).
- A modern web browser.

## Installation and Setup

### 1. Get the project

Clone your repository:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd YOUR_PROJECT_FOLDER
```

If you downloaded the project ZIP, extract it and open the extracted project folder in VS Code.

### 2. Create a virtual environment

**Windows PowerShell:**

```powershell
python -m venv .venv
```

### 3. Activate the virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks script execution, use Command Prompt:

```bat
.venv\Scripts\activate.bat
```

### 4. Install dependencies

Run this command from the folder that contains `requirements.txt`:

```bash
python -m pip install -r requirements.txt
```

### 5. Run the application

Run this command from the folder that contains `app.py`:

```bash
python app.py
```

### 6. Open the application

Visit:

```text
http://127.0.0.1:5000
```

Keep the terminal open while using the application. To stop the Flask development server, press `Ctrl + C` in the terminal.

## Default Demonstration Login

The project information specifies these initial demonstration credentials:

| Field | Value |
|---|---|
| Username | `admin` |
| Password | `Bharti@123` |

The first-login flow requires the administrator to change the default password. If the seeder or administrator account has already been used, the current database may have a different password. Use the project's supported admin process to change or reset credentials.

## Running Tests

From the project root folder:

```bash
python -m pytest -v
```

## Demo Data

The project specification describes automatic creation of the SQLite database and demonstration data on first startup. The described seed data includes:
- 5 book categories
- 15 sample books
- 10 sample students
- 13 sample issue and return history records

The supplied dashboard screenshot shows example values: 63 total books, 10 students, 57 available books, 6 issued books, 3 overdue books, and ₹135 total fine (₹55 paid). These are values shown in the demonstration screenshots; actual values may change as the database is updated.

## Screenshots

Add screenshots to a folder named `screenshots/` in your repository and reference them here. Example:

```markdown
![SmartLib Dashboard](screenshots/dashboard.png)
```

Recommended screenshots:
- Dashboard overview
- Book issue management
- Admin account menu
- Library settings
- Add new book form
- Recent activities
- Recent book issues
- Overdue and low-stock alerts
- Most borrowed books chart
- Monthly issues and returns chart

## Security and GitHub Upload Notes

Before pushing the project to GitHub:
- Do not upload your `.venv/` folder.
- Do not upload real student personal information.
- Do not commit production passwords, secret keys, or private configuration values.
- Avoid uploading a database containing real institutional records.
- Add generated database files and private environment files to `.gitignore`.
- Use a strong secret key and a non-default admin password outside the demo environment.
- The Flask development server is intended for local development/demo use, not production deployment.

Example `.gitignore`:

```gitignore
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
instance/*.db
exports/*.csv
.env
```

## Future Enhancements

Possible improvements include:
- Student login portal.
- Email reminders for upcoming due dates.
- Barcode or QR-code scanning.
- Fine payment tracking and receipts.
- Cloud deployment.
- More detailed analytics and downloadable PDF reports.

## Academic Project

Project Name: Smart Library Management System (SmartLib MCA)  
Project Type: Full-Stack Web Application  
Purpose: MCA academic project and live demonstration

