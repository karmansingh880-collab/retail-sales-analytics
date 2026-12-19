"""Small input checks. Wrong type or shape -> 400; a broken field rule -> 422."""

from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from backend.errors import InvalidRequestError, ValidationFailedError


# Returns the JSON body as a dict, or raises 400 if it is missing or not an object.
def json_object(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise InvalidRequestError("Request body must be a JSON object.")
    return data


# Returns a trimmed required string no longer than max_length.
def text_field(data: dict[str, Any], name: str, max_length: int) -> str:
    value = data.get(name)
    if value is not None and not isinstance(value, str):
        raise InvalidRequestError(f"{name} must be text.")
    value = (value or "").strip()
    if not value:
        raise ValidationFailedError(f"{name} is required.")
    if len(value) > max_length:
        raise ValidationFailedError(f"{name} is too long (max {max_length}).")
    return value


# Returns an integer (accepts "3" or 3) or raises 400 if it is not a whole number.
def int_field(data: dict[str, Any], name: str) -> int:
    value = data.get(name)
    if isinstance(value, bool) or value is None:
        raise InvalidRequestError(f"{name} is required and must be a whole number.")
    try:
        return int(value)
    except (TypeError, ValueError):
        raise InvalidRequestError(f"{name} must be a whole number.")


# Returns a Decimal (default used when the field is missing) or raises 400 if not numeric.
def decimal_field(data: dict[str, Any], name: str, default: Decimal | None = None) -> Decimal:
    value = data.get(name, default)
    if isinstance(value, bool) or value is None:
        raise InvalidRequestError(f"{name} is required and must be a number.")
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        raise InvalidRequestError(f"{name} must be a number.")
    if not number.is_finite():
        raise InvalidRequestError(f"{name} must be a number.")
    return number


# Parses an ISO date (YYYY-MM-DD) or raises 400.
def parse_date(value: str, name: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise InvalidRequestError(f"{name} must look like 2026-01-31.")
