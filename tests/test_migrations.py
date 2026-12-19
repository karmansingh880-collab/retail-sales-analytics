"""Alembic migrations apply and roll back; filter columns have indexes."""

from alembic import command
from sqlalchemy import inspect

from backend.database import engine
from tests.conftest import alembic_config


# Returns the names of the indexes on a table.
def _index_names(table: str) -> set[str]:
    return {index["name"] for index in inspect(engine).get_indexes(table)}


# The columns used by filters and joins are indexed.
def test_filter_columns_are_indexed() -> None:
    assert "ix_sales_sale_date" in _index_names("sales")
    assert "ix_products_category" in _index_names("products")
    assert "ix_sale_items_product_id" in _index_names("sale_items")
    assert "ix_sale_items_sale_id" in _index_names("sale_items")


# Emails and product names are unique at the database level.
def test_unique_constraints_exist() -> None:
    for table, column in (("users", "email"), ("customers", "email"), ("products", "product_name")):
        uniques = inspect(engine).get_unique_constraints(table) + [
            {"column_names": index["column_names"]} for index in inspect(engine).get_indexes(table) if index["unique"]
        ]
        assert any(u["column_names"] == [column] for u in uniques), (table, column)


# Downgrading to base and upgrading again works (the migration is reversible).
def test_migration_round_trip() -> None:
    command.downgrade(alembic_config(), "base")
    assert "sales" not in inspect(engine).get_table_names()
    command.upgrade(alembic_config(), "head")
    assert {"users", "sales", "sale_items"} <= set(inspect(engine).get_table_names())
