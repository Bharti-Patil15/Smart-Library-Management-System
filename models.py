from datetime import date, datetime, timezone
from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Admin(UserMixin, db.Model):
    __tablename__ = "admins"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(80), nullable=False, default="Chief Librarian")
    must_change_password = db.Column(db.Boolean, nullable=False, default=True)
    last_login = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    issued_records = db.relationship("Issue", back_populates="issued_by", lazy="dynamic")
    processed_returns = db.relationship("ReturnRecord", back_populates="processed_by", lazy="dynamic")

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def __repr__(self) -> str:
        return f"<Admin {self.username}>"


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    books = db.relationship("Book", back_populates="category", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<Category {self.name}>"


class Book(db.Model):
    __tablename__ = "books"
    __table_args__ = (
        db.CheckConstraint("total_quantity >= 0", name="ck_book_total_non_neg"),
        db.CheckConstraint("available_quantity >= 0", name="ck_book_avail_non_neg"),
        db.CheckConstraint("available_quantity <= total_quantity", name="ck_book_avail_lte_total"),
    )

    id = db.Column(db.Integer, primary_key=True)
    book_code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    isbn = db.Column(db.String(32), unique=True, nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False, index=True)
    author = db.Column(db.String(150), nullable=False, index=True)
    publisher = db.Column(db.String(150), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False, index=True)
    publication_year = db.Column(db.Integer, nullable=False)
    total_quantity = db.Column(db.Integer, nullable=False, default=1)
    available_quantity = db.Column(db.Integer, nullable=False, default=1)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    category = db.relationship("Category", back_populates="books")
    issues = db.relationship("Issue", back_populates="book", lazy="dynamic")

    @property
    def issued_count(self) -> int:
        return max(0, self.total_quantity - self.available_quantity)

    @property
    def is_available(self) -> bool:
        return self.available_quantity > 0

    def __repr__(self) -> str:
        return f"<Book {self.book_code}: {self.title}>"


class Student(db.Model):
    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(40), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(150), nullable=False, index=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    department = db.Column(db.String(100), nullable=False)
    course = db.Column(db.String(100), nullable=False)
    registration_date = db.Column(db.Date, nullable=False, default=date.today)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    issues = db.relationship("Issue", back_populates="student", lazy="dynamic")

    @property
    def active_issues_count(self) -> int:
        return self.issues.filter_by(status="issued").count()

    def __repr__(self) -> str:
        return f"<Student {self.student_id}: {self.full_name}>"


class Issue(db.Model):
    __tablename__ = "issues"

    id = db.Column(db.Integer, primary_key=True)
    issue_code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    book_id = db.Column(db.Integer, db.ForeignKey("books.id"), nullable=False, index=True)
    issue_date = db.Column(db.Date, nullable=False, default=date.today)
    due_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="issued", index=True)
    notes = db.Column(db.String(255), nullable=True)
    issued_by_id = db.Column(db.Integer, db.ForeignKey("admins.id"), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    student = db.relationship("Student", back_populates="issues")
    book = db.relationship("Book", back_populates="issues")
    issued_by = db.relationship("Admin", back_populates="issued_records")
    return_record = db.relationship(
        "ReturnRecord",
        back_populates="issue",
        uselist=False,
        cascade="all, delete-orphan",
    )

    @property
    def is_overdue(self) -> bool:
        return self.status == "issued" and date.today() > self.due_date

    @property
    def current_overdue_days(self) -> int:
        if self.status == "returned" and self.return_record:
            return self.return_record.late_days
        if self.status == "issued" and date.today() > self.due_date:
            return (date.today() - self.due_date).days
        return 0

    def estimated_fine(self, fine_per_day: float) -> float:
        return round(self.current_overdue_days * float(fine_per_day), 2)

    def __repr__(self) -> str:
        return f"<Issue {self.issue_code} ({self.status})>"


class ReturnRecord(db.Model):
    __tablename__ = "return_records"

    id = db.Column(db.Integer, primary_key=True)
    issue_id = db.Column(db.Integer, db.ForeignKey("issues.id"), unique=True, nullable=False, index=True)
    return_date = db.Column(db.Date, nullable=False, default=date.today)
    late_days = db.Column(db.Integer, nullable=False, default=0)
    fine_rate = db.Column(db.Float, nullable=False, default=5.0)
    fine_amount = db.Column(db.Float, nullable=False, default=0.0)
    fine_paid = db.Column(db.Boolean, nullable=False, default=True)
    remarks = db.Column(db.String(255), nullable=True)
    processed_by_id = db.Column(db.Integer, db.ForeignKey("admins.id"), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    issue = db.relationship("Issue", back_populates="return_record")
    processed_by = db.relationship("Admin", back_populates="processed_returns")

    def __repr__(self) -> str:
        return f"<ReturnRecord issue={self.issue_id} fine={self.fine_amount}>"


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(30), nullable=False, default="system")
    level = db.Column(db.String(20), nullable=False, default="info")
    is_read = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    def __repr__(self) -> str:
        return f"<Notification {self.title}>"


class Settings(db.Model):
    __tablename__ = "settings"

    id = db.Column(db.Integer, primary_key=True)
    library_name = db.Column(db.String(150), nullable=False, default="SmartLib MCA Central Library")
    college_name = db.Column(db.String(150), nullable=False, default="Department of Computer Applications (MCA)")
    fine_per_day = db.Column(db.Float, nullable=False, default=5.0)
    default_loan_days = db.Column(db.Integer, nullable=False, default=14)
    low_stock_threshold = db.Column(db.Integer, nullable=False, default=2)
    max_books_per_student = db.Column(db.Integer, nullable=False, default=5)
    updated_at = db.Column(db.DateTime, nullable=False, default=utc_now, onupdate=utc_now)

    @classmethod
    def get_settings(cls) -> "Settings":
        setting = cls.query.first()
        if not setting:
            setting = cls()
            db.session.add(setting)
            db.session.commit()
        return setting
