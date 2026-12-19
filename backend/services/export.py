"""Builds the Excel workbook (openpyxl) for the sales export."""

from datetime import date
from io import BytesIO
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.worksheet import Worksheet

HEADERS = ["Sale ID", "Date", "Customer", "Product", "Category",
           "Qty", "Unit Price", "Discount", "Revenue", "Payment"]
WIDTHS = [9, 12, 18, 24, 16, 6, 12, 10, 12, 14]
NUMBER_FORMATS = {2: "yyyy-mm-dd", 7: "#,##0.00", 8: "0.0%", 9: "#,##0.00"}


# Writes the bold blue header row.
def _write_header(sheet: Worksheet) -> None:
    sheet.append(HEADERS)
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", start_color="2F6FED")


# Writes one data row per sale line, with real dates and numbers.
def _write_rows(sheet: Worksheet, rows: list[dict[str, Any]]) -> None:
    for r in rows:
        sheet.append([r["sale_id"], date.fromisoformat(r["sale_date"]), r["customer"], r["product"],
                      r["category"], r["quantity"], r["unit_price"], r["discount_rate"],
                      r["revenue"], r["payment_method"]])
    for row in sheet.iter_rows(min_row=2, max_row=len(rows) + 1):
        for column, number_format in NUMBER_FORMATS.items():
            row[column - 1].number_format = number_format


# Adds the Total row with live SUM formulas for quantity (F) and revenue (I).
def _write_total_row(sheet: Worksheet, last_data_row: int) -> None:
    total_row = last_data_row + 1
    sheet.cell(row=total_row, column=5, value="Total").font = Font(bold=True)
    sheet.cell(row=total_row, column=6, value=f"=SUM(F2:F{last_data_row})").font = Font(bold=True)
    revenue = sheet.cell(row=total_row, column=9, value=f"=SUM(I2:I{last_data_row})")
    revenue.font, revenue.number_format = Font(bold=True), "#,##0.00"


# Returns the .xlsx file bytes: header, data rows, then the Total row.
def build_sales_workbook(rows: list[dict[str, Any]]) -> BytesIO:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Sales"
    _write_header(sheet)
    _write_rows(sheet, rows)
    _write_total_row(sheet, len(rows) + 1)
    for letter, width in zip("ABCDEFGHIJ", WIDTHS):
        sheet.column_dimensions[letter].width = width
    sheet.freeze_panes = "A2"
    if rows:
        sheet.auto_filter.ref = f"A1:J{len(rows) + 1}"
    buffer = BytesIO()
    workbook.save(buffer)
    buffer.seek(0)
    return buffer
