from datetime import datetime
import logging
import os
import time
from flask import jsonify, request, send_from_directory
from werkzeug.utils import secure_filename
import config


def get_frontend_root() -> str | None:
    """Return directory containing built frontend index.html, preferring STATIC_ROOT."""
    for candidate in (config.STATIC_ROOT, config.FRONTEND_DIST_DIR):
        if candidate and os.path.isfile(os.path.join(candidate, "index.html")):
            return candidate
    return None


def wants_html() -> bool:
    """Return True when the client is a browser requesting an HTML page rather than an API call."""
    if request.path.startswith("/api/"):
        return False
    accept = request.headers.get("Accept", "")
    if "text/html" not in accept:
        return False
    return (
        request.accept_mimetypes["text/html"] > request.accept_mimetypes["application/json"]
        or "application/json" not in accept
    )


def serve_frontend_index():
    """Serve the built React SPA index.html if available."""
    frontend_root = get_frontend_root()
    if not frontend_root:
        return None
    return send_from_directory(frontend_root, "index.html")


def save_uploaded_image(file_storage, folder: str, prefix: str) -> str:
    """Safely save an uploaded image with a cache-busting timestamp and preserved extension."""
    original = file_storage.filename or ""
    if "." in original:
        raw_stem, ext = original.rsplit(".", 1)
        ext = ext.lower()
    else:
        raw_stem, ext = original, "png"
    safe_stem = (secure_filename(raw_stem) or "image")[:120]
    filename = f"{prefix}_{int(time.time())}_{safe_stem}.{ext}"
    os.makedirs(folder, exist_ok=True)
    file_storage.save(os.path.join(folder, filename))
    return filename


def parse_mysql_datetime(value) -> str | None:
    """Normalize ISO / HTML datetime-local strings into 'YYYY-MM-DD HH:MM:SS' for MySQL 8.0."""
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1]
    try:
        dt = datetime.fromisoformat(cleaned)
        if dt.tzinfo is not None:
            dt = dt.replace(tzinfo=None)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None


def server_error(logger: logging.Logger, message: str, exc: Exception, status_code: int = 500):
    """Log full traceback server-side while hiding internal details in production."""
    logger.exception("%s: %s", message, exc)
    detail = str(exc) if config.DEBUG else message
    return jsonify({"error": detail}), status_code
