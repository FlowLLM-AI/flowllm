"""Normalize GPU readings before returning them to SDK and JSON clients."""

from math import isfinite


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
