"""
stock_data.py
-------------
Everything about getting stock data.

* Live data comes from Yahoo Finance through the free `yfinance` package.
  It is "latest available" data that can be delayed - it is NOT real-time.
* Results are cached for a few minutes so the app does not ask the
  internet again on every click.
* Failures (no internet, wrong symbol, provider problems) never crash the
  app. They come back as a DataResult with a friendly message.
* If the provider is unavailable the app may show clearly labelled SAMPLE
  data (see sample_data.py). Sample data is never used for symbols that
  simply do not exist.
"""

import os
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

import pandas as pd

import catalog
import sample_data
from catalog import SearchResult, normalize_symbol

LIVE = "live"
SAMPLE = "sample"

SOURCE_YAHOO = "Yahoo Finance (yfinance)"
SOURCE_SAMPLE = "SAMPLE DATA (not real)"

YAHOO_HOST = "query1.finance.yahoo.com"
ERROR_CACHE_SECONDS = 20

MSG_OFFLINE = ("Could not reach the data provider. Please check your internet connection "
               "and press 'Refresh data'.")
MSG_INVALID = ("No data was found for '{symbol}'. Please check the symbol. "
               "Indian NSE stocks end with .NS (for example RELIANCE.NS) and "
               "BSE stocks end with .BO.")
MSG_RATE_LIMIT = ("The data provider is asking us to slow down (too many requests). "
                  "Please wait a minute and press 'Refresh data'.")
MSG_PROVIDER = "The data provider returned an error. Please try again in a moment."
MSG_NO_YFINANCE = ("The 'yfinance' package is not installed. Run run.bat again, or type: "
                   "pip install -r requirements.txt")
MSG_NO_SAMPLE = "'{symbol}' is not available in sample demo mode. Try one of the built-in stocks."


# ----------------------------------------------------------------------
# Result objects
# ----------------------------------------------------------------------
@dataclass
class DataResult:
    """Price history for one symbol, or a friendly explanation of what went wrong."""
    symbol: str
    df: Optional[pd.DataFrame]
    source: str                    # "live" data or "sample" data
    fetched_at: datetime
    interval: str = "1d"
    error_code: Optional[str] = None   # offline, invalid_symbol, rate_limit, provider, sample_unavailable
    message: str = ""
    note: str = ""                 # e.g. why sample data is being shown

    @property
    def ok(self):
        return self.df is not None and not self.df.empty

    @property
    def is_sample(self):
        return self.source == SAMPLE

    @property
    def source_label(self):
        return SOURCE_SAMPLE if self.is_sample else SOURCE_YAHOO

    @property
    def as_of(self):
        """Date/time of the newest price in the data."""
        return self.df.index[-1].to_pydatetime() if self.ok else None


@dataclass
class Quote:
    """The numbers shown on the information cards. Any of them can be None."""
    symbol: str
    name: str
    currency: str
    price: Optional[float]
    previous_close: Optional[float]
    change: Optional[float]
    change_pct: Optional[float]
    open: Optional[float]
    high: Optional[float]
    low: Optional[float]
    volume: Optional[float]
    as_of: Optional[datetime]
    is_sample: bool = False


# ----------------------------------------------------------------------
# Tiny cache with expiry
# ----------------------------------------------------------------------
class TTLCache:
    def __init__(self):
        self._items = {}
        self._lock = threading.Lock()

    def get_or_set(self, key, ttl, factory):
        now = time.time()
        with self._lock:
            hit = self._items.get(key)
            if hit and hit[0] > now:
                return hit[1]
        value = factory()
        lifetime = ttl if getattr(value, "ok", True) else ERROR_CACHE_SECONDS
        with self._lock:
            self._items[key] = (time.time() + lifetime, value)
        return value

    def clear(self):
        with self._lock:
            self._items.clear()


_cache = TTLCache()


def clear_cache():
    """Forget all stored results (used by the 'Refresh data' button)."""
    _cache.clear()
    _connection_cache.clear()


# ----------------------------------------------------------------------
# Internet check
# ----------------------------------------------------------------------
_connection_cache = TTLCache()


class _Flag:
    def __init__(self, ok):
        self.ok = ok


def check_connection():
    """True if we can reach Yahoo Finance. Set STOCK_DASHBOARD_FORCE_OFFLINE=1 to simulate no internet."""
    if os.environ.get("STOCK_DASHBOARD_FORCE_OFFLINE") == "1":
        return False

    def probe():
        try:
            with socket.create_connection((YAHOO_HOST, 443), timeout=3):
                return _Flag(True)
        except OSError:
            return _Flag(False)

    return _connection_cache.get_or_set("probe", 30, probe).ok


# ----------------------------------------------------------------------
# Cleaning raw provider data
# ----------------------------------------------------------------------
PRICE_COLUMNS = ["Open", "High", "Low", "Close", "Volume"]


def normalize_frame(raw):
    """Keep only the price columns, remove empty rows, drop time zones and sort by time."""
    if raw is None or not isinstance(raw, pd.DataFrame) or raw.empty or "Close" not in raw.columns:
        return None
    df = raw.copy()
    for col in PRICE_COLUMNS:
        if col not in df.columns:
            df[col] = float("nan")
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df[PRICE_COLUMNS]
    df = df[df["Close"].notna()]
    if df.empty:
        return None
    index = pd.DatetimeIndex(df.index)
    if index.tz is not None:
        index = index.tz_localize(None)   # keep the exchange's local clock time
    df.index = index
    df = df[~df.index.duplicated(keep="last")].sort_index()
    return df


# ----------------------------------------------------------------------
# Live fetch
# ----------------------------------------------------------------------
def _error(symbol, interval, code, message, source=LIVE):
    return DataResult(symbol, None, source, datetime.now(), interval, code, message)


def fetch_live(symbol, yf_period, interval):
    """Ask Yahoo Finance for price history. Never raises - returns a DataResult."""
    if not check_connection():   # fail fast instead of waiting for network time-outs
        return _error(symbol, interval, "offline", MSG_OFFLINE)
    try:
        import yfinance as yf
    except ImportError:
        return _error(symbol, interval, "provider", MSG_NO_YFINANCE)

    try:
        raw = yf.Ticker(symbol).history(period=yf_period, interval=interval)
    except Exception as exc:  # network problems, rate limits, provider changes...
        name = type(exc).__name__.lower()
        text = str(exc).lower()
        if "ratelimit" in name or "too many requests" in text or "429" in text:
            return _error(symbol, interval, "rate_limit", MSG_RATE_LIMIT)
        if not check_connection() or any(w in name + text for w in ("connection", "timeout", "resolve", "offline")):
            return _error(symbol, interval, "offline", MSG_OFFLINE)
        return _error(symbol, interval, "provider", MSG_PROVIDER)

    df = normalize_frame(raw)
    if df is None:
        if not check_connection():
            return _error(symbol, interval, "offline", MSG_OFFLINE)
        return _error(symbol, interval, "invalid_symbol", MSG_INVALID.format(symbol=symbol))
    return DataResult(symbol, df, LIVE, datetime.now(), interval)


def sample_available(symbol):
    return catalog.is_known(symbol)


def make_sample(symbol, yf_period, interval, note=""):
    if not sample_available(symbol):
        return _error(symbol, interval, "sample_unavailable", MSG_NO_SAMPLE.format(symbol=symbol), SAMPLE)
    df = normalize_frame(sample_data.make_history(symbol, yf_period, interval))
    return DataResult(symbol, df, SAMPLE, datetime.now(), interval, note=note)


def _load(symbol, yf_period, interval, mode, fallback):
    if mode == SAMPLE:
        return make_sample(symbol, yf_period, interval, "Sample demo mode is switched on.")
    live = fetch_live(symbol, yf_period, interval)
    if live.ok:
        return live
    if fallback and live.error_code in ("offline", "provider", "rate_limit") and sample_available(symbol):
        return make_sample(symbol, yf_period, interval,
                           f"Live data is unavailable: {live.message}")
    return live


def _get(symbol, yf_period, interval, mode, fallback, ttl):
    symbol = normalize_symbol(symbol)
    key = (symbol, yf_period, interval, mode, bool(fallback))
    return _cache.get_or_set(key, ttl, lambda: _load(symbol, yf_period, interval, mode, fallback))


# ----------------------------------------------------------------------
# Public data functions
# ----------------------------------------------------------------------
INTRADAY = {"1D": ("1d", "5m"), "1W": ("5d", "30m")}


def get_daily_history(symbol, mode=LIVE, fallback=True):
    """About two years of daily prices. All 1W-1Y chart views are cut from this one download."""
    return _get(symbol, "2y", "1d", mode, fallback, ttl=900)


def get_recent_history(symbol, mode=LIVE, fallback=True):
    """One month of daily prices - small and quick, used for cards and sparklines."""
    return _get(symbol, "1mo", "1d", mode, fallback, ttl=300)


def get_intraday_history(symbol, period_key, mode=LIVE, fallback=True):
    """Intraday prices for the 1D (5-minute) and 1W (30-minute) charts."""
    yf_period, interval = INTRADAY[period_key]
    return _get(symbol, yf_period, interval, mode, fallback, ttl=300)


_name_cache = TTLCache()


class _Name:
    ok = True

    def __init__(self, value):
        self.value = value


def get_company_name(symbol, mode=LIVE):
    """Friendly company name. Falls back to the symbol itself."""
    symbol = normalize_symbol(symbol)
    known = catalog.name_for(symbol)
    if known:
        return known
    if mode == SAMPLE or not check_connection():
        return symbol

    def lookup():
        try:
            import yfinance as yf
            info = yf.Ticker(symbol).info or {}
            return _Name(info.get("longName") or info.get("shortName") or symbol)
        except Exception:
            return _Name(symbol)

    return _name_cache.get_or_set(symbol, 86400, lookup).value


def _num(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return None if number != number else number   # NaN -> None


def build_quote(result, name=None):
    """Turn a daily price history into the numbers for the information cards."""
    if result is None or not result.ok:
        return None
    df = result.df
    last = df.iloc[-1]
    price = _num(last["Close"])
    previous = _num(df["Close"].iloc[-2]) if len(df) >= 2 else None
    change = pct = None
    if price is not None and previous not in (None, 0):
        change = price - previous
        pct = change / previous * 100
    return Quote(
        symbol=result.symbol,
        name=name or catalog.name_for(result.symbol) or result.symbol,
        currency=catalog.currency_symbol(result.symbol),
        price=price, previous_close=previous, change=change, change_pct=pct,
        open=_num(last["Open"]), high=_num(last["High"]), low=_num(last["Low"]),
        volume=_num(last["Volume"]), as_of=result.as_of, is_sample=result.is_sample,
    )


def get_quotes(symbols, mode=LIVE, fallback=True):
    """Quotes for several symbols at once. Returns {symbol: (Quote or None, DataResult)}."""
    symbols = [normalize_symbol(s) for s in symbols]

    def one(sym):
        try:
            result = get_recent_history(sym, mode, fallback)
        except Exception as exc:  # last line of defence: never crash the page
            result = _error(sym, "1d", "provider", f"{MSG_PROVIDER} ({type(exc).__name__})")
        return sym, (build_quote(result, get_company_name(sym, mode) if result.ok else None), result)

    if not symbols:
        return {}
    with ThreadPoolExecutor(max_workers=min(8, len(symbols))) as pool:
        return dict(pool.map(one, symbols))


# ----------------------------------------------------------------------
# Searching
# ----------------------------------------------------------------------
def _yahoo_search(query, limit):
    """Optional extra: ask Yahoo for matching companies. Silent on any problem."""
    try:
        import yfinance as yf
        quotes = yf.Search(query, max_results=limit).quotes or []
    except Exception:
        return []
    found = []
    for item in quotes:
        symbol = item.get("symbol")
        kind = str(item.get("quoteType", "")).upper()
        if symbol and kind in ("EQUITY", "ETF", "INDEX"):
            name = item.get("longname") or item.get("shortname") or symbol
            found.append(SearchResult(symbol.upper(), name, "yahoo"))
    return found


def search_stocks(query, mode=LIVE, limit=10):
    """Find stocks by company name or ticker symbol."""
    query = (query or "").strip()
    if not query:
        return []
    results = catalog.search_catalog(query, limit)
    if mode == LIVE and len(results) < 3 and len(query) >= 2 and check_connection():
        have = {r.symbol for r in results}
        results += [r for r in _yahoo_search(query, 6) if r.symbol not in have]
    symbol = normalize_symbol(query)
    if catalog.looks_like_ticker(symbol) and symbol not in {r.symbol for r in results}:
        if mode == LIVE:   # sample mode only knows the built-in symbols
            results.append(SearchResult(symbol, "Use this ticker", "ticker"))
    return results[:limit + 2]
