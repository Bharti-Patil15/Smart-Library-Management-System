import csv
import io
import os
from datetime import date, datetime
from flask import Blueprint, Response, current_app, render_template, request
from flask_login import login_required
from sqlalchemy import func, or_
from models import Book, Category, Issue, ReturnRecord, Settings, Student, db

reports_bp = Blueprint("reports", __name__)


def _build_report_data(report_type: str):
    settings = Settings.get_settings()
    today = date.today()

    if report_type == "all_books":
        rows = Book.query.join(Category).order_by(Book.title.asc()).all()
        headers = [
            "Book ID",
            "ISBN",
            "Title",
            "Author",
            "Publisher",
            "Category",
            "Year",
            "Total Qty",
            "Available Qty",
            "Issued Qty",
        ]
        records = [
            [
                b.book_code,
                b.isbn,
                b.title,
                b.author,
                b.publisher,
                b.category.name,
                b.publication_year,
                b.total_quantity,
                b.available_quantity,
                b.issued_count,
            ]
            for b in rows
        ]
        return "All Books Catalog Report", headers, records, rows

    if report_type == "issued_books":
        rows = (
            Issue.query.filter_by(status="issued")
            .order_by(Issue.issue_date.desc(), Issue.id.desc())
            .all()
        )
        headers = [
            "Issue Ref",
            "Student ID",
            "Student Name",
            "Book ID",
            "Book Title",
            "Issue Date",
            "Due Date",
            "Status",
            "Late Days",
        ]
        records = [
            [
                i.issue_code,
                i.student.student_id,
                i.student.full_name,
                i.book.book_code,
                i.book.title,
                i.issue_date.strftime("%Y-%m-%d"),
                i.due_date.strftime("%Y-%m-%d"),
                "Overdue" if i.is_overdue else "Issued",
                i.current_overdue_days,
            ]
            for i in rows
        ]
        return "Currently Issued Books Report", headers, records, rows

    if report_type == "returned_books":
        rows = ReturnRecord.query.order_by(ReturnRecord.return_date.desc(), ReturnRecord.id.desc()).all()
        headers = [
            "Issue Ref",
            "Student ID",
            "Student Name",
            "Book Title",
            "Issue Date",
            "Due Date",
            "Return Date",
            "Late Days",
            "Fine (INR)",
        ]
        records = [
            [
                r.issue.issue_code,
                r.issue.student.student_id,
                r.issue.student.full_name,
                r.issue.book.title,
                r.issue.issue_date.strftime("%Y-%m-%d"),
                r.issue.due_date.strftime("%Y-%m-%d"),
                r.return_date.strftime("%Y-%m-%d"),
                r.late_days,
                f"{r.fine_amount:.2f}",
            ]
            for r in rows
        ]
        return "Returned Books History Report", headers, records, rows

    if report_type == "overdue_books":
        rows = (
            Issue.query.filter(Issue.status == "issued", Issue.due_date < today)
            .order_by(Issue.due_date.asc())
            .all()
        )
        headers = [
            "Issue Ref",
            "Student ID",
            "Student Name",
            "Phone",
            "Book Title",
            "Due Date",
            "Overdue Days",
            "Accrued Fine (INR)",
        ]
        records = [
            [
                i.issue_code,
                i.student.student_id,
                i.student.full_name,
                i.student.phone,
                i.book.title,
                i.due_date.strftime("%Y-%m-%d"),
                i.current_overdue_days,
                f"{i.estimated_fine(settings.fine_per_day):.2f}",
            ]
            for i in rows
        ]
        return "Overdue Books Alert Report", headers, records, rows

    # fine_collection
    rows = (
        ReturnRecord.query.filter(ReturnRecord.fine_amount > 0)
        .order_by(ReturnRecord.return_date.desc())
        .all()
    )
    headers = [
        "Issue Ref",
        "Student ID",
        "Student Name",
        "Book Title",
        "Return Date",
        "Late Days",
        "Rate/Day (INR)",
        "Fine Collected (INR)",
        "Status",
    ]
    records = [
        [
            r.issue.issue_code,
            r.issue.student.student_id,
            r.issue.student.full_name,
            r.issue.book.title,
            r.return_date.strftime("%Y-%m-%d"),
            r.late_days,
            f"{r.fine_rate:.2f}",
            f"{r.fine_amount:.2f}",
            "Paid" if r.fine_paid else "Pending",
        ]
        for r in rows
    ]
    return "Fine Collection Report", headers, records, rows


@reports_bp.route("/reports")
@login_required
def index():
    report_type = request.args.get("type", "all_books", type=str)
    valid_types = {
        "all_books",
        "issued_books",
        "returned_books",
        "overdue_books",
        "fine_collection",
    }
    if report_type not in valid_types:
        report_type = "all_books"

    title, headers, records, raw_rows = _build_report_data(report_type)
    settings = Settings.get_settings()

    total_collected_fine = (
        db.session.query(func.coalesce(func.sum(ReturnRecord.fine_amount), 0.0)).scalar() or 0.0
    )
    overdue_active = Issue.query.filter(Issue.status == "issued", Issue.due_date < date.today()).all()
    pending_overdue_fine = sum(i.estimated_fine(settings.fine_per_day) for i in overdue_active)

    summary = {
        "all_books_count": Book.query.count(),
        "issued_count": Issue.query.filter_by(status="issued").count(),
        "returned_count": ReturnRecord.query.count(),
        "overdue_count": len(overdue_active),
        "total_collected_fine": round(float(total_collected_fine), 2),
        "pending_overdue_fine": round(float(pending_overdue_fine), 2),
    }

    return render_template(
        "reports.html",
        report_type=report_type,
        report_title=title,
        headers=headers,
        records=records,
        raw_rows=raw_rows,
        summary=summary,
    )


@reports_bp.route("/reports/export/<report_type>")
@login_required
def export_csv(report_type: str):
    valid_types = {
        "all_books",
        "issued_books",
        "returned_books",
        "overdue_books",
        "fine_collection",
    }
    if report_type not in valid_types:
        report_type = "all_books"

    _, headers, records, _ = _build_report_data(report_type)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(headers)
    writer.writerows(records)
    csv_content = "\ufeff" + output.getvalue()

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{report_type}_{timestamp}.csv"

    exports_dir = current_app.config["EXPORTS_DIR"]
    os.makedirs(exports_dir, exist_ok=True)
    export_path = os.path.join(exports_dir, filename)
    with open(export_path, "w", encoding="utf-8", newline="") as f:
        f.write(csv_content)

    return Response(
        csv_content,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@reports_bp.route("/search")
@login_required
def global_search():
    q = request.args.get("q", "", type=str).strip()
    search_by = request.args.get("by", "all", type=str).strip()

    books = []
    students = []

    if q:
        pattern = f"%{q}%"
        if search_by == "title":
            books = Book.query.filter(Book.title.ilike(pattern)).order_by(Book.title.asc()).all()
        elif search_by == "author":
            books = Book.query.filter(Book.author.ilike(pattern)).order_by(Book.title.asc()).all()
        elif search_by == "isbn":
            books = Book.query.filter(Book.isbn.ilike(pattern)).order_by(Book.title.asc()).all()
        elif search_by == "student_name":
            students = Student.query.filter(Student.full_name.ilike(pattern)).order_by(Student.full_name.asc()).all()
        elif search_by == "student_id":
            students = Student.query.filter(Student.student_id.ilike(pattern)).order_by(Student.student_id.asc()).all()
        else:
            books = (
                Book.query.filter(
                    or_(
                        Book.title.ilike(pattern),
                        Book.author.ilike(pattern),
                        Book.isbn.ilike(pattern),
                        Book.book_code.ilike(pattern),
                    )
                )
                .order_by(Book.title.asc())
                .all()
            )
            students = (
                Student.query.filter(
                    or_(
                        Student.full_name.ilike(pattern),
                        Student.student_id.ilike(pattern),
                        Student.email.ilike(pattern),
                    )
                )
                .order_by(Student.full_name.asc())
                .all()
            )

    return render_template(
        "search.html",
        q=q,
        search_by=search_by,
        books=books,
        students=students,
    )
