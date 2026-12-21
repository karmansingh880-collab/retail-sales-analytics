"""The seed command creates demo accounts a visitor can log in with."""

from flask import Flask
from flask.testing import FlaskClient

from backend.database import Base, engine
from backend.seed import DEMO_ACCOUNTS


# Runs `flask seed` and returns its output.
def _run_seed(app: Flask) -> str:
    result = app.test_cli_runner().invoke(args=["seed"])
    assert result.exit_code == 0, result.output
    return result.output


# Seeding creates one owner and one staff demo account that can log in with the right powers.
def test_seed_creates_working_demo_accounts(app: Flask, client: FlaskClient) -> None:
    output = _run_seed(app)
    assert "owner@demo.com / owner123" in output and "staff@demo.com / staff123" in output
    tokens = {}
    for email, password, role in DEMO_ACCOUNTS:
        body = client.post("/api/auth/login", json={"email": email, "password": password}).get_json()
        assert body["user"]["role"] == role
        tokens[role] = {"Authorization": f"Bearer {body['access_token']}"}
    assert client.get("/api/stats", headers=tokens["owner"]).get_json()["total_orders"] == 37
    assert client.get("/api/stats", headers=tokens["staff"]).status_code == 403
    assert client.get("/api/sales", headers=tokens["staff"]).status_code == 200


# Seeding twice is safe: the accounts are not duplicated and the sample data is not doubled.
def test_seed_is_repeatable(app: Flask, client: FlaskClient) -> None:
    _run_seed(app)
    _run_seed(app)
    login = client.post("/api/auth/login", json={"email": "owner@demo.com", "password": "owner123"})
    assert login.status_code == 200
    health = client.get("/api/health").get_json()
    assert health["sale_items"] == 69


# Empties every table (the test fixture fills them before each test).
def _empty_all_tables() -> None:
    with engine.begin() as connection:
        connection.exec_driver_sql("SET FOREIGN_KEY_CHECKS = 0")
        for table in Base.metadata.sorted_tables:
            connection.exec_driver_sql(f"TRUNCATE TABLE `{table.name}`")
        connection.exec_driver_sql("SET FOREIGN_KEY_CHECKS = 1")


# seed-demo refuses a database that already has data, says why, and changes nothing.
def test_seed_demo_refuses_non_empty_database(app: Flask) -> None:
    before = {table.name: _count(table.name) for table in Base.metadata.sorted_tables}
    result = app.test_cli_runner().invoke(args=["seed-demo"])
    assert result.exit_code != 0
    assert "not empty" in result.output and "Nothing was changed" in result.output
    assert before == {table.name: _count(table.name) for table in Base.metadata.sorted_tables}


# seed-demo on an empty database loads the sample sales and both demo logins; a second run refuses.
def test_seed_demo_seeds_an_empty_database_once(app: Flask, client: FlaskClient) -> None:
    _empty_all_tables()
    first = app.test_cli_runner().invoke(args=["seed-demo"])
    assert first.exit_code == 0, first.output
    assert client.get("/api/health").get_json()["sale_items"] == 69
    for email, password, role in DEMO_ACCOUNTS:
        body = client.post("/api/auth/login", json={"email": email, "password": password}).get_json()
        assert body["user"]["role"] == role
    second = app.test_cli_runner().invoke(args=["seed-demo"])
    assert second.exit_code != 0 and "not empty" in second.output
    assert client.get("/api/health").get_json()["sale_items"] == 69


# Returns the number of rows in a table.
def _count(table: str) -> int:
    with engine.connect() as connection:
        return connection.exec_driver_sql(f"SELECT COUNT(*) FROM `{table}`").scalar_one()
