"""Collect readings from available vendors and isolate failed probes."""

import platform
import shutil
from concurrent.futures import ThreadPoolExecutor

from . import amd, apple, nvidia


def _cards(provider):
    try:
        return list(provider.collect())
    except Exception:
        # Providers also return None for an individual unreadable card.
        return [None]


def collect():
    if platform.system() == "Darwin":
        return apple.collect()
    providers = [p for p in (amd, nvidia) if shutil.which(p.tool)]
    if not providers:
        return "unavailable", None, "missing_probe"
    with ThreadPoolExecutor(max_workers=len(providers)) as pool:
        cards = [card for batch in pool.map(_cards, providers) for card in batch]
    if not cards:
        return "unsupported", None, "no_devices"
    devices = [card for card in cards if card is not None]
    if len(devices) < len(cards):
        return ("partial" if devices else "unavailable"), devices or None, "probe_failed"
    return "ok", devices, None
