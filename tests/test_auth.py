"""Login, tokens and the rules for failed logins."""

import time

import jwt
from flask.testing import FlaskClient

from backend.config import get_settings
from tests.conftest import OWNER, STAFF


# Posts a login attempt.
def _login(client: FlaskClient, **body: object):
    return client.post("/api/auth/login", json=body)


# A correct login returns a token and the role.
def test_login_success_returns_token_and_role(client: FlaskClient) -> None:
    body = _login(client, email=OWNER[0], password=OWNER[1]).get_json()
    assert body["token_type"] == "bearer" and body["user"] == {"email": OWNER[0], "role": "owner"}
    assert jwt.decode(body["access_token"], options={"verify_signature": False})["role"] == "owner"


# Emails are case-insensitive.
def test_login_email_is_case_insensitive(client: FlaskClient) -> None:
    assert _login(client, email=STAFF[0].upper(), password=STAFF[1]).status_code == 200


# A wrong password and an unknown email both give the same 401 message.
def test_login_failures_return_401_with_same_message(client: FlaskClient) -> None:
    wrong = _login(client, email=OWNER[0], password="wrong-password")
    unknown = _login(client, email="nobody@example.com", password="whatever123")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.get_json()["message"] == unknown.get_json()["message"]


# Missing fields are 422; a body that is not a JSON object is 400.
def test_login_validation(client: FlaskClient) -> None:
    assert _login(client, email=OWNER[0]).status_code == 422
    assert _login(client, password="x").status_code == 422
    assert client.post("/api/auth/login", data="not json").status_code == 400
    assert client.post("/api/auth/login", json=["a"]).status_code == 400


# Protected routes: no header, bad token, wrong scheme -> 401.
def test_missing_or_bad_token_is_401(client: FlaskClient) -> None:
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer nonsense"}).status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Basic abc"}).status_code == 401


# A token signed with another secret, or an expired one, is rejected.
def test_forged_and_expired_tokens_are_401(client: FlaskClient) -> None:
    settings = get_settings()
    forged = jwt.encode({"sub": "1", "role": "owner", "exp": time.time() + 600}, "other-secret-key-0123456789abcdef", "HS256")
    expired = jwt.encode({"sub": "1", "role": "owner", "exp": time.time() - 10}, settings.jwt_secret, "HS256")
    for token in (forged, expired):
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


# /me returns the logged-in user.
def test_me_returns_current_user(client: FlaskClient, staff: dict) -> None:
    assert client.get("/api/auth/me", headers=staff).get_json() == {"email": STAFF[0], "role": "staff"}


# The role is read from the database, so a token for a deleted user stops working.
def test_token_for_missing_user_is_401(client: FlaskClient, staff: dict) -> None:
    from backend.database import SessionLocal
    from backend.models import User

    with SessionLocal() as session:
        session.query(User).filter(User.email == STAFF[0]).delete()
        session.commit()
    assert client.get("/api/auth/me", headers=staff).status_code == 401
