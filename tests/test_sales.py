"""Sales list: filters, pagination with totals, creating and deleting rows."""

from flask.testing import FlaskClient
from sqlalchemy import text

from backend.database import engine


# Returns the parsed JSON of GET /api/sales with the given query string.
def _sales(client: FlaskClient, headers: dict, query: str = "") -> dict:
    res = client.get("/api/sales?" + query, headers=headers)
    assert res.status_code == 200, res.get_json()
    return res.get_json()


# Counts rows with raw SQL, as an answer that does not use the service code.
def _count(where: str) -> int:
    sql = ("SELECT COUNT(*) FROM sale_items si JOIN sales s ON s.sale_id = si.sale_id "
           "JOIN customers c ON c.customer_id = s.customer_id "
           "JOIN products p ON p.product_id = si.product_id WHERE " + where)
    with engine.connect() as conn:
        return conn.execute(text(sql)).scalar()


# Text search matches customer names and product names, ignoring case.
def test_text_filter_matches_customer_and_product(client: FlaskClient, staff: dict) -> None:
    by_customer = _sales(client, staff, "q=karan")
    assert by_customer["total"] == 6
    assert {r["customer"] for r in by_customer["items"]} == {"Karan Malhotra"}
    by_product = _sales(client, staff, "q=SMARTWATCH")
    assert by_product["total"] == _count("p.product_name LIKE '%smartwatch%'")
    assert all(r["product"] == "Smartwatch" for r in by_product["items"])


# A % in the search text is a plain character, not a wildcard.
def test_text_filter_escapes_wildcards(client: FlaskClient, staff: dict) -> None:
    assert _sales(client, staff, "q=%25")["total"] == 0


# Date range is inclusive on both ends.
def test_date_filters(client: FlaskClient, staff: dict) -> None:
    january = _sales(client, staff, "date_from=2026-01-01&date_to=2026-01-31")
    assert january["total"] == 8
    assert all(r["sale_date"].startswith("2026-01") for r in january["items"])
    one_day = _sales(client, staff, "date_from=2026-01-05&date_to=2026-01-05")
    assert {r["sale_id"] for r in one_day["items"]} == {1}
    assert _sales(client, staff, "date_from=2026-10-01")["total"] == _count("s.sale_date >= '2026-10-01'")


# One or several categories (comma separated) filter the rows.
def test_category_filters(client: FlaskClient, staff: dict) -> None:
    clothing = _sales(client, staff, "category=Clothing")
    assert clothing["total"] == _count("p.category = 'Clothing'")
    assert {r["category"] for r in clothing["items"]} == {"Clothing"}
    both = _sales(client, staff, "category=Clothing,Stationery")
    assert both["total"] == clothing["total"] + 9


# Filters combine with AND.
def test_combined_filters(client: FlaskClient, staff: dict) -> None:
    got = _sales(client, staff, "q=a&category=Electronics&date_from=2026-02-01&date_to=2026-06-30")
    expected = _count("(c.full_name LIKE '%a%' OR p.product_name LIKE '%a%') AND p.category = 'Electronics' "
                      "AND s.sale_date BETWEEN '2026-02-01' AND '2026-06-30'")
    assert got["total"] == expected and expected > 0


# Bad dates are 400.
def test_bad_date_is_400(client: FlaskClient, staff: dict) -> None:
    assert client.get("/api/sales?date_from=31-01-2026", headers=staff).status_code == 400


# Pagination: totals, page count, last page size, nothing past the end.
def test_pagination_totals(client: FlaskClient, staff: dict) -> None:
    first = _sales(client, staff, "page_size=10")
    assert (first["total"], first["pages"], first["page"], len(first["items"])) == (69, 7, 1, 10)
    assert len(_sales(client, staff, "page=7&page_size=10")["items"]) == 9
    assert _sales(client, staff, "page=8&page_size=10")["items"] == []
    assert _sales(client, staff)["page_size"] == 20


# Walking every page returns each row once, newest first.
def test_pages_cover_all_rows_without_overlap(client: FlaskClient, staff: dict) -> None:
    rows = [r for page in range(1, 8) for r in _sales(client, staff, f"page={page}&page_size=10")["items"]]
    ids = [r["sale_item_id"] for r in rows]
    assert len(ids) == len(set(ids)) == 69
    dates = [r["sale_date"] for r in rows]
    assert dates == sorted(dates, reverse=True)


# The total counts the filtered rows, not all rows.
def test_total_follows_filters(client: FlaskClient, staff: dict) -> None:
    page = _sales(client, staff, "category=Stationery&page_size=4")
    assert (page["total"], page["pages"], len(page["items"])) == (9, 3, 4)


# Invalid paging: not a number is 400; out of range is 422.
def test_invalid_paging(client: FlaskClient, staff: dict) -> None:
    assert client.get("/api/sales?page=abc", headers=staff).status_code == 400
    assert client.get("/api/sales?page=0", headers=staff).status_code == 422
    assert client.get("/api/sales?page_size=101", headers=staff).status_code == 422


# A new sale takes the price from the product table, not from the client.
def test_create_sale_uses_database_price(client: FlaskClient, staff: dict) -> None:
    body = {"customer_id": 1, "product_id": 1, "quantity": 2, "discount_rate": 0.1, "unit_price": 1}
    assert client.post("/api/sales", json=body, headers=staff).status_code == 201
    newest = _sales(client, staff, "page_size=1")["items"][0]
    assert (newest["unit_price"], newest["quantity"], newest["revenue"]) == (799.0, 2, 1438.2)


# Create-sale failures: 400 types, 422 rules, 404 unknown references.
def test_create_sale_errors(client: FlaskClient, staff: dict) -> None:
    # Posts a sale with the given fields changed and returns the status code.
    def post(**overrides: object) -> int:
        body = {"customer_id": 1, "product_id": 1, "quantity": 1, **overrides}
        return client.post("/api/sales", json=body, headers=staff).status_code

    assert post(quantity="many") == 400
    assert post(customer_id=None) == 400
    assert post(quantity=0) == 422
    assert post(discount_rate=1.5) == 422
    assert post(sale_date="yesterday") == 400
    assert post(product_id=999) == 404
    assert post(customer_id=999) == 404
    assert client.post("/api/sales", data="x", headers=staff).status_code == 400


# Deleting the last line of a sale removes the sale; unknown rows are 404.
def test_delete_sale_row(client: FlaskClient, owner: dict) -> None:
    assert client.delete("/api/sales/99999", headers=owner).status_code == 404
    assert client.delete("/api/sales/1", headers=owner).status_code == 200
    assert _count("si.sale_id = 1") == 1
    assert client.delete("/api/sales/2", headers=owner).status_code == 200
    assert _count("si.sale_id = 1") == 0
    with engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM sales WHERE sale_id = 1")).scalar() == 0
