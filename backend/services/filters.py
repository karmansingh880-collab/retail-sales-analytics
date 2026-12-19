"""Sales filters (text, dates, categories) shared by the list, count and Excel export."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date

from sqlalchemy import ColumnElement, or_

from backend.models import Customer, Product, Sale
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
