"""
market_analysis.py
------------------
Simple, honest calculations on PAST prices: moving averages, daily percentage
changes, performance summaries and a plain-English description of the trend.

Nothing here predicts the future.
"""

import pandas as pd

PERIODS = ["1D", "1W", "1M", "3M", "6M", "1Y"]
PERIOD_DAYS = {"1D": 1, "1W": 7, "1M": 30, "3M": 91, "6M": 182, "1Y": 365}
SMA_WINDOWS = (20, 50, 200)

DISCLAIMER = ("This information describes past prices only. It is not a prediction, "
              "and past performance does not guarantee future results. It is not financial advice.")


def slice_period(df, period):
    """The part of a daily price table that falls inside the chosen period."""
    if df is None or df.empty:
        return df
    cutoff = df.index[-1] - pd.Timedelta(days=PERIOD_DAYS[period])
    out = df[df.index >= cutoff]
    if len(out) < 2 and len(df) >= 2:
        out = df.iloc[-2:]
    return out


def add_sma(df, windows=SMA_WINDOWS):
    """Add 'SMA 20', 'SMA 50' ... columns (simple moving average of the closing price)."""
    out = df.copy()
    for window in windows:
        out[f"SMA {window}"] = out["Close"].rolling(window=window, min_periods=window).mean()
    return out


def daily_changes(df):
    """Day-to-day percentage change of the closing price."""
    if df is None or len(df) < 2:
        return pd.Series(dtype="float64")
    return (df["Close"].pct_change() * 100).dropna()


def max_drawdown(close):
    """Biggest fall (in %) from a previous high to a later low."""
    if close is None or len(close) < 2:
        return None
    running_peak = close.cummax()
    return float(((close / running_peak - 1) * 100).min())


def performance_summary(df):
    """Key historical figures for a price table. Returns None if there is too little data."""
    if df is None or len(df) < 2:
        return None
    close = df["Close"]
    changes = daily_changes(df)
    first, last = float(close.iloc[0]), float(close.iloc[-1])
    summary = {
        "start_date": df.index[0], "end_date": df.index[-1],
        "start_price": first, "end_price": last,
        "change": last - first,
        "return_pct": (last / first - 1) * 100 if first else None,
        "high": float(df["High"].max()) if df["High"].notna().any() else float(close.max()),
        "low": float(df["Low"].min()) if df["Low"].notna().any() else float(close.min()),
        "n_points": int(len(df)),
        "avg_daily_pct": float(changes.mean()) if len(changes) else None,
        "volatility_pct": float(changes.std()) if len(changes) > 1 else None,
        "positive_days": int((changes > 0).sum()),
        "negative_days": int((changes < 0).sum()),
        "best_day": (changes.idxmax(), float(changes.max())) if len(changes) else None,
        "worst_day": (changes.idxmin(), float(changes.min())) if len(changes) else None,
        "max_drawdown_pct": max_drawdown(close),
    }
    return summary


def describe_trend(df):
    """Describe the recent trend using the 20-day and 50-day moving averages.

    Returns (label, explanation). `df` should hold the full daily history so the
    averages have enough data.
    """
    if df is None or len(df) < 20:
        return "Not enough data", "At least 20 trading days of prices are needed to describe a trend."
    with_sma = add_sma(df, (20, 50))
    last = with_sma.iloc[-1]
    price, sma20, sma50 = last["Close"], last["SMA 20"], last["SMA 50"]
    if pd.isna(sma50):
        if price > sma20:
            return "Slightly upward", "The latest price is above its 20-day average."
        return "Slightly downward", "The latest price is below its 20-day average."
    if price > sma20 > sma50:
        return "Upward trend", ("The latest price is above its 20-day average, and the 20-day average "
                                "is above the 50-day average.")
    if price < sma20 < sma50:
        return "Downward trend", ("The latest price is below its 20-day average, and the 20-day average "
                                  "is below the 50-day average.")
    return "Mixed / sideways", ("The price and its 20-day and 50-day averages are not lined up in one "
                                "direction, so there is no clear trend.")


def comparison_table(frames):
    """One row per symbol: start, end, % return, high, low and volatility."""
    rows = []
    for symbol, df in frames.items():
        summary = performance_summary(df)
        if summary is None:
            continue
        rows.append({
            "Symbol": symbol,
            "Start price": summary["start_price"],
            "End price": summary["end_price"],
            "Return %": summary["return_pct"],
            "High": summary["high"],
            "Low": summary["low"],
            "Volatility %": summary["volatility_pct"],
        })
    return pd.DataFrame(rows)


def normalize_to_percent(close):
    """Closing prices as % change since the first point (so different stocks are comparable)."""
    close = close.dropna()
    if close.empty or close.iloc[0] == 0:
        return close
    return (close / close.iloc[0] - 1) * 100


def summarize_moves(named_changes):
    """A one-paragraph market summary from [(name, percent_change), ...]."""
    valid = [(n, p) for n, p in named_changes if p is not None and p == p]
    if not valid:
        return "Market data is not available right now."
    up = sum(1 for _, p in valid if p > 0)
    down = sum(1 for _, p in valid if p < 0)
    best = max(valid, key=lambda item: item[1])
    worst = min(valid, key=lambda item: item[1])
    text = f"{up} of {len(valid)} tracked markets are higher than their previous close and {down} are lower."
    if len(valid) > 1:
        text += (f" The strongest is {best[0]} ({best[1]:+.2f}%) and the weakest is "
                 f"{worst[0]} ({worst[1]:+.2f}%).")
    return text
