"""Login and current-user endpoints."""

from flask import Blueprint, g, jsonify, request
from flask.typing import ResponseReturnValue

from backend.database import get_session
from backend.guards import require_roles
from backend.services import auth as auth_service

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


# Logs in and returns a JWT plus the user's email and role.
@auth_bp.post("/login")
def login() -> ResponseReturnValue:
    token, user = auth_service.login(get_session(), request.get_json(silent=True))
    return jsonify({"access_token": token, "token_type": "bearer",
                    "user": {"email": user.email, "role": user.role}})


# Returns who is logged in.
@auth_bp.get("/me")
@require_roles("owner", "staff")
def me() -> ResponseReturnValue:
    return jsonify({"email": g.current_user.email, "role": g.current_user.role})
