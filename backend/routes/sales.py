"""Sales endpoints. Staff and owners may list and record; only owners delete."""

from flask import Blueprint, jsonify, request
from flask.typing import ResponseReturnValue

from backend.database import get_session
from backend.guards import require_roles
from backend.services import sales as sales_service
from backend.services.filters import parse_filters

sales_bp = Blueprint("sales", __name__, url_prefix="/api")


# Lists sales with text/date/category filters; returns items and the total count.
@sales_bp.get("/sales")
@require_roles("owner", "staff")
def list_sales() -> ResponseReturnValue:
    page, page_size = sales_service.parse_paging(request.args)
    return jsonify(sales_service.list_sales(get_session(), parse_filters(request.args), page, page_size))


# Records a sale (201). The price is taken from the product, not the client.
@sales_bp.post("/sales")
@require_roles("owner", "staff")
def create_sale() -> ResponseReturnValue:
    sale_id = sales_service.create_sale(get_session(), request.get_json(silent=True))
    return jsonify({"message": "Sale created", "sale_id": sale_id}), 201


# Deletes one sale line (owner only).
@sales_bp.delete("/sales/<int:sale_item_id>")
@require_roles("owner")
def delete_sale_row(sale_item_id: int) -> ResponseReturnValue:
    sales_service.delete_sale_item(get_session(), sale_item_id)
    return jsonify({"message": "Sale row deleted", "sale_item_id": sale_item_id})
