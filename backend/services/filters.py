"""Sales filters (text, dates, categories) shared by the list, count and Excel export."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date

from typing import Any

from sqlalchemy import ColumnElement, Select, or_, select

from backend.models import Customer, Product, Sale, SaleItem
from backend.services.validation import parse_date


@dataclass(frozen=True)
class SalesFilters:
    """What the user typed into the filter bar."""

    text: str = ""
    date_from: date | None = None
    date_to: date | None = None
    categories: list[str] = field(default_factory=list)


# Builds filters from query-string arguments (category may be "A,B").
def parse_filters(args: Mapping[str, str]) -> SalesFilters:
    date_from, date_to = args.get("date_from", "").strip(), args.get("date_to", "").strip()
    return SalesFilters(
        text=args.get("q", "").strip(),
        date_from=parse_date(date_from, "date_from") if date_from else None,
        date_to=parse_date(date_to, "date_to") if date_to else None,
        categories=[c.strip() for c in args.get("category", "").split(",") if c.strip()],
    )


# Turns the filters into SQL conditions (all are ANDed together).
def build_conditions(filters: SalesFilters) -> list[ColumnElement[bool]]:
    conditions: list[ColumnElement[bool]] = []
    if filters.text:
        conditions.append(or_(
            Customer.full_name.contains(filters.text, autoescape=True),
            Product.product_name.contains(filters.text, autoescape=True),
        ))
    if filters.date_from:
        conditions.append(Sale.sale_date >= filters.date_from)
    if filters.date_to:
        conditions.append(Sale.sale_date <= filters.date_to)
    if filters.categories:
        conditions.append(Product.category.in_(filters.categories))
    return conditions


# Builds SELECT <columns> over sale items joined to sale, customer and product, with the
# filters applied. The list, count, KPIs, charts and export all start from this one query.
def filtered_sale_items(filters: SalesFilters, *columns: Any) -> Select[Any]:
    query = (
        select(*columns).select_from(SaleItem)
        .join(Sale, Sale.sale_id == SaleItem.sale_id)
        .join(Customer, Customer.customer_id == Sale.customer_id)
        .join(Product, Product.product_id == SaleItem.product_id)
    )
    return query.where(*build_conditions(filters))
