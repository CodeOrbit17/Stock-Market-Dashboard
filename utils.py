"""
utils.py
--------
Small helpers that turn numbers into friendly text and pick colours.
"""

import math
from datetime import datetime

GREEN = "#00C087"
RED = "#FF5C5C"
GREY = "#8B95A7"
UNAVAILABLE = "Not available"


def is_missing(value):
    if value is None:
        return True
    try:
        return math.isnan(float(value))
    except (TypeError, ValueError):
        return True


def fmt_number(value, decimals=2):
    return UNAVAILABLE if is_missing(value) else f"{float(value):,.{decimals}f}"


def fmt_price(value, currency="", decimals=2):
    if is_missing(value):
        return UNAVAILABLE
    return f"{currency}{float(value):,.{decimals}f}"


def fmt_change(value, currency="", decimals=2):
    """Signed change such as +1.25 or -0.80."""
    if is_missing(value):
        return UNAVAILABLE
    value = float(value)
    sign = "+" if value > 0 else "-" if value < 0 else ""
    return f"{sign}{currency}{abs(value):,.{decimals}f}"


def fmt_pct(value, decimals=2):
    if is_missing(value):
        return UNAVAILABLE
    value = float(value)
    sign = "+" if value > 0 else ""
    return f"{sign}{value:.{decimals}f}%"


def fmt_volume(value):
    """Compact trading volume (1.2M). Indices often have no volume."""
    if is_missing(value) or float(value) <= 0:
        return UNAVAILABLE
    value = float(value)
    for limit, suffix in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if value >= limit:
            return f"{value / limit:.2f}{suffix}"
    return f"{value:,.0f}"


def fmt_datetime(value):
    if value is None:
        return UNAVAILABLE
    return value.strftime("%d %b %Y, %H:%M:%S")


def fmt_date(value):
    if value is None:
        return UNAVAILABLE
    return value.strftime("%d %b %Y")


def tone(value):
    """'up', 'down' or 'flat' - used for green / red colouring."""
    if is_missing(value) or float(value) == 0:
        return "flat"
    return "up" if float(value) > 0 else "down"


def color_for(value):
    return {"up": GREEN, "down": RED, "flat": GREY}[tone(value)]


def arrow(value):
    return {"up": "\u25b2", "down": "\u25bc", "flat": "\u25a0"}[tone(value)]


def change_line(change, pct, currency=""):
    """'▲ +1.25 (+0.65%)' - or a friendly message when data is missing."""
    if is_missing(change) and is_missing(pct):
        return UNAVAILABLE
    parts = []
    if not is_missing(change):
        parts.append(fmt_change(change, currency))
    if not is_missing(pct):
        parts.append(f"({fmt_pct(pct)})")
    lead = pct if is_missing(change) else change
    return f"{arrow(lead)} " + " ".join(parts)


def now():
    return datetime.now()
