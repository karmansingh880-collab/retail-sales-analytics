"""Owner reports. Every number is aggregated in SQL (SUM / COUNT / GROUP BY)."""

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models import LINE_REVENUE, Product, Sale, SaleItem
from backend.services.validation import int_field


# Returns revenue, orders, units and average order value over all sales.
def get_stats(session: Session) -> dict[str, float | int]:
    revenue = func.coalesce(func.sum(LINE_REVENUE), 0)
    orders = func.count(func.distinct(SaleItem.sale_id))
    row = session.execute(select(
        revenue.label("revenue"), orders.label("orders"),
        func.coalesce(func.sum(SaleItem.quantity), 0).label("units"),
        func.coalesce(func.sum(LINE_REVENUE) / func.nullif(orders, 0), 0).label("average"),
    )).one()
    return {"total_revenue": round(float(row.revenue), 2), "total_orders": int(row.orders),
            "total_units": int(row.units), "avg_order_value": round(float(row.average), 2)}


# Turns (label, revenue) rows into the {labels, values} shape Chart.js uses.
def _chart(rows: Any) -> dict[str, list[Any]]:
    pairs = [(label, float(value)) for label, value in rows]
    return {"labels": [p[0] for p in pairs], "values": [p[1] for p in pairs]}


# Revenue per month (GROUP BY the year-month of the sale date), oldest first.
def monthly_revenue(session: Session) -> dict[str, list[Any]]:
    month = func.date_format(Sale.sale_date, "%Y-%m")
    query = (select(month.label("month"), func.round(func.sum(LINE_REVENUE), 2))
             .select_from(SaleItem).join(Sale, Sale.sale_id == SaleItem.sale_id)
             .group_by(month).order_by(month))
    return _chart(session.execute(query))


# Revenue per product category, biggest first.
def category_revenue(session: Session) -> dict[str, list[Any]]:
    total = func.round(func.sum(LINE_REVENUE), 2)
    query = (select(Product.category, total).select_from(SaleItem)
             .join(Product, Product.product_id == SaleItem.product_id)
             .group_by(Product.category).order_by(total.desc()))
    return _chart(session.execute(query))


# Top products by revenue (limit 1-20, default 5); ties are ordered by name.
def top_products(session: Session, limit_text: str = "5") -> dict[str, list[Any]]:
    limit = min(max(int_field({"limit": limit_text}, "limit"), 1), 20)
    total = func.round(func.sum(LINE_REVENUE), 2)
    query = (select(Product.product_name, total).select_from(SaleItem)
             .join(Product, Product.product_id == SaleItem.product_id)
             .group_by(Product.product_id, Product.product_name)
             .order_by(total.desc(), Product.product_name).limit(limit))
    return _chart(session.execute(query))
