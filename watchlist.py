"""
watchlist.py
------------
Saves the user's watchlist in data/watchlist.json so it is still there
after the application is restarted.
"""

import json
import os
from datetime import date, datetime

from catalog import looks_like_ticker, normalize_symbol

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MAX_ITEMS = 50

# Set when a damaged file had to be replaced; the dashboard shows it once.
last_warning = ""


def data_path():
    """Location of watchlist.json (the folder can be changed with STOCK_DASHBOARD_DATA_DIR)."""
    folder = os.environ.get("STOCK_DASHBOARD_DATA_DIR") or os.path.join(BASE_DIR, "data")
    return os.path.join(folder, "watchlist.json")


def _write(items, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temp = path + ".tmp"
    with open(temp, "w", encoding="utf-8") as f:
        json.dump({"symbols": items}, f, indent=2, ensure_ascii=False)
    os.replace(temp, path)


def load_watchlist(path=None):
    """Return the saved watchlist as a list of {'symbol', 'name', 'added'} dictionaries."""
    global last_warning
    path = path or data_path()
    if not os.path.exists(path):
        try:
            _write([], path)
        except OSError:
            pass
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        entries = raw["symbols"] if isinstance(raw, dict) else raw
        if not isinstance(entries, list):
            raise ValueError("wrong format")
    except (OSError, ValueError, KeyError, UnicodeDecodeError):
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup = os.path.join(os.path.dirname(path), f"watchlist_damaged_{stamp}.json")
        try:
            os.replace(path, backup)
            last_warning = f"The watchlist file could not be read. A new empty list was started. The old file was kept as {os.path.basename(backup)}."
        except OSError:
            last_warning = "The watchlist file could not be read. A new empty list was started."
        try:
            _write([], path)
        except OSError:
            pass
        return []

    items, seen = [], set()
    for entry in entries:
        if isinstance(entry, str):
            entry = {"symbol": entry}
        if not isinstance(entry, dict):
            continue
        symbol = normalize_symbol(entry.get("symbol", ""))
        if symbol and looks_like_ticker(symbol) and symbol not in seen:
            seen.add(symbol)
            items.append({"symbol": symbol, "name": str(entry.get("name") or symbol),
                          "added": str(entry.get("added") or "")})
    return items


def symbols(path=None):
    return [item["symbol"] for item in load_watchlist(path)]


def is_in_watchlist(symbol, path=None):
    return normalize_symbol(symbol) in symbols(path)


def add_to_watchlist(symbol, name="", path=None):
    """Add a stock. Returns (success, message)."""
    path = path or data_path()
    symbol = normalize_symbol(symbol)
    if not symbol or not looks_like_ticker(symbol):
        return False, "Please enter a valid stock symbol, for example AAPL or TCS.NS."
    items = load_watchlist(path)
    if symbol in [i["symbol"] for i in items]:
        return False, f"{symbol} is already in your watchlist."
    if len(items) >= MAX_ITEMS:
        return False, f"The watchlist is full (maximum {MAX_ITEMS} stocks)."
    items.append({"symbol": symbol, "name": name or symbol, "added": date.today().isoformat()})
    try:
        _write(items, path)
    except OSError as error:
        return False, f"The watchlist could not be saved: {error}"
    return True, f"{symbol} was added to your watchlist."


def remove_from_watchlist(symbol, path=None):
    """Remove a stock. Returns (success, message)."""
    path = path or data_path()
    symbol = normalize_symbol(symbol)
    items = load_watchlist(path)
    kept = [i for i in items if i["symbol"] != symbol]
    if len(kept) == len(items):
        return False, f"{symbol} is not in your watchlist."
    try:
        _write(kept, path)
    except OSError as error:
        return False, f"The watchlist could not be saved: {error}"
    return True, f"{symbol} was removed from your watchlist."
