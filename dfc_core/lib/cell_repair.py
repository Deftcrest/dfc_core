"""Detect and repair spreadsheet damage in key columns (barcode / SKU)."""
import re
from collections import Counter
from dataclasses import dataclass, field

from .gtin import GTIN_LENGTHS, is_valid_gtin, pad_to_length

SCI_RE = re.compile(r"^[+-]?\d+(?:[.,]\d+)?[eE][+-]?\d+$")
# zero-width space/non-joiner/joiner and BOM
INVISIBLE = dict.fromkeys([0x200B, 0x200C, 0x200D, 0xFEFF], None)
NBSP = chr(0xA0)

# issue codes
SCIENTIFIC = "scientific_notation"      # unrecoverable, flag red
LEADING_ZERO_FIXED = "leading_zero_restored"
LEADING_ZERO_SUSPECT = "leading_zero_suspect"  # shorter than expected, padding not valid
FLOAT_SUFFIX = "float_suffix_removed"
WHITESPACE = "whitespace_cleaned"
BAD_CHECK_DIGIT = "invalid_check_digit"
DUPLICATE = "duplicate_in_file"
EMPTY = "empty"


@dataclass
class CellResult:
    row: int
    original: object
    value: str | None
    issues: list = field(default_factory=list)

    @property
    def changed(self) -> bool:
        return self.value != (None if self.original is None else str(self.original))

    @property
    def blocking(self) -> bool:
        return SCIENTIFIC in self.issues or BAD_CHECK_DIGIT in self.issues


def normalize(value) -> tuple[str | None, list]:
    """Turn a raw cell value into a clean string plus the issues seen."""
    issues = []
    if value is None:
        return None, [EMPTY]
    if isinstance(value, bool):
        value = str(value)
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            return str(value), [SCIENTIFIC]
        if value.is_integer():
            # Above 1e15 a float has already lost digits: treat as unrecoverable.
            if abs(value) >= 1e15:
                return str(int(value)), [SCIENTIFIC]
            return str(int(value)), issues
        return repr(value), issues
    if isinstance(value, int):
        return str(value), [SCIENTIFIC] if abs(value) >= 10**15 else []
    text = str(value)
    cleaned = text.translate(INVISIBLE).replace(NBSP, " ").strip()
    if cleaned != text:
        issues.append(WHITESPACE)
    if SCI_RE.match(cleaned):
        issues.append(SCIENTIFIC)
        return cleaned, issues
    if re.fullmatch(r"\d+\.0+", cleaned):
        cleaned = cleaned.split(".")[0]
        issues.append(FLOAT_SUFFIX)
    return cleaned or None, issues if cleaned else issues + [EMPTY]


def expected_length(values) -> int | None:
    """Most common GTIN length among valid codes in the column."""
    lengths = Counter(len(v) for v in values if v and v.isdigit() and is_valid_gtin(v))
    if not lengths:
        return None
    length, count = lengths.most_common(1)[0]
    return length if count >= max(3, len(values) * 0.2) else None


def repair_barcode_column(raw_values, first_row: int = 2, known=()) -> list[CellResult]:
    """Repair a barcode column. `first_row` is the spreadsheet row of raw_values[0]."""
    normalized = [normalize(v) for v in raw_values]
    exp = expected_length([v for v, _ in normalized])
    results = []
    for i, (raw, (value, issues)) in enumerate(zip(raw_values, normalized)):
        res = CellResult(row=first_row + i, original=raw, value=value, issues=list(issues))
        if value and SCIENTIFIC not in issues and value.isdigit():
            # Text is already an explicit identifier. A valid UPC must not
            # become a different SKU match just because most rows are EAN-13.
            if not value.isascii() or (len(value) in GTIN_LENGTHS and not is_valid_gtin(value)):
                res.issues.append(BAD_CHECK_DIGIT)
            elif (exp and len(value) < exp and value not in known
                  and (not isinstance(raw, str) or len(value) not in GTIN_LENGTHS)):
                padded = pad_to_length(value, exp)
                if padded:
                    res.value = padded
                    res.issues.append(LEADING_ZERO_FIXED)
                else:
                    res.issues.append(LEADING_ZERO_SUSPECT)
        results.append(res)
    mark_duplicates(results)
    return results


def repair_key_column(raw_values, first_row: int = 2) -> list[CellResult]:
    """Repair a non-GTIN key column (SKU / vendor code): no padding, no check digit."""
    results = []
    for i, raw in enumerate(raw_values):
        value, issues = normalize(raw)
        results.append(CellResult(row=first_row + i, original=raw, value=value, issues=issues))
    mark_duplicates(results)
    return results


def mark_duplicates(results):
    seen = {}
    for res in results:
        if not res.value:
            continue
        if res.value in seen:
            res.issues.append(DUPLICATE)
            first = seen[res.value]
            if DUPLICATE not in first.issues:
                first.issues.append(DUPLICATE)
        else:
            seen[res.value] = res
