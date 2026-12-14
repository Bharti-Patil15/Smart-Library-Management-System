import os
from datetime import date
from flask import Flask, flash, redirect, render_template, request, url_for
from flask_login import LoginManager, current_user
from flask_wtf.csrf import CSRFError, CSRFProtect
from config import Config
from models import Admin, Book, Issue, Notification, Settings, db
from routes import register_blueprints
from seed import seed_database

login_manager = LoginManager()
csrf = CSRFProtect()


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["EXPORTS_DIR"], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please sign in with your administrator credentials."
    login_manager.login_message_category = "warning"

    @login_manager.user_loader
    def load_user(user_id: str):
        return db.session.get(Admin, int(user_id))

    register_blueprints(app)

    @app.before_request
    def enforce_first_login_password_change():
        if not current_user.is_authenticated:
            return None
        if current_user.must_change_password:
            allowed_endpoints = {
                "auth.change_password",
                "auth.logout",
                "static",
            }
            if request.endpoint and request.endpoint not in allowed_endpoints:
                flash(
                    "Security requirement: Please update the default password before accessing library modules.",
                    "warning",
                )
                return redirect(url_for("auth.change_password"))
        return None

    @app.context_processor
    def inject_global_context():
        if not current_user.is_authenticated:
            return {}
        settings = Settings.get_settings()
        today = date.today()
        overdue_count = Issue.query.filter(Issue.status == "issued", Issue.due_date < today).count()
        low_stock_count = Book.query.filter(Book.available_quantity <= settings.low_stock_threshold).count()
        unread_notifications = Notification.query.filter_by(is_read=False).order_by(
            Notification.created_at.desc()
        ).limit(5).all()
        unread_count = Notification.query.filter_by(is_read=False).count()
        return {
            "lib_settings": settings,
            "nav_overdue_count": overdue_count,
            "nav_low_stock_count": low_stock_count,
            "nav_unread_notifications": unread_notifications,
            "nav_unread_count": unread_count,
        }

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        flash(f"Form session expired ({error.description}). Please try again.", "warning")
        return redirect(request.referrer or url_for("auth.login"))

    @app.errorhandler(404)
    def page_not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(_error):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    with app.app_context():
        db.create_all()
        seed_database()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
