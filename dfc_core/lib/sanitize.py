"""Whole-table sanitizing: pick key columns, repair them, build a clean workbook."""
import io
import re

from .cell_repair import repair_barcode_column, repair_key_column

BARCODE_HEADERS = re.compile(r"^(barcode|ean(-?1[34]|-?8)?|upc(-?a)?|gtin(-?1[234]|-?8)?)$", re.I)
SKU_HEADERS = re.compile(r"^(default[_ ]?code|sku|internal[_ ]?reference|reference|ref|item[_ ]?code|product[_ ]?code|vendor[_ ]?code)$", re.I)


def detect_columns(header):
    """Return (barcode_cols, sku_cols) as lists of column indexes."""
    barcode, sku = [], []
    for i, name in enumerate(header):
        name = str(name or "").strip()
        if BARCODE_HEADERS.match(name):
            barcode.append(i)
        elif SKU_HEADERS.match(name):
            sku.append(i)
    return barcode, sku


def sanitize_rows(rows, barcode_cols, sku_cols, header_row=0, known=()):
    """Repair key columns. Returns (clean_rows, results) where results maps col -> [CellResult]."""
    header = rows[header_row]
    body = rows[header_row + 1:]
    first = header_row + 2  # spreadsheet rows are 1-based and the header occupies one row
    results = {}
    clean = [list(r) + [None] * (len(header) - len(r)) for r in body]
    for col in barcode_cols + sku_cols:
        values = [r[col] if col < len(r) else None for r in body]
        results[col] = (repair_barcode_column(values, first_row=first, known=known) if col in barcode_cols
                        else repair_key_column(values, first_row=first))
        for row, res in zip(clean, results[col]):
            row[col] = res.value
    return [list(header)] + clean, results


def build_clean_xlsx(clean_rows, key_cols, report, review=None):
    """Workbook bytes: sheet 'Clean' (key columns stored as Text) + sheet 'Report'."""
    from openpyxl import Workbook

    def checked(row, number):
        for col, value in enumerate(row, 1):
            if isinstance(value, str) and len(value) > 32767:
                raise ValueError(f"Row {number}, column {col} exceeds the Excel limit of 32767 characters.")
        return row

    wb = Workbook()
    ws = wb.active
    ws.title = "Clean"
    for r, row in enumerate(clean_rows, start=1):
        for c, value in enumerate(checked(row, r), start=1):
            cell = ws.cell(row=r, column=c, value=value)
            if (c - 1) in key_cols:
                cell.number_format = "@"
                if value is not None:
                    cell.value = str(value)
    rep = wb.create_sheet("Report")
    rep.append(["row", "column", "original", "value", "issues"])
    for line in report:
        rep.append(checked(line, line[0]))
    if review:
        pending = wb.create_sheet("Review")
        pending.append(["Source row", "Review reason", *clean_rows[0]])
        for number, reasons in sorted(review.items()):
            pending.append(checked([number, "; ".join(reasons), *clean_rows[number - 1]], number))
        pending.column_dimensions["A"].width = 14
        pending.column_dimensions["B"].width = 55
    for sheet in wb:
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        # Preserve literal text, including identifiers that start with '='.
        for row in sheet.iter_rows():
            for cell in row:
                if cell.data_type in ("f", "e"):
                    cell.data_type = "s"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
