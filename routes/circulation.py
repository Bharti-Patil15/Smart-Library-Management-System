from datetime import date, datetime, timedelta
from flask import Blueprint, current_app, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_
from forms import IssueBookForm, ReturnBookForm
from models import Book, Issue, ReturnRecord, Settings, Student, db
from routes import create_notification

circulation_bp = Blueprint("circulation", __name__)


def _next_issue_code() -> str:
    last = Issue.query.order_by(Issue.id.desc()).first()
    next_num = 1001 + (last.id if last else 0)
    candidate = f"ISS-{next_num}"
    while Issue.query.filter_by(issue_code=candidate).first():
        next_num += 1
        candidate = f"ISS-{next_num}"
    return candidate


@circulation_bp.route("/issue-book", methods=["GET", "POST"])
@login_required
def issue_book():
    settings = Settings.get_settings()
    form = IssueBookForm()

    students = Student.query.order_by(Student.full_name.asc()).all()
    books = Book.query.order_by(Book.title.asc()).all()

    form.student_id.choices = [(s.id, f"{s.student_id} — {s.full_name} ({s.course})") for s in students]
    form.book_id.choices = [
        (
            b.id,
            f"{b.book_code} — {b.title} by {b.author} [{b.available_quantity}/{b.total_quantity} avail]",
        )
        for b in books
    ]

    if request.method == "GET":
        form.issue_date.data = date.today()
        form.due_date.data = date.today() + timedelta(days=settings.default_loan_days)
        preselect_book = request.args.get("book_id", type=int)
        preselect_student = request.args.get("student_id", type=int)
        if preselect_book:
            form.book_id.data = preselect_book
        if preselect_student:
            form.student_id.data = preselect_student

    if form.validate_on_submit():
        student = db.session.get(Student, form.student_id.data)
        book = db.session.get(Book, form.book_id.data)

        if not student or not book:
            flash("Invalid student or book selection.", "danger")
        elif form.due_date.data < form.issue_date.data:
            flash("Due date cannot be earlier than issue date.", "danger")
        elif book.available_quantity <= 0:
            flash(f"'{book.title}' is currently unavailable (0 copies in stock).", "danger")
        elif Issue.query.filter_by(
            student_id=student.id, book_id=book.id, status="issued"
        ).first():
            flash(
                f"Duplicate active issue blocked: {student.full_name} already has '{book.title}' issued.",
                "danger",
            )
        elif student.active_issues_count >= settings.max_books_per_student:
            flash(
                f"{student.full_name} has reached the limit of {settings.max_books_per_student} active issued books.",
                "warning",
            )
        else:
            issue = Issue(
                issue_code=_next_issue_code(),
                student_id=student.id,
                book_id=book.id,
                issue_date=form.issue_date.data,
                due_date=form.due_date.data,
                status="issued",
                notes=(form.notes.data or "").strip(),
                issued_by_id=current_user.id,
            )
            book.available_quantity -= 1
            db.session.add(issue)

            create_notification(
                "Book Issued",
                f"Issued '{book.title}' ({issue.issue_code}) to {student.full_name} ({student.student_id}).",
                category="issue",
                level="info",
            )
            if book.available_quantity <= settings.low_stock_threshold:
                create_notification(
                    "Low Stock Alert",
                    f"'{book.title}' now has only {book.available_quantity} copy/copies remaining.",
                    category="low_stock",
                    level="warning",
                )
            db.session.commit()
            flash(
                f"Book '{book.title}' issued to {student.full_name} (Ref: {issue.issue_code}).",
                "success",
            )
            return redirect(url_for("circulation.issue_book"))

    page = request.args.get("page", 1, type=int)
    q = request.args.get("q", "", type=str).strip()
    status_filter = request.args.get("status", "", type=str).strip()

    history_query = Issue.query.join(Student).join(Book)
    if q:
        pattern = f"%{q}%"
        history_query = history_query.filter(
            or_(
                Issue.issue_code.ilike(pattern),
                Book.title.ilike(pattern),
                Book.isbn.ilike(pattern),
                Student.full_name.ilike(pattern),
                Student.student_id.ilike(pattern),
            )
        )
    if status_filter in ("issued", "returned"):
        history_query = history_query.filter(Issue.status == status_filter)
    elif status_filter == "overdue":
        history_query = history_query.filter(Issue.status == "issued", Issue.due_date < date.today())

    pagination = history_query.order_by(Issue.created_at.desc(), Issue.id.desc()).paginate(
        page=page,
        per_page=current_app.config["ITEMS_PER_PAGE"],
        error_out=False,
    )

    book_stock_map = {
        b.id: {
            "title": b.title,
            "author": b.author,
            "isbn": b.isbn,
            "available": b.available_quantity,
            "total": b.total_quantity,
        }
        for b in books
    }

    return render_template(
        "issue_book.html",
        form=form,
        issues=pagination.items,
        pagination=pagination,
        q=q,
        status_filter=status_filter,
        book_stock_map=book_stock_map,
        default_loan_days=settings.default_loan_days,
    )


@circulation_bp.route("/return-book", methods=["GET", "POST"])
@circulation_bp.route("/return-book/<int:issue_id>", methods=["GET"])
@login_required
def return_book(issue_id: int | None = None):
    settings = Settings.get_settings()
    active_issues = (
        Issue.query.filter_by(status="issued")
        .order_by(Issue.due_date.asc(), Issue.id.desc())
        .all()
    )

    form = ReturnBookForm()
    form.issue_id.choices = [
        (
            i.id,
            f"{i.issue_code} | {i.book.title} — {i.student.full_name} ({i.student.student_id}) | Due: {i.due_date.strftime('%d %b %Y')}",
        )
        for i in active_issues
    ]

    if request.method == "GET":
        form.return_date.data = date.today()
        if issue_id:
            form.issue_id.data = issue_id
        elif active_issues:
            form.issue_id.data = active_issues[0].id

    if form.validate_on_submit():
        issue = db.session.get(Issue, form.issue_id.data)
        if not issue:
            flash("Selected issue record was not found.", "danger")
        elif issue.status == "returned" or ReturnRecord.query.filter_by(issue_id=issue.id).first():
            flash(f"Duplicate return blocked: Issue {issue.issue_code} has already been returned.", "danger")
        elif form.return_date.data < issue.issue_date:
            flash("Return date cannot be earlier than the original issue date.", "danger")
        else:
            late_days = max(0, (form.return_date.data - issue.due_date).days)
            fine_rate = float(settings.fine_per_day)
            fine_amount = round(late_days * fine_rate, 2) if late_days > 0 else 0.0

            record = ReturnRecord(
                issue_id=issue.id,
                return_date=form.return_date.data,
                late_days=late_days,
                fine_rate=fine_rate,
                fine_amount=fine_amount,
                fine_paid=True if fine_amount == 0 else bool(form.fine_paid.data),
                remarks=(form.remarks.data or "").strip(),
                processed_by_id=current_user.id,
            )
            issue.status = "returned"
            if issue.book.available_quantity < issue.book.total_quantity:
                issue.book.available_quantity += 1

            db.session.add(record)
            msg = (
                f"Returned '{issue.book.title}' ({issue.issue_code}) from {issue.student.full_name}."
                + (f" Late by {late_days} day(s), Fine: ₹{fine_amount:.2f}." if late_days > 0 else " On-time return.")
            )
            create_notification(
                "Book Returned",
                msg,
                category="return",
                level="warning" if late_days > 0 else "success",
            )
            db.session.commit()
            flash(msg, "success")
            return redirect(url_for("circulation.return_book"))

    page = request.args.get("page", 1, type=int)
    return_pagination = ReturnRecord.query.order_by(ReturnRecord.created_at.desc(), ReturnRecord.id.desc()).paginate(
        page=page,
        per_page=current_app.config["ITEMS_PER_PAGE"],
        error_out=False,
    )

    return render_template(
        "return_book.html",
        form=form,
        active_issues=active_issues,
        return_records=return_pagination.items,
        pagination=return_pagination,
        fine_per_day=settings.fine_per_day,
    )


@circulation_bp.route("/api/calculate-fine/<int:issue_id>")
@login_required
def calculate_fine_api(issue_id: int):
    issue = Issue.query.get_or_404(issue_id)
    settings = Settings.get_settings()
    ret_str = request.args.get("return_date", "")
    try:
        ret_date = datetime.strptime(ret_str, "%Y-%m-%d").date() if ret_str else date.today()
    except ValueError:
        ret_date = date.today()

    late_days = max(0, (ret_date - issue.due_date).days)
    fine_amount = round(late_days * float(settings.fine_per_day), 2)

    return jsonify(
        {
            "issue_code": issue.issue_code,
            "student": f"{issue.student.full_name} ({issue.student.student_id})",
            "book": issue.book.title,
            "issue_date": issue.issue_date.strftime("%Y-%m-%d"),
            "due_date": issue.due_date.strftime("%Y-%m-%d"),
            "return_date": ret_date.strftime("%Y-%m-%d"),
            "late_days": late_days,
            "fine_rate": float(settings.fine_per_day),
            "fine_amount": fine_amount,
            "invalid_date": ret_date < issue.issue_date,
        }
    )
