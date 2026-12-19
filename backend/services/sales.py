"""Sales list (filters + pagination), recording a sale, deleting a sale row."""

from collections.abc import Mapping
from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from backend.errors import NotFoundError, ValidationFailedError
from backend.models import LINE_REVENUE, Customer, Product, Sale, SaleItem
from backend.services.filters import SalesFilters, filtered_sale_items
from backend.services.validation import (
    decimal_field, int_field, json_object, parse_date, text_field,
)

MAX_PAGE_SIZE = 100
NEWEST_FIRST = (Sale.sale_date.desc(), Sale.sale_id.desc(), SaleItem.sale_item_id.desc())
SALE_COLUMNS = (
    SaleItem.sale_item_id, Sale.sale_id, Sale.sale_date, Customer.full_name.label("customer"),
    Product.product_name.label("product"), Product.category, SaleItem.quantity, SaleItem.unit_price,
    SaleItem.discount_rate, func.round(LINE_REVENUE, 2).label("revenue"), Sale.payment_method,
)


# Converts a result row into a JSON-friendly dict (dates as text, Decimal as float).
def _row_to_dict(row: Any) -> dict[str, Any]:
    data = dict(row._mapping)
    data["sale_date"] = data["sale_date"].isoformat()
    for key in ("unit_price", "discount_rate", "revenue"):
        data[key] = float(data[key])
    return data


# Returns every matching row, newest first (used by the Excel export).
def list_all_sales(session: Session, filters: SalesFilters) -> list[dict[str, Any]]:
    query = filtered_sale_items(filters, *SALE_COLUMNS).order_by(*NEWEST_FIRST)
    return [_row_to_dict(row) for row in session.execute(query)]


# Returns one page of rows plus the total count of matching rows.
def list_sales(session: Session, filters: SalesFilters, page: int, page_size: int) -> dict[str, Any]:
    total = session.scalar(filtered_sale_items(filters, func.count())) or 0
    query = filtered_sale_items(filters, *SALE_COLUMNS).order_by(*NEWEST_FIRST)
    rows = session.execute(query.limit(page_size).offset((page - 1) * page_size))
    return {
        "items": [_row_to_dict(row) for row in rows], "total": total, "page": page,
        "page_size": page_size, "pages": -(-total // page_size),
    }


# Reads page and page_size from the query string (not a number -> 400, out of range -> 422).
def parse_paging(args: Mapping[str, str]) -> tuple[int, int]:
    page = int_field({"page": args.get("page", "1")}, "page")
    size = int_field({"page_size": args.get("page_size", "20")}, "page_size")
    if page < 1:
        raise ValidationFailedError("page must be at least 1.")
    if not 1 <= size <= MAX_PAGE_SIZE:
        raise ValidationFailedError(f"page_size must be between 1 and {MAX_PAGE_SIZE}.")
    return page, size


# Checks the sale form fields and returns them as clean values.
def _validated_sale_fields(body: object) -> dict[str, Any]:
    data = json_object(body)
    quantity, discount = int_field(data, "quantity"), decimal_field(data, "discount_rate", Decimal(0))
    if quantity < 1:
        raise ValidationFailedError("Quantity must be at least 1.")
    if not Decimal(0) <= discount <= Decimal(1):
        raise ValidationFailedError("Discount must be between 0 and 1.")
    sold_on = parse_date(data["sale_date"], "sale_date") if data.get("sale_date") else date.today()
    payment = text_field(data, "payment_method", 30) if data.get("payment_method") else "Cash"
    return {
        "customer_id": int_field(data, "customer_id"), "product_id": int_field(data, "product_id"),
        "quantity": quantity, "discount": discount, "sale_date": sold_on, "payment": payment,
    }


# Records a sale (header + one line) in one transaction; the price comes from the product.
def create_sale(session: Session, body: object) -> int:
    fields = _validated_sale_fields(body)
    product = session.get(Product, fields["product_id"])
    if product is None:
        raise NotFoundError("Product not found.")
    if session.get(Customer, fields["customer_id"]) is None:
        raise NotFoundError("Customer not found.")
    sale = Sale(customer_id=fields["customer_id"], sale_date=fields["sale_date"],
                payment_method=fields["payment"])
    session.add(sale)
    session.flush()
    session.add(SaleItem(sale_id=sale.sale_id, product_id=product.product_id,
                         quantity=fields["quantity"], unit_price=product.unit_price,
                         discount_rate=fields["discount"]))
    session.commit()
    return sale.sale_id


# Deletes one sale line, and the sale header too when it was the last line.
def delete_sale_item(session: Session, sale_item_id: int) -> None:
    item = session.get(SaleItem, sale_item_id)
    if item is None:
        raise NotFoundError("Sale row not found.")
    sale_id = item.sale_id
    session.execute(delete(SaleItem).where(SaleItem.sale_item_id == sale_item_id))
    left = session.scalar(select(func.count()).where(SaleItem.sale_id == sale_id))
    if left == 0:
        session.execute(delete(Sale).where(Sale.sale_id == sale_id))
    session.commit()
