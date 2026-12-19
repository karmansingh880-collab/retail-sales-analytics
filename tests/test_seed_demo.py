"""The seed command creates demo accounts a visitor can log in with."""

from flask import Flask
from flask.testing import FlaskClient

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
