from datetime import date, timedelta
from flask import Blueprint, jsonify, redirect, render_template, url_for
from flask_login import login_required
from sqlalchemy import func
from models import Book, Issue, Notification, ReturnRecord, Settings, Student, db

dashboard_bp = Blueprint("dashboard", __name__)


def _build_monthly_issue_series(months: int = 6) -> tuple[list[str], list[int], list[int]]:
    """Compute monthly issue and return counts for the last N months from SQLite."""
    today = date.today()
    labels = []
    issue_counts = []
    return_counts = []

    # Build month buckets chronologically
    year = today.year
    month = today.month
    buckets = []
    for _ in range(months):
        buckets.append((year, month))
        month -= 1
        if month == 0:
            month = 12
            year -= 1
    buckets.reverse()

    for y, m in buckets:
        start_dt = date(y, m, 1)
        if m == 12:
            end_dt = date(y + 1, 1, 1)
        else:
            end_dt = date(y, m + 1, 1)

        labels.append(start_dt.strftime("%b %Y"))
        iss_cnt = Issue.query.filter(
            Issue.issue_date >= start_dt,
            Issue.issue_date < end_dt,
        ).count()
        ret_cnt = ReturnRecord.query.filter(
            ReturnRecord.return_date >= start_dt,
            ReturnRecord.return_date < end_dt,
        ).count()
        issue_counts.append(iss_cnt)
        return_counts.append(ret_cnt)

    return labels, issue_counts, return_counts


@dashboard_bp.route("/")
@dashboard_bp.route("/dashboard")
@login_required
def index():
    settings = Settings.get_settings()
    today = date.today()

    total_books = db.session.query(func.coalesce(func.sum(Book.total_quantity), 0)).scalar() or 0
    unique_titles = Book.query.count()
    available_books = db.session.query(func.coalesce(func.sum(Book.available_quantity), 0)).scalar() or 0
    total_students = Student.query.count()
    issued_books = Issue.query.filter_by(status="issued").count()
    overdue_issues = (
        Issue.query.filter(Issue.status == "issued", Issue.due_date < today)
        .order_by(Issue.due_date.asc())
        .all()
    )
    overdue_count = len(overdue_issues)

    collected_fine = db.session.query(func.coalesce(func.sum(ReturnRecord.fine_amount), 0.0)).scalar() or 0.0
    pending_fine = sum(item.estimated_fine(settings.fine_per_day) for item in overdue_issues)
    total_fine = round(float(collected_fine) + float(pending_fine), 2)

    low_stock_books = (
        Book.query.filter(Book.available_quantity <= settings.low_stock_threshold)
        .order_by(Book.available_quantity.asc(), Book.title.asc())
        .limit(6)
        .all()
    )

    recent_issues = Issue.query.order_by(Issue.created_at.desc(), Issue.id.desc()).limit(6).all()
    recent_activities = Notification.query.order_by(Notification.created_at.desc(), Notification.id.desc()).limit(8).all()

    monthly_labels, monthly_issues, monthly_returns = _build_monthly_issue_series(6)

    top_books_rows = (
        db.session.query(Book.title, func.count(Issue.id).label("borrow_count"))
        .join(Issue, Issue.book_id == Book.id)
        .group_by(Book.id, Book.title)
        .order_by(func.count(Issue.id).desc())
        .limit(5)
        .all()
    )
    top_book_labels = [row.title if len(row.title) <= 24 else f"{row.title[:21]}..." for row in top_books_rows]
    top_book_counts = [int(row.borrow_count) for row in top_books_rows]

    return render_template(
        "dashboard.html",
        stats={
            "total_books": int(total_books),
            "unique_titles": unique_titles,
            "available_books": int(available_books),
            "total_students": total_students,
            "issued_books": issued_books,
            "overdue_books": overdue_count,
            "total_fine": total_fine,
            "collected_fine": round(float(collected_fine), 2),
            "pending_fine": round(float(pending_fine), 2),
        },
        overdue_issues=overdue_issues[:6],
        low_stock_books=low_stock_books,
        recent_issues=recent_issues,
        recent_activities=recent_activities,
        chart_data={
            "monthly_labels": monthly_labels,
            "monthly_issues": monthly_issues,
            "monthly_returns": monthly_returns,
            "top_book_labels": top_book_labels,
            "top_book_counts": top_book_counts,
        },
    )


@dashboard_bp.route("/api/dashboard-charts")
@login_required
def chart_api():
    monthly_labels, monthly_issues, monthly_returns = _build_monthly_issue_series(6)
    top_books_rows = (
        db.session.query(Book.title, func.count(Issue.id).label("borrow_count"))
        .join(Issue, Issue.book_id == Book.id)
        .group_by(Book.id, Book.title)
        .order_by(func.count(Issue.id).desc())
        .limit(5)
        .all()
    )
    return jsonify(
        {
            "monthly": {
                "labels": monthly_labels,
                "issues": monthly_issues,
                "returns": monthly_returns,
            },
            "top_books": {
                "labels": [r.title for r in top_books_rows],
                "counts": [int(r.borrow_count) for r in top_books_rows],
            },
        }
    )


@dashboard_bp.route("/notifications/mark-read", methods=["POST"])
@login_required
def mark_notifications_read():
    Notification.query.filter_by(is_read=False).update({"is_read": True})
    db.session.commit()
    return redirect(url_for("dashboard.index"))
