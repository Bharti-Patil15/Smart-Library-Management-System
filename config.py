import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Application configuration for Smart Library Management System."""

    SECRET_KEY = os.environ.get("SECRET_KEY") or "smart-library-dev-secret-change-in-prod-2026"
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or (
        f"sqlite:///{os.path.join(BASE_DIR, 'instance', 'library.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = True
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    EXPORTS_DIR = os.path.join(BASE_DIR, "exports")
    ITEMS_PER_PAGE = 10
    DEFAULT_FINE_PER_DAY = 5.0
    DEFAULT_LOAN_DAYS = 14
    LOW_STOCK_THRESHOLD = 2
