"""Revenue reports and the Excel export. Owners only (staff get 403)."""

from flask import Blueprint, jsonify, request, send_file
from flask.typing import ResponseReturnValue

from backend.database import get_session
from backend.guards import require_roles
from backend.services import reports as report_service
from backend.services.export import build_sales_workbook
from backend.services.filters import parse_filters
from backend.services.sales import list_all_sales

reports_bp = Blueprint("reports", __name__, url_prefix="/api")
XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


# Returns the four KPI numbers.
@reports_bp.get("/stats")
@require_roles("owner")
def stats() -> ResponseReturnValue:
    return jsonify(report_service.get_stats(get_session()))


# Returns revenue per month for the line/bar chart.
@reports_bp.get("/charts/monthly-revenue")
@require_roles("owner")
def monthly_revenue() -> ResponseReturnValue:
    return jsonify(report_service.monthly_revenue(get_session()))


# Returns revenue per category.
@reports_bp.get("/charts/category-sales")
@require_roles("owner")
def category_sales() -> ResponseReturnValue:
    return jsonify(report_service.category_revenue(get_session()))


# Returns the top products by revenue (?limit=5).
@reports_bp.get("/charts/top-products")
@require_roles("owner")
def top_products() -> ResponseReturnValue:
    return jsonify(report_service.top_products(get_session(), request.args.get("limit", "5")))


# Downloads the filtered sales as .xlsx with a Total row.
@reports_bp.get("/export/excel")
@require_roles("owner")
def export_excel() -> ResponseReturnValue:
    rows = list_all_sales(get_session(), parse_filters(request.args))
    return send_file(build_sales_workbook(rows), as_attachment=True,
                     download_name="sales_export.xlsx", mimetype=XLSX_TYPE)
