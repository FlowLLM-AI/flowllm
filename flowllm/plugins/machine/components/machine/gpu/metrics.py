"""Normalize GPU readings before returning them to SDK and JSON clients."""

from math import isfinite


def device_name(value) -> str | None:
    if isinstance(value, bytes):
        return value.rstrip(b"\0").decode(errors="replace")
    if isinstance(value, str):
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            return None
        return value
    return None


def metric(value) -> int | float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if isfinite(number) else None


def mib_to_bytes(value: str) -> int | None:
    amount = metric(value)
    if amount is None:
        return None
    size = amount * 2**20
    return int(size) if isfinite(size) else None
