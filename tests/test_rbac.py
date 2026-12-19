"""Role-based access: who may call what (401 vs 403)."""

import pytest
from flask.testing import FlaskClient

OWNER_ONLY_GET = ["/api/stats", "/api/charts/monthly-revenue", "/api/charts/category-sales",
                  "/api/charts/top-products", "/api/export/excel"]
BOTH_GET = ["/api/sales", "/api/products", "/api/customers", "/api/categories", "/api/auth/me"]
PROTECTED_ALL = OWNER_ONLY_GET + BOTH_GET


# No token on any protected route is 401 (not logged in).
@pytest.mark.parametrize("path", PROTECTED_ALL)
def test_anonymous_gets_401(client: FlaskClient, path: str) -> None:
    assert client.get(path).status_code == 401


# Staff are logged in but not allowed to see reports or export: 403.
@pytest.mark.parametrize("path", OWNER_ONLY_GET)
def test_staff_gets_403_on_reports_and_export(client: FlaskClient, staff: dict, path: str) -> None:
    assert client.get(path, headers=staff).status_code == 403


# Owners can open every report and the export.
@pytest.mark.parametrize("path", OWNER_ONLY_GET)
def test_owner_can_open_reports_and_export(client: FlaskClient, owner: dict, path: str) -> None:
    assert client.get(path, headers=owner).status_code == 200


# Staff can view sales, products and customers.
@pytest.mark.parametrize("path", BOTH_GET)
def test_staff_can_view_lists(client: FlaskClient, staff: dict, path: str) -> None:
    assert client.get(path, headers=staff).status_code == 200


# Staff can record a sale.
def test_staff_can_record_a_sale(client: FlaskClient, staff: dict) -> None:
    body = {"customer_id": 1, "product_id": 1, "quantity": 1}
    assert client.post("/api/sales", json=body, headers=staff).status_code == 201


# Staff cannot create or delete products, customers or sales (403).
def test_staff_cannot_change_master_data_or_delete_sales(client: FlaskClient, staff: dict) -> None:
    product = {"product_name": "X", "category": "Y", "unit_price": 5}
    customer = {"full_name": "A", "email": "a@b.co", "city": "c", "state": "s"}
    assert client.post("/api/products", json=product, headers=staff).status_code == 403
    assert client.post("/api/customers", json=customer, headers=staff).status_code == 403
    assert client.delete("/api/products/1", headers=staff).status_code == 403
    assert client.delete("/api/customers/1", headers=staff).status_code == 403
    assert client.delete("/api/sales/1", headers=staff).status_code == 403


# 403 is checked before the request body, so staff learn nothing from validation errors.
def test_forbidden_beats_validation(client: FlaskClient, staff: dict) -> None:
    assert client.post("/api/products", json={}, headers=staff).status_code == 403


# The health check stays public.
def test_health_is_public(client: FlaskClient) -> None:
    assert client.get("/api/health").status_code == 200
