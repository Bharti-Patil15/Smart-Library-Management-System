from datetime import date, timedelta
from flask_wtf import FlaskForm
from wtforms import (
    BooleanField,
    DateField,
    FloatField,
    IntegerField,
    PasswordField,
    SelectField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange, Optional, Regexp


class LoginForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(min=2, max=64)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=4, max=128)])
    remember_me = BooleanField("Keep me signed in")
    submit = SubmitField("Sign In")


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField("Current Password", validators=[DataRequired()])
    new_password = PasswordField(
        "New Password",
        validators=[
            DataRequired(),
            Length(min=8, max=128, message="Password must be at least 8 characters long."),
        ],
    )
    confirm_password = PasswordField(
        "Confirm New Password",
        validators=[
            DataRequired(),
            EqualTo("new_password", message="New passwords must match."),
        ],
    )
    submit = SubmitField("Update Password")


class AdminProfileForm(FlaskForm):
    full_name = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField("Email Address", validators=[DataRequired(), Email(), Length(max=150)])
    role = StringField("Designation", validators=[DataRequired(), Length(min=2, max=80)])
    submit = SubmitField("Save Profile")


class CategoryForm(FlaskForm):
    name = StringField("Category Name", validators=[DataRequired(), Length(min=2, max=100)])
    description = TextAreaField("Description", validators=[Optional(), Length(max=500)])
    submit = SubmitField("Save Category")


class BookForm(FlaskForm):
    book_code = StringField(
        "Book ID / Code",
        validators=[
            DataRequired(),
            Length(min=3, max=30),
            Regexp(r"^[A-Za-z0-9\-_]+$", message="Book ID may contain only letters, numbers, hyphens, or underscores."),
        ],
    )
    isbn = StringField(
        "ISBN",
        validators=[
            DataRequired(),
            Length(min=10, max=32),
            Regexp(r"^[0-9Xx\- ]+$", message="Enter a valid 10 or 13 digit ISBN."),
        ],
    )
    title = StringField("Book Title", validators=[DataRequired(), Length(min=2, max=200)])
    author = StringField("Author", validators=[DataRequired(), Length(min=2, max=150)])
    publisher = StringField("Publisher", validators=[DataRequired(), Length(min=2, max=150)])
    category_id = SelectField("Category", coerce=int, validators=[DataRequired()])
    publication_year = IntegerField(
        "Publication Year",
        validators=[DataRequired(), NumberRange(min=1900, max=2100)],
    )
    total_quantity = IntegerField(
        "Total Quantity",
        validators=[DataRequired(), NumberRange(min=1, max=1000)],
    )
    description = TextAreaField("Book Description", validators=[Optional(), Length(max=2000)])
    submit = SubmitField("Save Book")


class StudentForm(FlaskForm):
    student_id = StringField(
        "Student ID",
        validators=[
            DataRequired(),
            Length(min=3, max=40),
            Regexp(r"^[A-Za-z0-9\-_]+$", message="Student ID may contain only letters, numbers, hyphens, or underscores."),
        ],
    )
    full_name = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=150)])
    email = StringField("Email Address", validators=[DataRequired(), Email(), Length(max=150)])
    phone = StringField(
        "Phone Number",
        validators=[
            DataRequired(),
            Length(min=7, max=20),
            Regexp(r"^[0-9+\-\s()]+$", message="Enter a valid phone number."),
        ],
    )
    department = StringField("Department", validators=[DataRequired(), Length(min=2, max=100)])
    course = StringField("Course / Semester", validators=[DataRequired(), Length(min=2, max=100)])
    registration_date = DateField("Registration Date", default=date.today, validators=[DataRequired()])
    submit = SubmitField("Save Student")


class IssueBookForm(FlaskForm):
    student_id = SelectField("Select Student", coerce=int, validators=[DataRequired()])
    book_id = SelectField("Select Book", coerce=int, validators=[DataRequired()])
    issue_date = DateField("Issue Date", default=date.today, validators=[DataRequired()])
    due_date = DateField(
        "Due Date",
        default=lambda: date.today() + timedelta(days=14),
        validators=[DataRequired()],
    )
    notes = StringField("Remarks (Optional)", validators=[Optional(), Length(max=255)])
    submit = SubmitField("Confirm & Issue Book")


class ReturnBookForm(FlaskForm):
    issue_id = SelectField("Select Active Issue", coerce=int, validators=[DataRequired()])
    return_date = DateField("Return Date", default=date.today, validators=[DataRequired()])
    fine_paid = BooleanField("Fine Collected / Settled", default=True)
    remarks = StringField("Return Remarks (Optional)", validators=[Optional(), Length(max=255)])
    submit = SubmitField("Process Book Return")


class SettingsForm(FlaskForm):
    library_name = StringField("Library Name", validators=[DataRequired(), Length(min=2, max=150)])
    college_name = StringField("Institution / Department", validators=[DataRequired(), Length(min=2, max=150)])
    fine_per_day = FloatField(
        "Overdue Fine per Day (₹)",
        validators=[DataRequired(), NumberRange(min=0, max=1000)],
    )
    default_loan_days = IntegerField(
        "Default Loan Duration (Days)",
        validators=[DataRequired(), NumberRange(min=1, max=180)],
    )
    low_stock_threshold = IntegerField(
        "Low Stock Alert Threshold",
        validators=[DataRequired(), NumberRange(min=0, max=50)],
    )
    max_books_per_student = IntegerField(
        "Max Active Books per Student",
        validators=[DataRequired(), NumberRange(min=1, max=25)],
    )
    submit = SubmitField("Save Library Settings")
