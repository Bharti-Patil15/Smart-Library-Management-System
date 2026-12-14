from datetime import date
from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import login_required
from sqlalchemy import or_
from forms import StudentForm
from models import Issue, Settings, Student, db
from routes import create_notification

students_bp = Blueprint("students", __name__)


def _next_student_code() -> str:
    last = Student.query.order_by(Student.id.desc()).first()
    next_num = 2025001 + (last.id if last else 0)
    candidate = f"MCA{next_num}"
    while Student.query.filter_by(student_id=candidate).first():
        next_num += 1
        candidate = f"MCA{next_num}"
    return candidate


@students_bp.route("/students")
@login_required
def list_students():
    page = request.args.get("page", 1, type=int)
    search = request.args.get("q", "", type=str).strip()
    department = request.args.get("department", "", type=str).strip()

    query = Student.query
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            or_(
                Student.student_id.ilike(pattern),
                Student.full_name.ilike(pattern),
                Student.email.ilike(pattern),
                Student.phone.ilike(pattern),
                Student.course.ilike(pattern),
            )
        )
    if department:
        query = query.filter(Student.department == department)

    pagination = query.order_by(Student.created_at.desc(), Student.id.desc()).paginate(
        page=page,
        per_page=current_app.config["ITEMS_PER_PAGE"],
        error_out=False,
    )
    departments = [
        row[0]
        for row in db.session.query(Student.department).distinct().order_by(Student.department.asc()).all()
    ]

    return render_template(
        "students.html",
        students=pagination.items,
        pagination=pagination,
        departments=departments,
        search=search,
        selected_department=department,
    )


@students_bp.route("/students/add", methods=["GET", "POST"])
@login_required
def add_student():
    form = StudentForm()
    if request.method == "GET":
        if not form.student_id.data:
            form.student_id.data = _next_student_code()
        if not form.registration_date.data:
            form.registration_date.data = date.today()

    if form.validate_on_submit():
        sid = form.student_id.data.strip().upper()
        email = form.email.data.strip().lower()

        if Student.query.filter_by(student_id=sid).first():
            flash(f"Student ID '{sid}' is already registered.", "danger")
        elif Student.query.filter_by(email=email).first():
            flash(f"Email '{email}' is already registered to another student.", "danger")
        else:
            student = Student(
                student_id=sid,
                full_name=form.full_name.data.strip(),
                email=email,
                phone=form.phone.data.strip(),
                department=form.department.data.strip(),
                course=form.course.data.strip(),
                registration_date=form.registration_date.data,
            )
            db.session.add(student)
            create_notification(
                "New Student Registered",
                f"Registered student {student.full_name} ({student.student_id}).",
                category="student",
                level="success",
            )
            db.session.commit()
            flash(f"Student '{student.full_name}' added successfully.", "success")
            return redirect(url_for("students.list_students"))

    return render_template("add_student.html", form=form, is_edit=False)


@students_bp.route("/students/<int:student_id>")
@login_required
def student_detail(student_id: int):
    student = Student.query.get_or_404(student_id)
    settings = Settings.get_settings()
    issues = (
        Issue.query.filter_by(student_id=student.id)
        .order_by(Issue.issue_date.desc(), Issue.id.desc())
        .all()
    )
    active_issues = [i for i in issues if i.status == "issued"]
    returned_issues = [i for i in issues if i.status == "returned"]
    total_paid_fine = sum(
        i.return_record.fine_amount for i in returned_issues if i.return_record
    )
    pending_fine = sum(i.estimated_fine(settings.fine_per_day) for i in active_issues)

    return render_template(
        "student_detail.html",
        student=student,
        issues=issues,
        active_count=len(active_issues),
        returned_count=len(returned_issues),
        total_paid_fine=round(total_paid_fine, 2),
        pending_fine=round(pending_fine, 2),
        fine_per_day=settings.fine_per_day,
    )


@students_bp.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
@login_required
def edit_student(student_id: int):
    student = Student.query.get_or_404(student_id)
    form = StudentForm(obj=student)

    if form.validate_on_submit():
        sid = form.student_id.data.strip().upper()
        email = form.email.data.strip().lower()

        if Student.query.filter(Student.student_id == sid, Student.id != student.id).first():
            flash(f"Student ID '{sid}' belongs to another student.", "danger")
        elif Student.query.filter(Student.email == email, Student.id != student.id).first():
            flash(f"Email '{email}' belongs to another student.", "danger")
        else:
            student.student_id = sid
            student.full_name = form.full_name.data.strip()
            student.email = email
            student.phone = form.phone.data.strip()
            student.department = form.department.data.strip()
            student.course = form.course.data.strip()
            student.registration_date = form.registration_date.data
            db.session.commit()
            flash(f"Student '{student.full_name}' updated successfully.", "success")
            return redirect(url_for("students.student_detail", student_id=student.id))

    return render_template("add_student.html", form=form, student=student, is_edit=True)


@students_bp.route("/students/<int:student_id>/delete", methods=["POST"])
@login_required
def delete_student(student_id: int):
    student = Student.query.get_or_404(student_id)
    if student.issues.filter_by(status="issued").count() > 0:
        flash(
            f"Cannot delete '{student.full_name}' while they still have unreturned books.",
            "danger",
        )
        return redirect(url_for("students.list_students"))

    if student.issues.count() > 0:
        flash(
            f"Cannot delete '{student.full_name}' because they have historical borrowing records.",
            "warning",
        )
        return redirect(url_for("students.list_students"))

    name = student.full_name
    db.session.delete(student)
    create_notification("Student Removed", f"Removed student record for {name}.", category="student", level="warning")
    db.session.commit()
    flash(f"Student '{name}' deleted successfully.", "success")
    return redirect(url_for("students.list_students"))
