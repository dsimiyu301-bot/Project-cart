"""WSGI entry point for production servers.

Examples:
    gunicorn --workers 1 --bind 0.0.0.0:8000 wsgi:app
    waitress-serve --listen=0.0.0.0:8000 wsgi:app
"""

from app import app

if __name__ == "__main__":
    app.run()
