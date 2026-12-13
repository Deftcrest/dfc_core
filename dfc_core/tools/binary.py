"""Version-safe Binary field helpers.

Odoo <= 19: non-attachment Binary fields read/write base64 bytes.
Odoo 20:    Binary fields hold odoo.tools.binary.BinaryValue (raw bytes in .content,
            a property) and reject plain bytes; write BinaryBytes(raw).
Every module reads and writes binaries through these two helpers only.
"""
import base64

try:  # Odoo 20+
    from odoo.tools.binary import BinaryBytes, BinaryValue
except ImportError:  # Odoo <= 19
    BinaryBytes = BinaryValue = None


def binary_to_bytes(value) -> bytes:
    if not value:
        return b""
    if BinaryValue is not None and isinstance(value, BinaryValue):
        return value.content
    if isinstance(value, str):
        value = value.encode()
    return base64.b64decode(value)


def bytes_to_binary(data: bytes, filename: str = ""):
    if not data:
        return False
    if BinaryBytes is not None:
        return BinaryBytes(data, filename)
    return base64.b64encode(data)
