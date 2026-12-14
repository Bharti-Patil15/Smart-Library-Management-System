import os
from datetime import date, timedelta
import pytest

from config import Config


class TestConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


@pytest.fixture()
def client(tmp_path):
    TestConfig.EXPORTS_DIR = str(tmp_path / "exports")
    from app import create_app
    from models import db

    app = create_app(TestConfig)
    with app.app_context():
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def _login_and_update_password(client):
    res = client.post(
        "/login",
        data={"username": "admin", "password": "Admin@123"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Change Password" in res.data

    # Protected route redirects back to change-password while must_change_password=True
    dash_blocked = client.get("/dashboard", follow_redirects=False)
    assert dash_blocked.status_code == 302
    assert "/change-password" in dash_blocked.headers["Location"]

    # Update password on first login
    res_pw = client.post(
        "/change-password",
        data={
            "current_password": "Admin@123",
            "new_password": "NewSecure@2026",
            "confirm_password": "NewSecure@2026",
        },
        follow_redirects=True,
    )
    assert res_pw.status_code == 200
    assert b"Library Operations Dashboard" in res_pw.data


def test_seed_data_no_duplicates(client):
    from models import Book, Category, Issue, Student
    from seed import seed_database

    assert Category.query.count() == 5
    assert Book.query.count() == 15
    assert Student.query.count() == 10
    assert Issue.query.count() >= 10

    # Calling seed again must not duplicate records
    seed_database()
    assert Category.query.count() == 5
    assert Book.query.count() == 15
    assert Student.query.count() == 10


def test_auth_login_logout_and_protected_routes(client):
    # Unauthenticated access redirects to login
    res = client.get("/dashboard", follow_redirects=False)
    assert res.status_code == 302
    assert "/login" in res.headers["Location"]

    _login_and_update_password(client)

    # Logout works
    out = client.post("/logout", follow_redirects=True)
    assert out.status_code == 200
    assert b"Welcome Back" in out.data

    # Login with new password works (case-insensitive username and email)
    res2 = client.post(
        "/login",
        data={"username": "Admin", "password": "NewSecure@2026"},
        follow_redirects=True,
    )
    assert res2.status_code == 200
    assert b"Library Operations Dashboard" in res2.data

    client.post("/logout", follow_redirects=True)
    res3 = client.post(
        "/login",
        data={"username": "admin@smartlibrary.edu", "password": "NewSecure@2026"},
        follow_redirects=True,
    )
    assert res3.status_code == 200
    assert b"Library Operations Dashboard" in res3.data


def test_book_crud_and_search(client):
    from models import Book, Category

    _login_and_update_password(client)
    cat = Category.query.first()

    # Add book
    res = client.post(
        "/books/add",
        data={
            "book_code": "BK-9999",
            "isbn": "9789999999991",
            "title": "Distributed Systems Mastery",
            "author": "Andrew Ng",
            "publisher": "Tech Press",
            "category_id": cat.id,
            "publication_year": 2025,
            "total_quantity": 3,
            "description": "Test description",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    book = Book.query.filter_by(book_code="BK-9999").first()
    assert book is not None
    assert book.available_quantity == 3

    # Edit book
    res_edit = client.post(
        f"/books/{book.id}/edit",
        data={
            "book_code": "BK-9999",
            "isbn": "9789999999991",
            "title": "Distributed Systems Mastery 2nd Ed",
            "author": "Andrew Ng",
            "publisher": "Tech Press",
            "category_id": cat.id,
            "publication_year": 2026,
            "total_quantity": 5,
            "description": "Updated description",
        },
        follow_redirects=True,
    )
    assert res_edit.status_code == 200
    from models import db
    book = db.session.get(Book, book.id)
    assert book.title == "Distributed Systems Mastery 2nd Ed"
    assert book.available_quantity == 5

    # Search by Title / Author / ISBN
    assert b"Distributed Systems Mastery 2nd Ed" in client.get("/search?q=Distributed&by=title").data
    assert b"Distributed Systems Mastery 2nd Ed" in client.get("/search?q=Andrew&by=author").data
    assert b"Distributed Systems Mastery 2nd Ed" in client.get("/search?q=9789999999991&by=isbn").data

    # Delete book
    res_del = client.post(f"/books/{book.id}/delete", follow_redirects=True)
    assert res_del.status_code == 200
    assert db.session.get(Book, book.id) is None


def test_student_crud_and_search(client):
    from models import Student

    _login_and_update_password(client)

    res = client.post(
        "/students/add",
        data={
            "student_id": "MCA2026099",
            "full_name": "Neha Kulkarni",
            "email": "neha.kulkarni@college.edu",
            "phone": "9898989898",
            "department": "Computer Applications",
            "course": "MCA Semester 2",
            "registration_date": date.today().strftime("%Y-%m-%d"),
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    stu = Student.query.filter_by(student_id="MCA2026099").first()
    assert stu is not None

    # Edit
    client.post(
        f"/students/{stu.id}/edit",
        data={
            "student_id": "MCA2026099",
            "full_name": "Neha S. Kulkarni",
            "email": "neha.kulkarni@college.edu",
            "phone": "9898989899",
            "department": "Computer Applications",
            "course": "MCA Semester 4",
            "registration_date": date.today().strftime("%Y-%m-%d"),
        },
        follow_redirects=True,
    )
    from models import db
    assert db.session.get(Student, stu.id).full_name == "Neha S. Kulkarni"

    # Search by student name and ID
    assert b"Neha S. Kulkarni" in client.get("/search?q=Neha&by=student_name").data
    assert b"Neha S. Kulkarni" in client.get("/search?q=MCA2026099&by=student_id").data

    # Delete
    client.post(f"/students/{stu.id}/delete", follow_redirects=True)
    assert db.session.get(Student, stu.id) is None


def test_issue_return_fines_and_reports(client):
    from models import Book, Category, Issue, ReturnRecord, Settings, Student

    _login_and_update_password(client)

    cat = Category.query.first()
    book = Book(
        book_code="BK-7777",
        isbn="9787777777771",
        title="Test Circulation Book",
        author="Test Author",
        publisher="Test Pub",
        category_id=cat.id,
        publication_year=2024,
        total_quantity=1,
        available_quantity=1,
    )
    student1 = Student(
        student_id="MCA2026701",
        full_name="Test Student One",
        email="s1@college.edu",
        phone="9111111111",
        department="MCA",
        course="MCA Sem 1",
    )
    student2 = Student(
        student_id="MCA2026702",
        full_name="Test Student Two",
        email="s2@college.edu",
        phone="9222222222",
        department="MCA",
        course="MCA Sem 1",
    )
    from models import db
    db.session.add_all([book, student1, student2])
    db.session.commit()

    issue_dt = date.today() - timedelta(days=20)
    due_dt = date.today() - timedelta(days=6)  # 6 days overdue

    # Issue to student1
    client.post(
        "/issue-book",
        data={
            "student_id": student1.id,
            "book_id": book.id,
            "issue_date": issue_dt.strftime("%Y-%m-%d"),
            "due_date": due_dt.strftime("%Y-%m-%d"),
            "notes": "Unit test issue",
        },
        follow_redirects=True,
    )
    db.session.refresh(book)
    assert book.available_quantity == 0
    issue = Issue.query.filter_by(student_id=student1.id, book_id=book.id, status="issued").first()
    assert issue is not None

    # Cannot issue unavailable book to student2
    res_unavail = client.post(
        "/issue-book",
        data={
            "student_id": student2.id,
            "book_id": book.id,
            "issue_date": date.today().strftime("%Y-%m-%d"),
            "due_date": (date.today() + timedelta(days=14)).strftime("%Y-%m-%d"),
        },
        follow_redirects=True,
    )
    assert b"unavailable" in res_unavail.data.lower()

    # Duplicate active issue blocked even if quantity increased
    book.total_quantity = 2
    book.available_quantity = 1
    db.session.commit()

    res_dup = client.post(
        "/issue-book",
        data={
            "student_id": student1.id,
            "book_id": book.id,
            "issue_date": date.today().strftime("%Y-%m-%d"),
            "due_date": (date.today() + timedelta(days=14)).strftime("%Y-%m-%d"),
        },
        follow_redirects=True,
    )
    assert b"duplicate active issue" in res_dup.data.lower()

    # Return book 6 days late -> ₹5 * 6 = ₹30 fine
    res_ret = client.post(
        "/return-book",
        data={
            "issue_id": issue.id,
            "return_date": date.today().strftime("%Y-%m-%d"),
            "fine_paid": "y",
            "remarks": "Late return test",
        },
        follow_redirects=True,
    )
    assert res_ret.status_code == 200
    db.session.refresh(issue)
    db.session.refresh(book)
    assert issue.status == "returned"
    assert book.available_quantity == 2
    ret = ReturnRecord.query.filter_by(issue_id=issue.id).first()
    assert ret is not None
    assert ret.late_days == 6
    assert ret.fine_amount == 30.0

    # Duplicate return prevented
    res_dup_ret = client.post(
        "/return-book",
        data={
            "issue_id": issue.id,
            "return_date": date.today().strftime("%Y-%m-%d"),
        },
        follow_redirects=True,
    )
    assert b"duplicate return" in res_dup_ret.data.lower() or b"valid choice" in res_dup_ret.data.lower()

    # Change fine rate via Settings to ₹10/day
    client.post(
        "/settings",
        data={
            "library_name": "SmartLib Central Library",
            "college_name": "MCA Dept",
            "fine_per_day": 10.0,
            "default_loan_days": 14,
            "low_stock_threshold": 2,
            "max_books_per_student": 5,
        },
        follow_redirects=True,
    )
    assert Settings.get_settings().fine_per_day == 10.0

    # On-time return -> ₹0 fine
    client.post(
        "/issue-book",
        data={
            "student_id": student2.id,
            "book_id": book.id,
            "issue_date": date.today().strftime("%Y-%m-%d"),
            "due_date": (date.today() + timedelta(days=7)).strftime("%Y-%m-%d"),
        },
        follow_redirects=True,
    )
    iss2 = Issue.query.filter_by(student_id=student2.id, book_id=book.id, status="issued").first()
    client.post(
        "/return-book",
        data={
            "issue_id": iss2.id,
            "return_date": date.today().strftime("%Y-%m-%d"),
        },
        follow_redirects=True,
    )
    ret2 = ReturnRecord.query.filter_by(issue_id=iss2.id).first()
    assert ret2.late_days == 0
    assert ret2.fine_amount == 0.0

    # Verify all 5 reports & CSV exports
    for rtype in ["all_books", "issued_books", "returned_books", "overdue_books", "fine_collection"]:
        r_page = client.get(f"/reports?type={rtype}")
        assert r_page.status_code == 200
        csv_res = client.get(f"/reports/export/{rtype}")
        assert csv_res.status_code == 200
        assert "text/csv" in csv_res.content_type
