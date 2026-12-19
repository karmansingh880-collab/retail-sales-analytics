"""Products and customers: create, validation, 409 conflicts, delete rules."""

import pytest
from flask.testing import FlaskClient

NEW_PRODUCT = {"product_name": "Desk Lamp", "category": "Home & Kitchen", "unit_price": 899.5}
NEW_CUSTOMER = {"full_name": "Test Person", "email": "test.person@example.com", "city": "Pune", "state": "MH"}


# Creating a product returns 201 and it appears in the list and categories.
def test_create_product(client: FlaskClient, owner: dict) -> None:
    res = client.post("/api/products", json={**NEW_PRODUCT, "category": "Lighting"}, headers=owner)
    assert res.status_code == 201 and res.get_json()["product_id"] > 15
    names = [p["product_name"] for p in client.get("/api/products", headers=owner).get_json()]
    assert "Desk Lamp" in names
    assert "Lighting" in client.get("/api/categories", headers=owner).get_json()


# A product name that already exists (any letter case) is 409.
def test_duplicate_product_name_is_409(client: FlaskClient, owner: dict) -> None:
    assert client.post("/api/products", json=NEW_PRODUCT, headers=owner).status_code == 201
    for name in ("Desk Lamp", "desk lamp", "Wireless Mouse"):
        res = client.post("/api/products", json={**NEW_PRODUCT, "product_name": name}, headers=owner)
        assert res.status_code == 409, name


# A customer email that already exists (any letter case) is 409.
def test_duplicate_customer_email_is_409(client: FlaskClient, owner: dict) -> None:
    assert client.post("/api/customers", json=NEW_CUSTOMER, headers=owner).status_code == 201
    for email in ("test.person@example.com", "TEST.PERSON@example.com", "aarav.sharma@example.com"):
        res = client.post("/api/customers", json={**NEW_CUSTOMER, "email": email}, headers=owner)
        assert res.status_code == 409, email


# Field rule failures are 422; wrong types are 400.
@pytest.mark.parametrize("change,status", [
    ({"product_name": "  "}, 422), ({"category": ""}, 422), ({"unit_price": 0}, 422),
    ({"unit_price": -5}, 422), ({"unit_price": 100000000}, 422), ({"product_name": "x" * 101}, 422),
    ({"unit_price": "free"}, 400), ({"product_name": 5}, 400),
])
def test_product_validation(client: FlaskClient, owner: dict, change: dict, status: int) -> None:
    res = client.post("/api/products", json={**NEW_PRODUCT, **change}, headers=owner)
    assert res.status_code == status


# Customer rule failures are 422.
@pytest.mark.parametrize("change", [{"full_name": ""}, {"email": "no-at-sign"}, {"city": ""}, {"state": "s" * 61}])
def test_customer_validation(client: FlaskClient, owner: dict, change: dict) -> None:
    assert client.post("/api/customers", json={**NEW_CUSTOMER, **change}, headers=owner).status_code == 422


# Unused items can be deleted; unknown IDs are 404.
def test_delete_unused_and_unknown(client: FlaskClient, owner: dict) -> None:
    product_id = client.post("/api/products", json=NEW_PRODUCT, headers=owner).get_json()["product_id"]
    customer_id = client.post("/api/customers", json=NEW_CUSTOMER, headers=owner).get_json()["customer_id"]
    assert client.delete(f"/api/products/{product_id}", headers=owner).status_code == 200
    assert client.delete(f"/api/customers/{customer_id}", headers=owner).status_code == 200
    assert client.delete(f"/api/products/{product_id}", headers=owner).status_code == 404
    assert client.delete(f"/api/customers/{customer_id}", headers=owner).status_code == 404


# Items that have sales cannot be deleted: 409.
def test_delete_with_sales_is_409(client: FlaskClient, owner: dict) -> None:
    assert client.delete("/api/products/1", headers=owner).status_code == 409
    assert client.delete("/api/customers/1", headers=owner).status_code == 409
