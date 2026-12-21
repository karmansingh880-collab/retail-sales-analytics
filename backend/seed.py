"""Loads database/sample_data.sql (15 customers, 15 products, 37 orders) and the demo accounts."""

import re
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models import Customer, Product, Sale, SaleItem, User
from backend.services.auth import create_user

# Demo logins for trying the app. Weak on purpose: never use them on a real server.
DEMO_ACCOUNTS = (
    ("owner@demo.com", "owner123", "owner"),
    ("staff@demo.com", "staff123", "staff"),
)
SAMPLE_SQL = Path(__file__).resolve().parent.parent / "database" / "sample_data.sql"


# Splits the SQL file into statements, dropping comments and the USE line.
def _statements(sql_text: str) -> list[str]:
    without_comments = re.sub(r"^\s*--.*$", "", sql_text, flags=re.MULTILINE)
    parts = [part.strip() for part in without_comments.split(";")]
    return [part for part in parts if part and not part.upper().startswith("USE ")]


# Replaces the sales data with the sample data (users are left alone).
# With keep_existing=True the DELETE statements are skipped, so nothing can be erased.
def load_sample_data(session: Session, keep_existing: bool = False) -> int:
    statements = _statements(SAMPLE_SQL.read_text(encoding="utf-8"))
    if keep_existing:
        statements = [s for s in statements if not s.upper().startswith("DELETE ")]
    connection = session.connection()
    for statement in statements:
        connection.exec_driver_sql(statement)
    session.commit()
    return len(statements)


# Returns {table name: row count} for every table that already holds rows.
def tables_with_data(session: Session) -> dict[str, int]:
    found = {}
    for model in (User, Customer, Product, Sale, SaleItem):
        count = session.scalar(select(func.count()).select_from(model))
        if count:
            found[model.__tablename__] = count
    return found


# Creates the demo owner and staff accounts that do not exist yet; returns their emails.
def create_demo_users(session: Session) -> list[str]:
    created = []
    for email, password, role in DEMO_ACCOUNTS:
        if session.scalar(select(User.id).where(User.email == email)) is None:
            create_user(session, email, password, role)
            created.append(email)
    return created
