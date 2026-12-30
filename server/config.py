import os
import secrets
import sys
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, ".."))

# Explicitly load server/.env regardless of process working directory (required on PythonAnywhere WSGI)
ENV_PATH = os.path.join(BASE_DIR, ".env")
load_dotenv(ENV_PATH)


def _get_bool(name: str, default: bool = False) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


def _get_list(name: str, default: list[str]) -> list[str]:
    val = os.getenv(name)
    if val is None or not val.strip():
        return list(default)
    return [item.strip() for item in val.split(",") if item.strip()]


def _resolve_path(env_name: str, default_path: str) -> str:
    """Resolve configured path, anchoring relative paths to BASE_DIR for WSGI safety."""
    raw = os.getenv(env_name)
    if raw is None or not raw.strip():
        return os.path.abspath(default_path)
    cleaned = raw.strip()
    if os.path.isabs(cleaned):
        return os.path.abspath(cleaned)
    return os.path.abspath(os.path.join(BASE_DIR, cleaned))


def _normalize_host(host: str) -> str:
    """Normalize host entry for Werkzeug TRUSTED_HOSTS (strips scheme/path/port, maps *. to .)."""
    host = host.strip()
    if "://" in host:
        host = host.split("://", 1)[1]
    host = host.split("/", 1)[0].strip()
    if host.startswith("*."):
        host = host[1:]
    if ":" in host and not host.startswith("["):
        host = host.split(":", 1)[0]
    return host


APP_ENV = os.getenv("APP_ENV", os.getenv("FLASK_ENV", "production")).strip().lower()
DEBUG = _get_bool("DEBUG", _get_bool("FLASK_DEBUG", False))
TESTING = _get_bool("TESTING", False)

_INSECURE_SECRET_KEYS = {
    "",
    "your-jwt-secret-key-change-in-production",
    "evm-super-secure-production-key-2026",
    "change-me",
    "change-me-to-a-strong-random-secret",
    "dev-secret-key",
}

_raw_secret = os.getenv("SECRET_KEY", "").strip()
if _raw_secret:
    SECRET_KEY = _raw_secret
elif DEBUG or TESTING or APP_ENV in ("development", "testing") or "unittest" in sys.modules:
    SECRET_KEY = secrets.token_hex(32)
else:
    SECRET_KEY = ""


# Host & CORS Configuration
_raw_hosts = _get_list("ALLOWED_HOSTS", ["localhost", "127.0.0.1", ".pythonanywhere.com"])
if "*" in _raw_hosts:
    ALLOWED_HOSTS: list[str] | None = None
else:
    ALLOWED_HOSTS = [_normalize_host(h) for h in _raw_hosts if _normalize_host(h)]

BASE_URL = os.getenv("BASE_URL", "http://localhost:5000").rstrip("/")
CLIENT_URL = os.getenv("CLIENT_URL", "http://localhost:5173").rstrip("/")

_default_cors = [CLIENT_URL] if CLIENT_URL else []
if DEBUG and "http://localhost:5173" not in _default_cors:
    _default_cors.append("http://localhost:5173")

_raw_cors = _get_list("CORS_ORIGINS", _default_cors)
CORS_ORIGINS: str | list[str] = "*" if "*" in _raw_cors else _raw_cors

# MySQL Configuration (supports DB_* env vars with legacy HOST/PASSWORD/DB/PORT fallbacks)
DB_HOST = os.getenv("DB_HOST") or os.getenv("HOST") or "localhost"
DB_USER = os.getenv("DB_USER") or "root"
DB_PASSWORD = (
    os.getenv("DB_PASSWORD")
    if os.getenv("DB_PASSWORD") is not None
    else os.getenv("PASSWORD", "")
)
DB_NAME = os.getenv("DB_NAME") or os.getenv("DB") or "voting_db"
DB_PORT = int(os.getenv("DB_PORT") or os.getenv("PORT") or "3306")
DB_USE_PURE = _get_bool("DB_USE_PURE", True)
DB_RAISE_ON_WARNINGS = _get_bool("DB_RAISE_ON_WARNINGS", False)
DB_SSL_DISABLED = _get_bool("DB_SSL_DISABLED", False)
DB_SSL_VERIFY_CERT = _get_bool("DB_SSL_VERIFY_CERT", False)
_raw_ssl_ca = os.getenv("DB_SSL_CA", "").strip()
DB_SSL_CA = _resolve_path("DB_SSL_CA", "") if _raw_ssl_ca else None

# Static and Media Files Configuration
FRONTEND_DIST_DIR = _resolve_path(
    "FRONTEND_DIST_DIR", os.path.join(PROJECT_ROOT, "client", "dist")
)
STATIC_URL = "/" + os.getenv("STATIC_URL", "/static").strip("/")
STATIC_ROOT = _resolve_path("STATIC_ROOT", os.path.join(BASE_DIR, "staticfiles"))
MEDIA_URL = "/" + os.getenv("MEDIA_URL", "/uploads").strip("/")
MEDIA_ROOT = _resolve_path("MEDIA_ROOT", os.path.join(BASE_DIR, "uploads"))

# Upload Directories (backward-compatible aliases)
UPLOAD_FOLDER = MEDIA_ROOT
PROFILE_FOLDER = os.path.join(MEDIA_ROOT, "profile")
SYMBOL_FOLDER = os.path.join(MEDIA_ROOT, "symbols")

SERVE_FRONTEND = _get_bool("SERVE_FRONTEND", True)
USE_PROXY_FIX = _get_bool("USE_PROXY_FIX", True)
MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH_MB", "5")) * 1024 * 1024


def validate_production_config() -> None:
    """Validate mandatory security and database settings for production WSGI startup."""
    if DEBUG:
        raise RuntimeError("DEBUG must be False in production mode.")
    if SECRET_KEY in _INSECURE_SECRET_KEYS or len(SECRET_KEY) < 32:
        raise RuntimeError(
            "Invalid or missing SECRET_KEY. Set a strong random SECRET_KEY (>= 32 chars) in server/.env."
        )
    if not DB_HOST or not DB_USER or not DB_NAME:
        raise RuntimeError(
            "Database configuration (DB_HOST, DB_USER, DB_NAME) must be set in server/.env."
        )


os.makedirs(STATIC_ROOT, exist_ok=True)
os.makedirs(PROFILE_FOLDER, exist_ok=True)
os.makedirs(SYMBOL_FOLDER, exist_ok=True)
