from contextlib import contextmanager
import logging
import mysql.connector
from mysql.connector import Error
from flask import g
import config

logger = logging.getLogger(__name__)


def _connect_mysql():
    """Create a new MySQL connection using environment-configured settings."""
    connect_kwargs = {
        "host": config.DB_HOST,
        "user": config.DB_USER,
        "password": config.DB_PASSWORD,
        "database": config.DB_NAME,
        "port": config.DB_PORT,
        "charset": "utf8mb4",
        "collation": "utf8mb4_unicode_ci",
        "autocommit": False,
        "use_pure": config.DB_USE_PURE,
        "raise_on_warnings": config.DB_RAISE_ON_WARNINGS,
        "connection_timeout": 10,
    }
    if config.DB_SSL_DISABLED:
        connect_kwargs["ssl_disabled"] = True
    else:
        if config.DB_SSL_CA:
            connect_kwargs["ssl_ca"] = config.DB_SSL_CA
        if config.DB_SSL_VERIFY_CERT:
            connect_kwargs["ssl_verify_cert"] = True

    return mysql.connector.connect(**connect_kwargs)


def get_db_connection():
    """Return a live MySQL connection attached to Flask's application context (g)."""
    conn = getattr(g, "db_conn", None)
    if conn is not None:
        try:
            conn.ping(reconnect=True, attempts=1, delay=0)
            return conn
        except Error:
            try:
                conn.close()
            except Exception:
                pass
            g.db_conn = None

    try:
        g.db_conn = _connect_mysql()
    except Error:
        logger.exception("Failed to connect to MySQL host=%s db=%s", config.DB_HOST, config.DB_NAME)
        return None
    return g.db_conn


def close_db_connection(exception=None):
    """Teardown handler to safely close database connection at end of request."""
    db_conn = g.pop("db_conn", None)
    if db_conn is not None:
        try:
            if db_conn.is_connected():
                if exception is not None:
                    db_conn.rollback()
                db_conn.close()
        except Exception:
            pass


@contextmanager
def get_db_cursor(dictionary=False, commit=False):
    """
    Context manager that yields a cursor and connection.
    Automatically rolls back on exception, commits on success if commit=True,
    and closes the cursor on exit.
    """
    conn = get_db_connection()
    if conn is None:
        raise ConnectionError("Failed to establish database connection")

    cursor = conn.cursor(dictionary=dictionary)
    try:
        yield conn, cursor
        if commit:
            conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    finally:
        try:
            cursor.close()
        except Exception:
            pass


def init_app(app):
    """Register teardown handler with Flask app."""
    app.teardown_appcontext(close_db_connection)
