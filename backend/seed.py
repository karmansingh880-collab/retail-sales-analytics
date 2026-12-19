"""Loads database/sample_data.sql (15 customers, 15 products, 37 orders) into the tables."""

import re
from pathlib import Path

from sqlalchemy.orm import Session

SAMPLE_SQL = Path(__file__).resolve().parent.parent / "database" / "sample_data.sql"


# Splits the SQL file into statements, dropping comments and the USE line.
def _statements(sql_text: str) -> list[str]:
    without_comments = re.sub(r"^\s*--.*$", "", sql_text, flags=re.MULTILINE)
    parts = [part.strip() for part in without_comments.split(";")]
    return [part for part in parts if part and not part.upper().startswith("USE ")]


# Replaces the sales data with the sample data (users are left alone).
def load_sample_data(session: Session) -> int:
    statements = _statements(SAMPLE_SQL.read_text(encoding="utf-8"))
    connection = session.connection()
    for statement in statements:
        connection.exec_driver_sql(statement)
    session.commit()
    return len(statements)
