from models import Notification, db


def create_notification(title: str, message: str, category: str = "system", level: str = "info") -> None:
    """Persist an operational notification to the database."""
    notif = Notification(title=title, message=message, category=category, level=level)
    db.session.add(notif)


def register_blueprints(app) -> None:
    from routes.auth import auth_bp
    from routes.books import books_bp
    from routes.circulation import circulation_bp
    from routes.dashboard import dashboard_bp
    from routes.reports import reports_bp
    from routes.settings import settings_bp
    from routes.students import students_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(books_bp)
    app.register_blueprint(students_bp)
    app.register_blueprint(circulation_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(settings_bp)
