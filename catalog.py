"""
catalog.py
----------
A built-in list of popular stocks and market indices, plus helpers for
searching it and for working out the currency symbol of a ticker.

Ticker notes (Yahoo Finance style):
  * US stocks use the plain symbol:            AAPL, MSFT, TSLA
  * NSE (India) stocks end with ".NS":          RELIANCE.NS, TCS.NS
  * BSE (India) stocks end with ".BO":          RELIANCE.BO
  * Indices start with "^":                     ^NSEI, ^GSPC
"""

import re
from collections import namedtuple

SearchResult = namedtuple("SearchResult", ["symbol", "name", "source"])

# (company name, ticker, extra words that should also find it)
POPULAR_STOCKS = [
    ("Apple Inc.", "AAPL", ""),
    ("Microsoft Corporation", "MSFT", ""),
    ("Alphabet Inc. (Google)", "GOOGL", "google alphabet"),
    ("Amazon.com, Inc.", "AMZN", ""),
    ("Tesla, Inc.", "TSLA", ""),
    ("Meta Platforms (Facebook)", "META", "facebook"),
    ("NVIDIA Corporation", "NVDA", ""),
    ("Netflix, Inc.", "NFLX", ""),
    ("Reliance Industries", "RELIANCE.NS", ""),
    ("Tata Consultancy Services (TCS)", "TCS.NS", "tata"),
    ("Infosys", "INFY.NS", ""),
    ("HDFC Bank", "HDFCBANK.NS", "hdfc"),
    ("ICICI Bank", "ICICIBANK.NS", "icici"),
    ("State Bank of India", "SBIN.NS", "sbi"),
    ("Wipro", "WIPRO.NS", ""),
    ("ITC Limited", "ITC.NS", ""),
    ("Bharti Airtel", "BHARTIARTL.NS", "airtel"),
    ("Larsen & Toubro", "LT.NS", "l&t"),
]

# (display name, ticker)
INDICES = [
    ("NIFTY 50", "^NSEI"),
    ("SENSEX", "^BSESN"),
    ("NASDAQ Composite", "^IXIC"),
    ("S&P 500", "^GSPC"),
]

# The 8 stocks named in the project brief, shown first on the Overview page.
HEADLINE_SYMBOLS = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "RELIANCE.NS", "TCS.NS", "INFY.NS"]

NAMES = {sym: name for name, sym, _ in POPULAR_STOCKS}
NAMES.update({sym: name for name, sym in INDICES})
_EXTRA_WORDS = {sym: extra for _, sym, extra in POPULAR_STOCKS}

_TICKER_RE = re.compile(r"^\^?[A-Z0-9][A-Z0-9.\-=&]{0,14}$")


def normalize_symbol(text):
    """Clean up what the user typed: remove spaces and use capital letters."""
    return (text or "").strip().upper().replace(" ", "")


def looks_like_ticker(text):
    """True if the text has the shape of a ticker symbol (it may still not exist)."""
    return bool(_TICKER_RE.match(normalize_symbol(text)))


def is_known(symbol):
    return normalize_symbol(symbol) in NAMES


def name_for(symbol):
    """The friendly name for a built-in symbol, or None."""
    return NAMES.get(normalize_symbol(symbol))


def currency_symbol(symbol):
    """Currency sign to show next to prices ('' when unknown or for indices)."""
    s = normalize_symbol(symbol)
    if s.startswith("^"):
        return ""  # index values are points, not money
    if s.endswith(".NS") or s.endswith(".BO"):
        return "\u20b9"
    if "." in s:
        return ""  # other exchanges: we do not guess the currency
    return "$"


def search_catalog(query, limit=10):
    """Search the built-in list by company name or ticker (not case-sensitive)."""
    q = (query or "").strip().lower()
    if not q:
        return []
    scored = []
    everything = [(n, s, e) for n, s, e in POPULAR_STOCKS] + [(n, s, "index") for n, s in INDICES]
    for name, symbol, extra in everything:
        n, s, e = name.lower(), symbol.lower(), extra.lower()
        if s == q:
            score = 0
        elif s.startswith(q):
            score = 1
        elif n.startswith(q):
            score = 2
        elif q in n or q in s or q in e:
            score = 3
        else:
            continue
        scored.append((score, name, symbol))
    scored.sort()
    return [SearchResult(sym, name, "catalog") for _, name, sym in scored[:limit]]
