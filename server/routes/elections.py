from datetime import datetime
import logging
from flask import Blueprint, request, jsonify
import config
from db_connections import get_db_cursor
from middleware import roles_required
from utils import parse_mysql_datetime, serve_frontend_index, server_error, wants_html

logger = logging.getLogger(__name__)
elections_bp = Blueprint("elections", __name__)


def _serialize_election(row: dict) -> dict:
    now = datetime.now()
    status = "ongoing"
    if not row["is_active"]:
        status = "inactive"
    elif row["start_date"] and now < row["start_date"]:
        status = "upcoming"
    elif row["end_date"] and now > row["end_date"]:
        status = "ended"

    return {
        "id": row["id"],
        "title": row["title"],
        "description": row["description"] or "",
        "address_id": row["address_id"],
        "start_date": row["start_date"].isoformat() if row["start_date"] else None,
        "end_date": row["end_date"].isoformat() if row["end_date"] else None,
        "is_active": bool(row["is_active"]),
        "status": status,
        "candidate_count": row["candidate_count"],
        "vote_count": row["vote_count"],
        "address": {
            "id": row["address_id"],
            "division": row["division"],
            "district": row["district"],
            "city": row["city"],
            "village": row["village"],
            "other": row["other_address_details"],
        },
    }


# ------------------ Get All Elections ------------------
@elections_bp.route("/elections", methods=["GET"])
def get_elections():
    # Allow direct browser page loads on /elections to receive the React SPA shell
    if config.SERVE_FRONTEND and not request.path.startswith("/api/") and wants_html():
        spa_response = serve_frontend_index()
        if spa_response is not None:
            return spa_response

    try:
        with get_db_cursor(dictionary=True) as (conn, cursor):
            cursor.execute(
                """
                SELECT e.id, e.title, e.description, e.address_id, e.start_date, e.end_date, e.is_active,
                       a.division, a.district, a.city, a.village, a.other_address_details,
                       (SELECT COUNT(*) FROM candidates c WHERE c.election_id = e.id) AS candidate_count,
                       (SELECT COUNT(*) FROM votes v WHERE v.election_id = e.id) AS vote_count
                FROM elections e
                LEFT JOIN addresses a ON e.address_id = a.id
                ORDER BY e.is_active DESC, e.start_date DESC
                """
            )
            rows = cursor.fetchall()
            return jsonify([_serialize_election(r) for r in rows]), 200
    except Exception as e:
        return server_error(logger, "Failed to retrieve elections", e)


# ------------------ Get Active Election ------------------
@elections_bp.route("/elections/active", methods=["GET"])
def get_active_election():
    try:
        with get_db_cursor(dictionary=True) as (conn, cursor):
            cursor.execute(
                """
                SELECT e.*, a.division, a.district, a.city, a.village, a.other_address_details,
                       (SELECT COUNT(*) FROM candidates c WHERE c.election_id = e.id) AS candidate_count,
                       (SELECT COUNT(*) FROM votes v WHERE v.election_id = e.id) AS vote_count
                FROM elections e
                LEFT JOIN addresses a ON e.address_id = a.id
                WHERE e.is_active = 1
                ORDER BY e.start_date DESC
                LIMIT 1
                """
            )
            row = cursor.fetchone()
            if not row:
                return jsonify({"error": "No active election currently found"}), 404
            return jsonify(_serialize_election(row)), 200
    except Exception as e:
        return server_error(logger, "Failed to retrieve active election", e)


# ------------------ Get Single Election ------------------
@elections_bp.route("/elections/<int:election_id>", methods=["GET"])
def get_election(election_id):
    try:
        with get_db_cursor(dictionary=True) as (conn, cursor):
            cursor.execute(
                """
                SELECT e.*, a.division, a.district, a.city, a.village, a.other_address_details,
                       (SELECT COUNT(*) FROM candidates c WHERE c.election_id = e.id) AS candidate_count,
                       (SELECT COUNT(*) FROM votes v WHERE v.election_id = e.id) AS vote_count
                FROM elections e
                LEFT JOIN addresses a ON e.address_id = a.id
                WHERE e.id = %s
                """,
                (election_id,),
            )
            row = cursor.fetchone()
            if not row:
                return jsonify({"error": "Election not found"}), 404
            return jsonify(_serialize_election(row)), 200
    except Exception as e:
        return server_error(logger, "Failed to retrieve election", e)


# ------------------ Create Election ------------------
@elections_bp.route("/elections", methods=["POST"])
@roles_required("admin", "presiding_officer")
def create_election():
    data = request.get_json() or {}
    title = (data.get("title") or "").strip()
    description = data.get("description", "")
    address_id = data.get("address_id")
    raw_start = data.get("start_date")
    raw_end = data.get("end_date")
    is_active = 1 if data.get("is_active") in (1, True, "1", "true") else 0

    if not all([title, address_id, raw_start, raw_end]):
        return jsonify({"error": "Title, Address, Start Date, and End Date are required."}), 400

    start_date = parse_mysql_datetime(raw_start)
    end_date = parse_mysql_datetime(raw_end)
    if not start_date or not end_date:
        return jsonify({"error": "Invalid start_date or end_date format."}), 400
    if start_date >= end_date:
        return jsonify({"error": "End date must be after start date."}), 400

    try:
        with get_db_cursor(commit=True) as (conn, cursor):
            cursor.execute(
                """
                INSERT INTO elections (title, description, address_id, start_date, end_date, is_active)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (title, description, address_id, start_date, end_date, is_active),
            )
            return jsonify({
                "message": "Election created successfully!",
                "id": cursor.lastrowid,
            }), 201
    except Exception as e:
        return server_error(logger, "Failed to create election", e, status_code=400)


# ------------------ Update Election ------------------
@elections_bp.route("/elections/<int:election_id>", methods=["PUT"])
@roles_required("admin", "presiding_officer")
def update_election(election_id):
    data = request.get_json() or {}
    title = (data.get("title") or "").strip()
    description = data.get("description", "")
    address_id = data.get("address_id")
    raw_start = data.get("start_date")
    raw_end = data.get("end_date")
    is_active = 1 if data.get("is_active") in (1, True, "1", "true") else 0

    if not all([title, address_id, raw_start, raw_end]):
        return jsonify({"error": "Title, Address, Start Date, and End Date are required."}), 400

    start_date = parse_mysql_datetime(raw_start)
    end_date = parse_mysql_datetime(raw_end)
    if not start_date or not end_date:
        return jsonify({"error": "Invalid start_date or end_date format."}), 400
    if start_date >= end_date:
        return jsonify({"error": "End date must be after start date."}), 400

    try:
        with get_db_cursor(commit=True) as (conn, cursor):
            cursor.execute("SELECT id FROM elections WHERE id = %s", (election_id,))
            if not cursor.fetchone():
                return jsonify({"error": "Election not found"}), 404

            cursor.execute(
                """
                UPDATE elections
                SET title = %s, description = %s, address_id = %s, start_date = %s, end_date = %s, is_active = %s
                WHERE id = %s
                """,
                (title, description, address_id, start_date, end_date, is_active, election_id),
            )
            return jsonify({"message": "Election updated successfully!"}), 200
    except Exception as e:
        return server_error(logger, "Failed to update election", e, status_code=400)


# ------------------ Toggle Election Status ------------------
@elections_bp.route("/elections/<int:election_id>/status", methods=["PATCH"])
@roles_required("admin", "presiding_officer")
def toggle_election_status(election_id):
    data = request.get_json() or {}
    is_active = 1 if data.get("is_active") in (1, True, "1", "true") else 0

    try:
        with get_db_cursor(commit=True) as (conn, cursor):
            cursor.execute("SELECT id FROM elections WHERE id = %s", (election_id,))
            if not cursor.fetchone():
                return jsonify({"error": "Election not found"}), 404

            cursor.execute(
                "UPDATE elections SET is_active = %s WHERE id = %s",
                (is_active, election_id),
            )
            status_text = "activated" if is_active else "deactivated"
            return jsonify({"message": f"Election {status_text} successfully!", "is_active": bool(is_active)}), 200
    except Exception as e:
        return server_error(logger, "Failed to update election status", e, status_code=400)


# ------------------ Delete Election ------------------
@elections_bp.route("/elections/<int:election_id>", methods=["DELETE"])
@roles_required("admin")
def delete_election(election_id):
    try:
        with get_db_cursor(commit=True) as (conn, cursor):
            cursor.execute("DELETE FROM votes WHERE election_id = %s", (election_id,))
            cursor.execute("DELETE FROM candidates WHERE election_id = %s", (election_id,))
            cursor.execute("DELETE FROM elections WHERE id = %s", (election_id,))
            if cursor.rowcount == 0:
                return jsonify({"error": "Election not found"}), 404
            return jsonify({"message": "Election and associated records deleted successfully!"}), 200
    except Exception as e:
        return server_error(logger, "Failed to delete election", e, status_code=400)
