"""
sample_data.py
--------------
SAMPLE DATA FOR DEMONSTRATION ONLY.

When the real data provider cannot be reached, or when the user switches to
"Sample demo data", the dashboard can show artificial price series made here.
They are produced by a seeded random walk. They are NOT real market prices,
they are NOT live, and the dashboard labels them as SAMPLE everywhere.
"""

import zlib

import numpy as np
import pandas as pd

from catalog import normalize_symbol

_PERIOD_DAYS = {"5d": 7, "1mo": 31, "3mo": 92, "6mo": 183, "1y": 366, "2y": 731}


def _seed(symbol):
    return zlib.crc32(normalize_symbol(symbol).encode("utf-8"))


def make_daily(symbol, n_days=520):
    """Artificial daily Open/High/Low/Close/Volume for roughly two years."""
    seed = _seed(symbol)
    rng = np.random.default_rng(seed)
    is_index = normalize_symbol(symbol).startswith("^")
    start = (5000 + seed % 55000) if is_index else (40 + seed % 1460)
    volatility = 0.009 + ((seed >> 8) % 100) / 12000.0   # about 0.9% - 1.7% per day
    returns = rng.normal(0.0003, volatility, n_days)
    close = start * np.exp(np.cumsum(returns))
    open_ = np.concatenate([[start], close[:-1]]) * (1 + rng.normal(0, 0.003, n_days))
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.004, n_days)))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.004, n_days)))
    volume = (rng.lognormal(mean=15.0, sigma=0.35, size=n_days)).astype("int64")
    if is_index:
        volume = np.zeros(n_days, dtype="int64")
    index = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=n_days)
    df = pd.DataFrame({"Open": open_, "High": high, "Low": low, "Close": close,
                       "Volume": volume}, index=index)
    return df.round({"Open": 2, "High": 2, "Low": 2, "Close": 2})


def make_intraday(symbol, days, minutes):
    """Artificial intraday bars (09:30-16:00) built to match the daily sample."""
    daily = make_daily(symbol).iloc[-days:]
    seed = _seed(symbol)
    bars = int(390 / minutes)
    frames = []
    for day, row in daily.iterrows():
        rng = np.random.default_rng(seed + int(day.strftime("%Y%m%d")))
        t = np.linspace(0, 1, bars + 1)
        noise = rng.normal(0, 0.0012, bars + 1).cumsum()
        bridge = noise - t * noise[-1]
        path = row["Open"] * (1 + (row["Close"] / row["Open"] - 1) * t + bridge)
        o, c = path[:-1], path[1:]
        h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.0004, bars)))
        l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.0004, bars)))
        vol = (rng.lognormal(10.5, 0.4, bars)).astype("int64")
        if normalize_symbol(symbol).startswith("^"):
            vol = np.zeros(bars, dtype="int64")
        idx = pd.date_range(day + pd.Timedelta(hours=9, minutes=30), periods=bars,
                            freq=f"{minutes}min")
        frames.append(pd.DataFrame({"Open": o, "High": h, "Low": l, "Close": c, "Volume": vol},
                                   index=idx))
    return pd.concat(frames).round({"Open": 2, "High": 2, "Low": 2, "Close": 2})


def make_history(symbol, yf_period, interval):
    """Sample data shaped like what the real provider returns for (period, interval)."""
    if interval == "1d":
        df = make_daily(symbol)
        days = _PERIOD_DAYS.get(yf_period, 731)
        cutoff = df.index[-1] - pd.Timedelta(days=days)
        return df[df.index >= cutoff]
    if interval == "5m":
        return make_intraday(symbol, 1, 5)
    return make_intraday(symbol, 5, 30)
