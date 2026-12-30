from datetime import date, datetime
import logging
from flask import Blueprint, request, jsonify, send_from_directory, g
from mysql.connector import IntegrityError
from werkzeug.exceptions import NotFound
from werkzeug.security import generate_password_hash
import config
from db_connections import get_db_cursor
from middleware import token_required, roles_required, allowed_file
from utils import save_uploaded_image, server_error

logger = logging.getLogger(__name__)
user_bp = Blueprint("user", __name__)

VALID_ROLES = ("voter", "presiding_officer", "admin", "super_admin")


def format_date(value):
    if isinstance(value, (date, datetime)):
        return value.strftime("%Y-%m-%d")
    return value


def _serialize_user(user: dict) -> dict:
    address_info = None
    if user["address_id"]:
        address_info = {
            "id": user["address_id"],
            "division": user["division"],
            "district": user["district"],
            "city": user["city"],
            "village": user["village"],
            "other_address_details": user["other_address_details"],
        }

    return {
        "id": user["id"],
        "username": user["username"],
        "first_name": user["first_name"] or "",
        "last_name": user["last_name"] or "",
        "email": user["email"] or "",
        "phone": user["phone"] or "",
        "gender": user["gender"] or "Other",
        "birthdate": format_date(user["birthdate"]),
        "nid": user["nid"] or "",
        "role": user["role"],
        "has_voted": bool(user["has_voted"]),
        "address_id": user["address_id"],
        "address": address_info,
        "photo": user["photo"],
        "photo_url": f"/user/uploads/profile/{user['photo']}" if user["photo"] else None,
    }


# ------------------ Serve Uploaded Profile Photos ------------------
@user_bp.route("/uploads/profile/<filename>")
def uploaded_profile_file(filename):
    try:
        return send_from_directory(config.PROFILE_FOLDER, filename)
    except NotFound:
        return jsonify({"error": "Profile image not found"}), 404


# ------------------ Get Current Logged In User ------------------
@user_bp.route("/current-user", methods=["GET"])
@token_required
def current_user():
    user_id = g.user_id
    try:
        with get_db_cursor(dictionary=True) as (conn, cursor):
            cursor.execute(
                """
                SELECT u.id, u.username, u.first_name, u.last_name, u.email, u.phone,
                       u.gender, u.birthdate, u.nid, u.role, u.has_voted, u.address_id, u.photo,
                       a.division, a.district, a.city, a.village, a.other_address_details
                FROM users u
                LEFT JOIN addresses a ON u.address_id = a.id
                WHERE u.id = %s
                """,
                (user_id,),
            )
            user = cursor.fetchone()
            if not user:
                return jsonify({"error": "User not found"}), 404
            return jsonify(_serialize_user(user)), 200
    except Exception as e:
        return server_error(logger, "Failed to retrieve current user", e)


# ------------------ Get All Users (Admin / Presiding Officer) ------------------
@user_bp.route("/all", methods=["GET"])
@roles_required("admin", "presiding_officer")
def get_all_users():
    try:
        with get_db_cursor(dictionary=True) as (conn, cursor):
            cursor.execute(
                """
                SELECT u.id, u.username, u.email, u.first_name, u.last_name, u.phone, u.gender,
                       u.birthdate, u.nid, u.role, u.has_voted, u.date_joined, u.address_id, u.photo,
                       a.division, a.district, a.city, a.village
                FROM users u
                LEFT JOIN addresses a ON u.address_id = a.id
                ORDER BY u.id DESC
                """
            )
            users = cursor.fetchall()

            return jsonify([
                {
                    "id": u["id"],
                    "username": u["username"],
                    "email": u["email"],
                    "first_name": u["first_name"] or "",
                    "last_name": u["last_name"] or "",
                    "phone": u["phone"] or "",
                    "gender": u["gender"] or "Other",
                    "birthdate": format_date(u["birthdate"]),
                    "nid": u["nid"] or "",
                    "role": u["role"],
                    "has_voted": bool(u["has_voted"]),
                    "date_joined": format_date(u["date_joined"]),
                    "address_id": u["address_id"],
                    "address_label": f"{u['division']}, {u['district']}" if u["division"] else "N/A",
                    "photo": u["photo"],
                    "photo_url": f"/user/uploads/profile/{u['photo']}" if u["photo"] else None,
                }
                for u in users
            ]), 200

    except Exception as e:
        return server_error(logger, "Failed to list users", e)


# ------------------ Get Single User ------------------
@user_bp.route("/<int:user_id>", methods=["GET"])
@token_required
def get_user(user_id):
    if g.user_role not in ("admin", "presiding_officer", "super_admin") and g.user_id != user_id:
        return jsonify({"error": "Forbidden"}), 403

    try:
        with get_db_cursor(dictionary=True) as (conn, cursor):
            cursor.execute(
                """
                SELECT u.id, u.username, u.first_name, u.last_name, u.email, u.phone,
                       u.gender, u.birthdate, u.nid, u.role, u.has_voted, u.address_id, u.photo,
                       a.division, a.district, a.city, a.village, a.other_address_details
                FROM users u
                LEFT JOIN addresses a ON u.address_id = a.id
                WHERE u.id = %s
                """,
                (user_id,),
            )
            user = cursor.fetchone()
            if not user:
                return jsonify({"error": "User not found"}), 404
            return jsonify(_serialize_user(user)), 200
    except Exception as e:
        return server_error(logger, "Failed to retrieve user", e)


# ------------------ Edit User Profile ------------------
@user_bp.route("/edit/<int:user_id>", methods=["PUT"])
@token_required
def edit_user(user_id):
    if g.user_role not in ("admin", "super_admin") and g.user_id != user_id:
        return jsonify({"error": "Forbidden"}), 403

    body = request.form.to_dict() if (request.form or request.files) else (request.get_json(silent=True) or {})
    file = request.files.get("photo") if request.files else None

    if file and file.filename and not allowed_file(file.filename):
        return jsonify({"error": "Invalid photo file format"}), 400

    allowed_fields = [
        "first_name", "last_name", "phone", "gender",
        "birthdate", "nid", "address_id", "photo",
    ]
    if g.user_role in ("admin", "super_admin"):
        allowed_fields.extend(["username", "email", "role"])

    try:
        with get_db_cursor(dictionary=True, commit=True) as (conn, cursor):
            cursor.execute("SELECT id, role FROM users WHERE id = %s", (user_id,))
            target = cursor.fetchone()
            if not target:
                return jsonify({"error": "User not found"}), 404

            if "role" in body and body["role"] is not None:
                if body["role"] not in VALID_ROLES:
                    return jsonify({"error": f"Invalid role. Must be one of: {', '.join(VALID_ROLES)}"}), 400
                if (body["role"] == "super_admin" or target["role"] == "super_admin") and g.user_role != "super_admin":
                    return jsonify({"error": "Only a Super Administrator can assign or modify Super Admin privileges."}), 403

            if file and file.filename:
                body["photo"] = save_uploaded_image(file, config.PROFILE_FOLDER, f"user_{user_id}")

            updates = []
            values = []
            for field in allowed_fields:
                if field in body and body[field] is not None:
                    val = body[field]
                    if field in ("address_id", "birthdate", "nid", "phone") and val == "":
                        val = None
                    elif field == "gender" and val:
                        val = str(val).strip().capitalize()
                    updates.append(f"{field} = %s")
                    values.append(val)

            if not updates:
                return jsonify({"error": "No valid fields provided to update"}), 400

            values.append(user_id)
            cursor.execute(
                f"UPDATE users SET {', '.join(updates)} WHERE id = %s",
                tuple(values),
            )

            cursor.execute(
                """
                SELECT u.id, u.username, u.first_name, u.last_name, u.email, u.phone,
                       u.gender, u.birthdate, u.nid, u.role, u.has_voted, u.address_id, u.photo,
                       a.division, a.district, a.city, a.village, a.other_address_details
                FROM users u
                LEFT JOIN addresses a ON u.address_id = a.id
                WHERE u.id = %s
                """,
                (user_id,),
            )
            updated = cursor.fetchone()
            payload = _serialize_user(updated)
            payload["message"] = "Profile updated successfully!"
            return jsonify(payload), 200

    except IntegrityError:
        return jsonify({"error": "Username, email, phone, or NID already exists."}), 409
    except Exception as e:
        return server_error(logger, "Failed to update user profile", e, status_code=400)


# ------------------ Update User Role (Admin / Super Admin Only) ------------------
@user_bp.route("/<int:user_id>/role", methods=["PATCH"])
@roles_required("admin", "super_admin")
def change_user_role(user_id):
    data = request.get_json() or {}
    new_role = data.get("role")

    if new_role not in VALID_ROLES:
        return jsonify({"error": f"Invalid role. Must be one of: {', '.join(VALID_ROLES)}"}), 400

    if (new_role == "super_admin" or user_id == g.user_id) and g.user_role != "super_admin":
        return jsonify({"error": "Only a Super Administrator can assign or modify Super Admin privileges."}), 403

    try:
        with get_db_cursor(commit=True) as (conn, cursor):
            cursor.execute("SELECT role FROM users WHERE id = %s", (user_id,))
            target = cursor.fetchone()
            if not target:
                return jsonify({"error": "User not found"}), 404
            if target[0] == "super_admin" and g.user_role != "super_admin":
                return jsonify({"error": "Only a Super Administrator can modify a Super Admin account."}), 403

            cursor.execute("UPDATE users SET role = %s WHERE id = %s", (new_role, user_id))
            return jsonify({"message": f"User role updated to '{new_role}' successfully!"}), 200
    except Exception as e:
        return server_error(logger, "Failed to update user role", e, status_code=400)


# ------------------ Create Officer / Admin User Directly ------------------
@user_bp.route("/create", methods=["POST"])
@roles_required("admin", "super_admin")
def create_staff_user():
    data = request.get_json() or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    email = (data.get("email") or "").strip()
    first_name = (data.get("first_name") or "").strip()
    last_name = (data.get("last_name") or "").strip()
    phone = (data.get("phone") or "").strip()
    role = data.get("role", "presiding_officer")
    address_id = data.get("address_id")

    if not all([username, password, email, first_name, last_name, phone]):
        return jsonify({"error": "Username, password, email, first name, last name, and phone are required."}), 400

    if role not in VALID_ROLES:
        return jsonify({"error": f"Invalid role. Must be one of: {', '.join(VALID_ROLES)}"}), 400

    if role == "super_admin" and g.user_role != "super_admin":
        return jsonify({"error": "Only a Super Administrator can create a Super Admin account."}), 403

    hashed_password = generate_password_hash(password, method="pbkdf2:sha256")

    try:
        with get_db_cursor(commit=True) as (conn, cursor):
            cursor.execute(
                """
                INSERT INTO users (username, password, email, first_name, last_name, phone, role, date_joined, has_voted, address_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, NOW(), 0, %s)
                """,
                (username, hashed_password, email, first_name, last_name, phone, role, address_id or None),
            )
            return jsonify({"message": f"{role.capitalize()} user created successfully!", "id": cursor.lastrowid}), 201
    except IntegrityError:
        return jsonify({"error": "A user with that username, email, or phone already exists."}), 409
    except Exception as e:
        return server_error(logger, "Failed to create staff user", e, status_code=400)


# ------------------ Delete User ------------------
@user_bp.route("/delete/<int:user_id>", methods=["DELETE"])
@user_bp.route("/<int:user_id>", methods=["DELETE"])
@roles_required("admin")
def delete_user(user_id):
    if user_id == g.user_id:
        return jsonify({"error": "You cannot delete your own account."}), 400

    try:
        with get_db_cursor(commit=True) as (conn, cursor):
            cursor.execute("SELECT role FROM users WHERE id = %s", (user_id,))
            target = cursor.fetchone()
            if not target:
                return jsonify({"error": "User not found"}), 404
            if target[0] == "super_admin" and g.user_role != "super_admin":
                return jsonify({"error": "Only a Super Admin can delete a Super Admin account."}), 403

            # Delete votes cast by this user and votes cast for any candidacies of this user
            cursor.execute("DELETE FROM votes WHERE voter_id = %s", (user_id,))
            cursor.execute(
                "DELETE FROM votes WHERE candidate_id IN (SELECT id FROM candidates WHERE user_id = %s)",
                (user_id,),
            )
            cursor.execute("DELETE FROM candidates WHERE user_id = %s", (user_id,))
            cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
            return jsonify({"message": "User deleted successfully!"}), 200
    except Exception as e:
        return server_error(logger, "Failed to delete user", e, status_code=400)
