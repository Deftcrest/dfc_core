"""Read .xlsx and .csv files into rows of raw cell values."""
import csv
import io
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

CSV_DELIMITERS = ",;\t|"


def decode(data: bytes) -> str:
    if data.startswith(b"\xff\xfe") or data.startswith(b"\xfe\xff"):
        return data.decode("utf-16")
    if data.startswith(b"\xef\xbb\xbf"):
        return data.decode("utf-8-sig")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("cp1252")


def read_csv(data: bytes) -> list[list]:
    text = decode(data)
    sample = text[:20000]
    try:
        delimiter = csv.Sniffer().sniff(sample, delimiters=CSV_DELIMITERS).delimiter
    except csv.Error:
        delimiter = ","
    # Every CSV cell stays a string: no number parser ever touches barcodes.
    return [row for row in csv.reader(io.StringIO(text), delimiter=delimiter)]


def read_xlsx(data: bytes, sheet: str | None = None) -> list[list]:
    from openpyxl import load_workbook  # shipped with Odoo; imported lazily

    wb = load_workbook(io.BytesIO(data), read_only=True, data_only=False)
    try:
        ws = wb[sheet] if sheet else wb.worksheets[0]
        rows = []
        for row in ws.iter_rows():
            for cell in row:
                if cell.data_type in ("e", "f"):
                    raise ValueError(f"{ws.title}!{cell.coordinate}: replace Excel formulas and errors with verified values.")
            rows.append([cell.value for cell in row])
        return rows
    finally:
        wb.close()


def read_table(filename: str, data: bytes, sheet: str | None = None) -> list[list]:
    name = filename.lower()
    if name.endswith((".xlsx", ".xlsm")):
        try:
            return read_xlsx(data, sheet)
        except (BadZipFile, KeyError, IndexError, OSError, ParseError, SyntaxError, EOFError) as exc:
            raise ValueError("Cannot read this Excel workbook. Open it in Excel and save a new .xlsx file.") from exc
    if name.endswith((".csv", ".txt", ".tsv")):
        return read_csv(data)
    raise ValueError(f"Unsupported file type: {filename}")
