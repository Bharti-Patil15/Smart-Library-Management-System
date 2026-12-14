from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import login_required
from forms import SettingsForm
from models import Settings, db
from routes import create_notification

settings_bp = Blueprint("settings", __name__)


@settings_bp.route("/settings", methods=["GET", "POST"])
@login_required
def index():
    settings = Settings.get_settings()
    form = SettingsForm(obj=settings)

    if form.validate_on_submit():
        settings.library_name = form.library_name.data.strip()
        settings.college_name = form.college_name.data.strip()
        settings.fine_per_day = round(float(form.fine_per_day.data), 2)
        settings.default_loan_days = int(form.default_loan_days.data)
        settings.low_stock_threshold = int(form.low_stock_threshold.data)
        settings.max_books_per_student = int(form.max_books_per_student.data)

        create_notification(
            "Library Settings Updated",
            f"Fine rate set to ₹{settings.fine_per_day:.2f}/day and loan period to {settings.default_loan_days} days.",
            category="system",
            level="info",
        )
        db.session.commit()
        flash("Library configuration saved successfully.", "success")
        return redirect(url_for("settings.index"))

    return render_template("settings.html", form=form, settings=settings)
