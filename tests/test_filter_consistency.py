"""One filter, four views: KPIs, charts, the sales list and the Excel export must always agree."""

from io import BytesIO

import pytest
from flask.testing import FlaskClient
from openpyxl import load_workbook

CENT = 0.011  # money is rounded to cents per row, per month and per product
FILTERS = [
    "",
    "q=karan",
    "q=a&category=Electronics",
    "category=Stationery",
    "category=Clothing,Groceries",
    "date_from=2026-03-01&date_to=2026-06-30",
    "date_from=2026-10-01",
    "q=a&category=Clothing,Electronics&date_from=2026-02-01&date_to=2026-09-30",
    "q=no-such-customer",
]


# GETs a JSON endpoint as the owner and returns the parsed body.
def _get(client: FlaskClient, owner: dict, path: str, query: str) -> dict:
    res = client.get(f"{path}?{query}", headers=owner)
    assert res.status_code == 200, (path, query, res.get_json())
    return res.get_json()


# Returns every sales-list row for the filters (all fit in one page of 100).
def _list(client: FlaskClient, owner: dict, query: str) -> dict:
    return _get(client, owner, "/api/sales", f"{query}&page_size=100")


# Returns (units, revenue) read from the Excel file's data rows, plus the Total row formulas.
def _excel(client: FlaskClient, owner: dict, query: str) -> tuple[int, float, int, tuple[str, str]]:
    res = client.get(f"/api/export/excel?{query}", headers=owner)
    sheet = load_workbook(BytesIO(res.data))["Sales"]
    data = [(sheet.cell(row=r, column=6).value, sheet.cell(row=r, column=9).value) for r in range(2, sheet.max_row)]
    total_row = sheet[sheet.max_row]
    return sum(q for q, _ in data), sum(v for _, v in data), len(data), (total_row[5].value, total_row[8].value)


# The KPIs, all three charts, the list and the export give the same totals for the same filters.
@pytest.mark.parametrize("query", FILTERS)
def test_all_views_agree_for_the_same_filters(client: FlaskClient, owner: dict, query: str) -> None:
    stats = _get(client, owner, "/api/stats", query)
    listing = _list(client, owner, query)
    items = listing["items"]
    assert listing["total"] == len(items)
    assert sum(r["quantity"] for r in items) == stats["total_units"]
    assert len({r["sale_id"] for r in items}) == stats["total_orders"]
    assert sum(r["revenue"] for r in items) == pytest.approx(stats["total_revenue"], abs=CENT)
    for chart in ("monthly-revenue", "category-sales"):
        values = _get(client, owner, f"/api/charts/{chart}", query)["values"]
        assert sum(values) == pytest.approx(stats["total_revenue"], abs=CENT), chart
    top = _get(client, owner, "/api/charts/top-products", f"{query}&limit=20")
    assert sum(top["values"]) == pytest.approx(stats["total_revenue"], abs=CENT)


# The Excel data rows and its Total row formulas match the same filtered totals.
@pytest.mark.parametrize("query", FILTERS)
def test_excel_total_row_matches_the_other_views(client: FlaskClient, owner: dict, query: str) -> None:
    stats = _get(client, owner, "/api/stats", query)
    listing = _list(client, owner, query)
    units, revenue, row_count, (units_formula, revenue_formula) = _excel(client, owner, query)
    assert row_count == listing["total"]
    assert units == stats["total_units"]
    assert revenue == pytest.approx(stats["total_revenue"], abs=CENT)
    last = row_count + 1
    assert (units_formula, revenue_formula) == (f"=SUM(F2:F{last})", f"=SUM(I2:I{last})")


# An empty result is zero everywhere (no division by zero, empty charts).
def test_empty_filter_gives_zeros(client: FlaskClient, owner: dict) -> None:
    stats = _get(client, owner, "/api/stats", "q=no-such-customer")
    assert stats == {"total_revenue": 0, "total_orders": 0, "total_units": 0, "avg_order_value": 0}
    assert _get(client, owner, "/api/charts/monthly-revenue", "q=no-such-customer") == {"labels": [], "values": []}


# Each filter really narrows the KPIs (they are not silently ignored).
def test_filters_change_the_kpis(client: FlaskClient, owner: dict) -> None:
    everything = _get(client, owner, "/api/stats", "")
    january = _get(client, owner, "/api/stats", "date_from=2026-01-01&date_to=2026-01-31")
    stationery = _get(client, owner, "/api/stats", "category=Stationery")
    assert january["total_orders"] == 4 and january["total_revenue"] < everything["total_revenue"]
    assert stationery["total_units"] < everything["total_units"]
    monthly = _get(client, owner, "/api/charts/monthly-revenue", "date_from=2026-01-01&date_to=2026-01-31")
    assert monthly["labels"] == ["2026-01"]


# Bad filter values are 400 on the reports too; staff still get 403.
def test_report_filter_errors_and_access(client: FlaskClient, owner: dict, staff: dict) -> None:
    assert client.get("/api/stats?date_from=oops", headers=owner).status_code == 400
    assert client.get("/api/charts/top-products?date_to=oops", headers=owner).status_code == 400
    assert client.get("/api/stats?category=Clothing", headers=staff).status_code == 403
