"""Shared pytest setup: a separate MySQL test database built by Alembic and re-seeded per test."""

import os
from collections.abc import Iterator
from pathlib import Path

import pymysql
import pytest
from alembic import command
from alembic.config import Config
from dotenv import dotenv_values
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parent.parent
FALLBACK_URL = "mysql+pymysql://retail_app:retail_pass@127.0.0.1:3307/retail_sales_test"
OWNER = ("owner@example.com", "ownerpass123")
STAFF = ("staff@example.com", "staffpass123")


# Reads TEST_DATABASE_URL from the environment, then .env, then a local default.
def _test_database_url() -> str:
    return (
        os.environ.get("TEST_DATABASE_URL")
        or dotenv_values(ROOT / ".env").get("TEST_DATABASE_URL")
        or FALLBACK_URL
    )


TEST_URL = _test_database_url()
# Safety net: the suite empties tables, so it must never run on the real database.
assert make_url(TEST_URL).database.endswith("_test"), "test database name must end in _test"
os.environ["DATABASE_URL"] = TEST_URL
os.environ["JWT_SECRET"] = "test-only-jwt-secret-key-at-least-32-chars"
os.environ["BCRYPT_ROUNDS"] = "4"

from flask import Flask  # noqa: E402
from flask.testing import FlaskClient  # noqa: E402

from backend.app import create_app  # noqa: E402
from backend.database import Base, SessionLocal, engine  # noqa: E402
from backend.seed import load_sample_data  # noqa: E402
from backend.services.auth import create_user  # noqa: E402


# Creates the test database on the MySQL server if it does not exist yet.
def _create_database_if_missing() -> None:
    url = make_url(TEST_URL)
    conn = pymysql.connect(host=url.host, port=url.port, user=url.username, password=url.password)
    with conn.cursor() as cursor:
        cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS `{url.database}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
    conn.close()


# Builds an Alembic config that points at this repository's migrations.
def alembic_config() -> Config:
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "alembic"))
    return config


# Creates the test database and migrates it to the latest revision once per run.
@pytest.fixture(scope="session", autouse=True)
def migrated_database() -> None:
    _create_database_if_missing()
    command.upgrade(alembic_config(), "head")


# Empties every table, then loads the sample data and the owner and staff users.
@pytest.fixture(autouse=True)
def clean_database(migrated_database: None) -> None:
    with engine.begin() as connection:
        connection.exec_driver_sql("SET FOREIGN_KEY_CHECKS = 0")
        for table in Base.metadata.sorted_tables:
            connection.exec_driver_sql(f"TRUNCATE TABLE `{table.name}`")
        connection.exec_driver_sql("SET FOREIGN_KEY_CHECKS = 1")
    with SessionLocal() as session:
        load_sample_data(session)
        create_user(session, OWNER[0], OWNER[1], "owner")
        create_user(session, STAFF[0], STAFF[1], "staff")


# Returns the Flask app.
@pytest.fixture()
def app() -> Flask:
    return create_app()


# Returns a test client for the app.
@pytest.fixture()
def client(app: Flask) -> Iterator[FlaskClient]:
    with app.test_client() as test_client:
        yield test_client


# Returns an Authorization header for a logged-in owner.
@pytest.fixture()
def owner(client: FlaskClient) -> dict[str, str]:
    return login_headers(client, *OWNER)


# Returns an Authorization header for a logged-in staff member.
@pytest.fixture()
def staff(client: FlaskClient) -> dict[str, str]:
    return login_headers(client, *STAFF)


# Logs in through the API and returns the Authorization header.
def login_headers(client: FlaskClient, email: str, password: str) -> dict[str, str]:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.get_json()['access_token']}"}
