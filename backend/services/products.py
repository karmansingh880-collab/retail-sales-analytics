"""Products: list, categories, create, delete."""

from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.errors import ConflictError, NotFoundError, ValidationFailedError
from backend.models import Product
from backend.services.validation import decimal_field, json_object, text_field

MAX_PRICE = Decimal("100000000")


# Returns all products by name.
def list_products(session: Session) -> list[dict[str, Any]]:
    rows = session.scalars(select(Product).order_by(Product.product_name))
    return [{"product_id": p.product_id, "product_name": p.product_name, "category": p.category,
             "unit_price": float(p.unit_price)} for p in rows]


# Returns the distinct categories, sorted.
def list_categories(session: Session) -> list[str]:
    return list(session.scalars(select(Product.category).distinct().order_by(Product.category)))


# Creates a product; the unique name index makes a duplicate a 409 even in a race.
def create_product(session: Session, body: object) -> int:
    data = json_object(body)
    price = decimal_field(data, "unit_price")
    name, category = text_field(data, "product_name", 100), text_field(data, "category", 50)
    if not Decimal(0) < price < MAX_PRICE:
        raise ValidationFailedError("Price must be greater than 0 and below 100000000.")
    product = Product(product_name=name, category=category, unit_price=round(price, 2))
    session.add(product)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise ConflictError("A product with this name already exists.")
    return product.product_id


# Deletes a product; 404 if unknown, 409 if it has sales.
def delete_product(session: Session, product_id: int) -> None:
    product = session.get(Product, product_id)
    if product is None:
        raise NotFoundError("Product not found.")
    try:
        session.delete(product)
        session.commit()
    except IntegrityError:
        session.rollback()
        raise ConflictError("This product has sales, so it cannot be deleted.")
