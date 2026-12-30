from datetime import datetime, timezone
import logging
import os
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from werkzeug.exceptions import NotFound
from werkzeug.middleware.proxy_fix import ProxyFix
import config
from db_connections import get_db_connection, init_app

# Import Blueprints
from routes.auth import auth_bp
from routes.user import user_bp
from routes.elections import elections_bp
from routes.candidates import candidates_bp
from routes.votes import votes_bp
from routes.address import address_bp
from utils import get_frontend_root, serve_frontend_index, wants_html

if not logging.getLogger().handlers:
    logging.basicConfig(
        level=logging.DEBUG if config.DEBUG else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config["SECRET_KEY"] = config.SECRET_KEY
app.config["DEBUG"] = config.DEBUG
app.config["TESTING"] = config.TESTING
app.config["MAX_CONTENT_LENGTH"] = config.MAX_CONTENT_LENGTH
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = not config.DEBUG and config.BASE_URL.startswith("https://")
app.config["PREFERRED_URL_SCHEME"] = "https" if config.BASE_URL.startswith("https://") else "http"
if config.ALLOWED_HOSTS is not None:
    app.config["TRUSTED_HOSTS"] = config.ALLOWED_HOSTS

if config.USE_PROXY_FIX:
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

# Enable CORS for configured frontend origins
CORS(
    app,
    resources={r"/*": {"origins": config.CORS_ORIGINS}},
    allow_headers=["Content-Type", "Authorization"],
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
)

# Initialize DB connection teardown
init_app(app)

# Register Blueprints at root paths (local dev & legacy compatibility)
app.register_blueprint(auth_bp, url_prefix="/auth")
app.register_blueprint(user_bp, url_prefix="/user")
app.register_blueprint(elections_bp, url_prefix="")
app.register_blueprint(candidates_bp, url_prefix="")
app.register_blueprint(votes_bp, url_prefix="")
app.register_blueprint(address_bp, url_prefix="")

# Also mount all API endpoints under /api for clean same-origin production deployments
app.register_blueprint(auth_bp, url_prefix="/api/auth", name="api_auth")
app.register_blueprint(user_bp, url_prefix="/api/user", name="api_user")
app.register_blueprint(elections_bp, url_prefix="/api", name="api_elections")
app.register_blueprint(candidates_bp, url_prefix="/api", name="api_candidates")
app.register_blueprint(votes_bp, url_prefix="/api", name="api_votes")
app.register_blueprint(address_bp, url_prefix="/api", name="api_address")


@app.after_request
def add_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


def _api_status_payload():
    return {
        "status": "online",
        "system": "Electronic Voting Machine (EVM) Core API",
        "version": "2.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# Health check & API root
@app.route("/", methods=["GET"])
def index():
    if config.SERVE_FRONTEND and wants_html():
        spa_response = serve_frontend_index()
        if spa_response is not None:
            return spa_response
    return jsonify(_api_status_payload()), 200


@app.route("/api", methods=["GET"])
@app.route("/api/", methods=["GET"])
def api_root():
    return jsonify(_api_status_payload()), 200


@app.route("/health", methods=["GET"])
@app.route("/api/health", methods=["GET"])
def health():
    if request.args.get("db") in ("1", "true"):
        conn = get_db_connection()
        if conn is None:
            return jsonify({"status": "unhealthy", "database": "unreachable"}), 503
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            cursor.close()
        except Exception:
            return jsonify({"status": "unhealthy", "database": "error"}), 503
        return jsonify({"status": "healthy", "database": "connected"}), 200
    return jsonify({"status": "healthy"}), 200


# Serve collected static frontend assets (fallback when web server static mapping is not active)
@app.route("/assets/<path:filename>", methods=["GET"])
def serve_frontend_assets(filename):
    frontend_root = get_frontend_root()
    if not frontend_root:
        return jsonify({"error": "Static assets directory not found"}), 404
    try:
        return send_from_directory(os.path.join(frontend_root, "assets"), filename)
    except NotFound:
        return jsonify({"error": "Asset not found"}), 404


@app.route("/images/<path:filename>", methods=["GET"])
def serve_frontend_images(filename):
    frontend_root = get_frontend_root()
    if not frontend_root:
        return jsonify({"error": "Static images directory not found"}), 404
    try:
        return send_from_directory(os.path.join(frontend_root, "images"), filename)
    except NotFound:
        return jsonify({"error": "Image not found"}), 404


@app.route("/vite.svg", methods=["GET"])
def serve_favicon():
    frontend_root = get_frontend_root()
    if not frontend_root:
        return jsonify({"error": "Favicon not found"}), 404
    try:
        return send_from_directory(frontend_root, "vite.svg")
    except NotFound:
        return jsonify({"error": "Favicon not found"}), 404


@app.route("/favicon.ico", methods=["GET"])
def serve_favicon_ico():
    frontend_root = get_frontend_root()
    if frontend_root:
        for icon_name in ("favicon.ico", "vite.svg"):
            if os.path.isfile(os.path.join(frontend_root, icon_name)):
                return send_from_directory(frontend_root, icon_name)
    return "", 204


@app.route(f"{config.STATIC_URL}/<path:filename>", methods=["GET"])
def serve_collected_static(filename):
    try:
        return send_from_directory(config.STATIC_ROOT, filename)
    except NotFound:
        return jsonify({"error": "Static file not found"}), 404


# Error Handlers
@app.errorhandler(400)
def bad_request(e):
    return jsonify({"error": getattr(e, "description", "Bad request")}), 400


@app.errorhandler(415)
def unsupported_media_type(e):
    return jsonify({"error": "Unsupported media type. Expected application/json or multipart/form-data."}), 415


@app.errorhandler(404)
def not_found(e):
    non_spa_prefixes = (
        "/api/",
        "/auth/",
        "/user/",
        "/uploads/",
        "/user/uploads/",
        "/assets/",
        "/images/",
        f"{config.STATIC_URL}/",
        f"{config.MEDIA_URL}/",
    )
    if (
        config.SERVE_FRONTEND
        and request.method == "GET"
        and request.path not in ("/api", "/auth", "/user")
        and not request.path.startswith(non_spa_prefixes)
        and wants_html()
    ):
        spa_response = serve_frontend_index()
        if spa_response is not None:
            return spa_response, 200
    return jsonify({"error": f"Endpoint not found: {request.path}"}), 404


@app.errorhandler(405)
def method_not_allowed(e):
    return jsonify({"error": f"Method {request.method} not allowed on {request.path}"}), 405


@app.errorhandler(413)
def request_entity_too_large(e):
    return jsonify({"error": "Uploaded file exceeds maximum allowed size."}), 413


@app.errorhandler(500)
def internal_error(e):
    logger.exception("Unhandled internal error on %s %s: %s", request.method, request.path, e)
    return jsonify({"error": "Internal server error. Please try again later."}), 500


# Flask CLI commands for static collection & database setup
@app.cli.command("collectstatic")
def collectstatic_command():
    """Collect built frontend assets into STATIC_ROOT."""
    from collectstatic import collect_static
    collect_static()


@app.cli.command("init-db")
def init_db_command():
    """Verify schema and apply safe idempotent upgrades."""
    from migrate_db import run_migration
    run_migration(seed=False)


# ------------------ Run Server ------------------
if __name__ == "__main__":
    if not config.DEBUG:
        config.validate_production_config()
    app.run(
        debug=config.DEBUG,
        host=os.getenv("FLASK_RUN_HOST", "127.0.0.1"),
        port=int(os.getenv("FLASK_RUN_PORT", "5000")),
    )
