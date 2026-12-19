"""End-to-end check on the seeded data (replaces docs/e2e_check.ps1)."""

from flask.testing import FlaskClient
from sqlalchemy import text

from backend.database import engine

TOTAL_REVENUE = 159188.00


# Sums a chart's values, rounded to cents.
def _sum(chart: dict) -> float:
    return round(sum(chart["values"]), 2)


# Health is public and sees the 69 sale items.
def test_health(client: FlaskClient) -> None:
    body = client.get("/api/health").get_json()
    assert body == {"status": "ok", "database": "connected", "sale_items": 69}


# KPI cards: 37 orders, 201 units, revenue 159188.
def test_stats_match_seeded_data(client: FlaskClient, owner: dict) -> None:
    stats = client.get("/api/stats", headers=owner).get_json()
    assert stats["total_orders"] == 37
    assert stats["total_units"] == 201
    assert stats["total_revenue"] == TOTAL_REVENUE
    assert stats["avg_order_value"] == round(TOTAL_REVENUE / 37, 2)


# Both charts add up to the same total revenue.
def test_charts_sum_to_total_revenue(client: FlaskClient, owner: dict) -> None:
    monthly = client.get("/api/charts/monthly-revenue", headers=owner).get_json()
    category = client.get("/api/charts/category-sales", headers=owner).get_json()
    assert len(monthly["labels"]) == 10 and monthly["labels"][0] == "2026-01"
    assert len(category["labels"]) == 5
    assert _sum(monthly) == TOTAL_REVENUE and _sum(category) == TOTAL_REVENUE


# The API revenue equals an independent raw-SQL calculation on the same data.
def test_revenue_matches_raw_sql(client: FlaskClient, owner: dict) -> None:
    with engine.connect() as conn:
        expected = conn.execute(text(
            "SELECT ROUND(SUM(quantity * unit_price * (1 - discount_rate)), 2) FROM sale_items"
        )).scalar()
    assert client.get("/api/stats", headers=owner).get_json()["total_revenue"] == float(expected)


# Dropdown data: 15 customers, 15 products, 5 categories.
def test_list_sizes(client: FlaskClient, staff: dict) -> None:
    assert len(client.get("/api/customers", headers=staff).get_json()) == 15
    assert len(client.get("/api/products", headers=staff).get_json()) == 15
    assert len(client.get("/api/categories", headers=staff).get_json()) == 5


# Sales table: 69 rows in total, 6 for "karan", 9 for Stationery.
def test_sales_counts(client: FlaskClient, staff: dict) -> None:
    # Returns the 'total' of GET /api/sales for a query string.
    def total(query: str) -> int:
        return client.get("/api/sales?" + query, headers=staff).get_json()["total"]

    assert total("") == 69
    assert total("q=karan") == 6
    assert total("category=Stationery") == 9


# The pages and assets are served by Flask from static/.
def test_static_pages_are_served(client: FlaskClient) -> None:
    for path in ("/", "/login.html", "/dashboard.html", "/sales.html", "/css/base.css", "/js/api.js"):
        assert client.get(path).status_code == 200, path
