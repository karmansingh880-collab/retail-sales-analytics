"""Customers: list, create, delete."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.errors import ConflictError, NotFoundError, ValidationFailedError
from backend.models import Customer
from backend.services.validation import json_object, text_field


# Returns all customers by name.
def list_customers(session: Session) -> list[dict[str, Any]]:
    rows = session.scalars(select(Customer).order_by(Customer.full_name))
    return [{"customer_id": c.customer_id, "full_name": c.full_name, "email": c.email,
             "city": c.city, "state": c.state} for c in rows]


# Validates the form and returns the cleaned fields.
def _validated(body: object) -> dict[str, str]:
    data = json_object(body)
    fields = {"full_name": text_field(data, "full_name", 100), "email": text_field(data, "email", 120),
              "city": text_field(data, "city", 60), "state": text_field(data, "state", 60)}
    if "@" not in fields["email"] or "." not in fields["email"]:
        raise ValidationFailedError("A valid email is required.")
    return fields


# Creates a customer; the unique email index makes a duplicate a 409 even in a race.
def create_customer(session: Session, body: object) -> int:
    customer = Customer(**_validated(body))
    session.add(customer)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise ConflictError("A customer with this email already exists.")
    return customer.customer_id


# Deletes a customer; 404 if unknown, 409 if they have sales.
def delete_customer(session: Session, customer_id: int) -> None:
    customer = session.get(Customer, customer_id)
    if customer is None:
        raise NotFoundError("Customer not found.")
    try:
        session.delete(customer)
        session.commit()
    except IntegrityError:
        session.rollback()
        raise ConflictError("This customer has sales, so it cannot be deleted.")
