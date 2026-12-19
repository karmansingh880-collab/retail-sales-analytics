"""Health check (public)."""

from flask import Blueprint, jsonify
from flask.typing import ResponseReturnValue
from sqlalchemy import func, select

from backend.database import get_session
from backend.models import SaleItem

health_bp = Blueprint("health", __name__, url_prefix="/api")


# Reports whether the database answers (503 if not).
@health_bp.get("/health")
def health() -> ResponseReturnValue:
    try:
        count = get_session().scalar(select(func.count()).select_from(SaleItem))
        return jsonify({"status": "ok", "database": "connected", "sale_items": count})
    except Exception:
        return jsonify({"status": "error", "database": "unavailable"}), 503
