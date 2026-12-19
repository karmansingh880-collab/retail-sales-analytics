"""Report numbers, the top-products chart, and the Excel export."""

from io import BytesIO

from flask.testing import FlaskClient
from openpyxl import load_workbook


# Returns the export as an openpyxl worksheet.
def _sheet(client: FlaskClient, headers: dict, query: str = ""):
    res = client.get("/api/export/excel?" + query, headers=headers)
    assert res.status_code == 200
    assert res.mimetype == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return load_workbook(BytesIO(res.data))["Sales"]


# Top products are the biggest earners, in order, and match the revenue per product.
def test_top_products(client: FlaskClient, owner: dict) -> None:
    top = client.get("/api/charts/top-products?limit=3", headers=owner).get_json()
    assert len(top["labels"]) == 3 and top["values"] == sorted(top["values"], reverse=True)
    assert top["labels"][0] == "Smartwatch"


# limit is clamped to 1..20, and text is a 400.
def test_top_products_limit(client: FlaskClient, owner: dict) -> None:
    assert len(client.get("/api/charts/top-products?limit=500", headers=owner).get_json()["labels"]) == 15
    assert len(client.get("/api/charts/top-products?limit=0", headers=owner).get_json()["labels"]) == 1
    assert client.get("/api/charts/top-products?limit=x", headers=owner).status_code == 400


# A new sale shows up in the KPIs and the monthly chart.
def test_new_sale_moves_the_numbers(client: FlaskClient, owner: dict) -> None:
    body = {"customer_id": 1, "product_id": 2, "quantity": 1, "sale_date": "2026-11-15"}
    assert client.post("/api/sales", json=body, headers=owner).status_code == 201
    stats = client.get("/api/stats", headers=owner).get_json()
    assert (stats["total_orders"], stats["total_units"], stats["total_revenue"]) == (38, 202, 159188 + 2499)
    monthly = client.get("/api/charts/monthly-revenue", headers=owner).get_json()
    assert monthly["labels"][-1] == "2026-11" and monthly["values"][-1] == 2499.0


# Export: header row, one row per sale line, and a Total row with SUM formulas.
def test_export_has_rows_and_total_row(client: FlaskClient, owner: dict) -> None:
    sheet = _sheet(client, owner)
    assert [c.value for c in sheet[1]][:5] == ["Sale ID", "Date", "Customer", "Product", "Category"]
    assert sheet.max_row == 1 + 69 + 1
    total_row = sheet[sheet.max_row]
    assert total_row[4].value == "Total"
    assert total_row[5].value == "=SUM(F2:F70)" and total_row[8].value == "=SUM(I2:I70)"
    assert round(sum(sheet.cell(row=r, column=9).value for r in range(2, 71)), 2) == 159188.0
    assert sum(sheet.cell(row=r, column=6).value for r in range(2, 71)) == 201


# Export follows the same filters as the sales list, and the Total row follows the rows.
def test_export_respects_filters(client: FlaskClient, owner: dict) -> None:
    sheet = _sheet(client, owner, "category=Stationery")
    assert sheet.max_row == 1 + 9 + 1
    assert {sheet.cell(row=r, column=5).value for r in range(2, 11)} == {"Stationery"}
    assert sheet[11][8].value == "=SUM(I2:I10)"
    assert _sheet(client, owner, "q=karan").max_row == 1 + 6 + 1


# An export with no matching rows still returns a valid file with a Total row.
def test_export_with_no_rows(client: FlaskClient, owner: dict) -> None:
    sheet = _sheet(client, owner, "q=no-such-thing")
    assert sheet.max_row == 2 and sheet[2][4].value == "Total"


# Staff cannot export (403); bad filters are 400.
def test_export_access_and_errors(client: FlaskClient, owner: dict, staff: dict) -> None:
    assert client.get("/api/export/excel", headers=staff).status_code == 403
    assert client.get("/api/export/excel?date_to=bad", headers=owner).status_code == 400
