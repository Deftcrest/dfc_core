"""GS1 GTIN helpers: check digits, validation and leading-zero recovery."""

GTIN_LENGTHS = (8, 12, 13, 14)


def check_digit(body: str) -> int:
    """GS1 mod-10 check digit for the digits *before* the check digit."""
    if not body.isascii() or not body.isdigit():
        raise ValueError(f"not digits: {body!r}")
    total = 0
    # weights 3,1,3,1... starting from the rightmost digit of the body
    for i, ch in enumerate(reversed(body)):
        total += int(ch) * (3 if i % 2 == 0 else 1)
    return (10 - total % 10) % 10


def is_valid_gtin(code: str) -> bool:
    if not code or not code.isascii() or not code.isdigit() or len(code) not in GTIN_LENGTHS:
        return False
    return check_digit(code[:-1]) == int(code[-1])


def pad_to_length(code: str, length: int) -> str | None:
    """Restore leading zeros lost by a spreadsheet.

    Returns the padded code only if it becomes a valid GTIN of exactly
    `length` digits; otherwise None (caller should flag, not guess).
    """
    if not code.isascii() or not code.isdigit() or len(code) >= length:
        return None
    padded = code.zfill(length)
    return padded if is_valid_gtin(padded) else None
