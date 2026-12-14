from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import func, or_
from forms import AdminProfileForm, ChangePasswordForm, LoginForm
from models import Admin, db, utc_now
from routes import create_notification

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        if current_user.must_change_password:
            return redirect(url_for("auth.change_password"))
        return redirect(url_for("dashboard.index"))

    form = LoginForm()
    if form.validate_on_submit():
        login_id = form.username.data.strip().lower()
        admin = Admin.query.filter(
            or_(
                func.lower(Admin.username) == login_id,
                func.lower(Admin.email) == login_id,
            )
        ).first()
        if admin and admin.check_password(form.password.data):
            admin.last_login = utc_now()
            db.session.commit()
            login_user(admin, remember=form.remember_me.data)

            if admin.must_change_password:
                flash(
                    "Welcome! For security, please change the default demonstration password on your first login.",
                    "warning",
                )
                return redirect(url_for("auth.change_password"))

            flash(f"Welcome back, {admin.full_name}!", "success")
            next_page = request.args.get("next")
            if next_page and next_page.startswith("/"):
                return redirect(next_page)
            return redirect(url_for("dashboard.index"))

        flash("Invalid username or password. Please try again.", "danger")

    return render_template("login.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been signed out safely.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            flash("Your current password is incorrect.", "danger")
        elif form.current_password.data == form.new_password.data:
            flash("New password must be different from your current password.", "warning")
        else:
            current_user.set_password(form.new_password.data)
            current_user.must_change_password = False
            create_notification(
                "Password Updated",
                f"Administrator {current_user.username} updated their account password.",
                category="system",
                level="success",
            )
            db.session.commit()
            flash("Your password has been updated successfully.", "success")
            return redirect(url_for("dashboard.index"))

    return render_template("change_password.html", form=form)


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    form = AdminProfileForm(obj=current_user)
    if form.validate_on_submit():
        existing_email = Admin.query.filter(
            Admin.email == form.email.data.strip(),
            Admin.id != current_user.id,
        ).first()
        if existing_email:
            flash("Another admin account already uses that email address.", "danger")
        else:
            current_user.full_name = form.full_name.data.strip()
            current_user.email = form.email.data.strip()
            current_user.role = form.role.data.strip()
            db.session.commit()
            flash("Admin profile updated successfully.", "success")
            return redirect(url_for("auth.profile"))

    return render_template("profile.html", form=form)
