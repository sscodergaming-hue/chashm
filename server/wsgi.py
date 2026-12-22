"""WSGI entry point for gunicorn: ``gunicorn server.wsgi:app``."""
from .app import app  # noqa: F401
