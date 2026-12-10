"""
charts.py
---------
All Plotly charts (dark theme). Every function returns a Plotly Figure.
Charts are interactive: hover for date and price, zoom, pan and reset.
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

GREEN = "#00C087"
RED = "#FF5C5C"
BLUE = "#4C8DFF"
ORANGE = "#F5A623"
PURPLE = "#B28DFF"
BG = "#0B0F19"
GRID = "#1F2937"
TEXT = "#E5E7EB"
MUTED = "#8B95A7"
PALETTE = [BLUE, ORANGE, GREEN, PURPLE, "#FF6FB5", "#2DD4BF", "#FACC15", "#F87171"]
SMA_COLORS = {20: ORANGE, 50: PURPLE, 200: "#FACC15"}


def _apply_style(fig, title, height):
    fig.update_layout(
        template="plotly_dark", paper_bgcolor=BG, plot_bgcolor=BG, height=height,
        margin=dict(l=10, r=10, t=60, b=10),
        title=dict(text=title, x=0.01, font=dict(size=16, color=TEXT)),
        hovermode="x unified",
        legend=dict(orientation="h", x=1, xanchor="right", y=1.02, yanchor="bottom"),
        font=dict(family="Segoe UI, Arial, sans-serif", color=TEXT),
    )
    fig.update_xaxes(showgrid=False, linecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zeroline=False)
    return fig


def _watermark(fig):
    """Big faint label on charts that use sample data."""
    fig.add_annotation(text="SAMPLE DATA", xref="paper", yref="paper", x=0.5, y=0.5,
                       showarrow=False, font=dict(size=54, color="rgba(255,255,255,0.08)"))
    return fig


def _rangebreaks(df, intraday):
    """Hide weekends (and overnight gaps for intraday charts) so lines are not stretched."""
    breaks = [dict(bounds=["sat", "mon"])]
    if intraday and len(df) > 2:
        hours = df.index.hour + df.index.minute / 60.0
        step = df.index.to_series().diff().dropna().median().total_seconds() / 3600.0
        opens, closes = float(hours.min()), float(hours.max()) + step
        if 0 <= opens < closes <= 24:
            breaks.append(dict(bounds=[closes, opens], pattern="hour"))
    return breaks


def empty_figure(message="No data to show", height=360):
    fig = go.Figure()
    fig.add_annotation(text=message, xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False,
                       font=dict(size=16, color=MUTED))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _apply_style(fig, "", height)


def price_chart(df, symbol, currency="", chart_type="Line", smas=None, show_volume=False,
                intraday=False, sample=False, height=560):
    """Line or candlestick chart, optional moving averages and volume bars.

    `smas` is a dict like {20: Series, 50: Series} aligned with df.
    """
    if df is None or df.empty:
        return empty_figure("No price data available for this period")
    with_volume = bool(show_volume and df["Volume"].fillna(0).sum() > 0)
    rows = 2 if with_volume else 1
    fig = make_subplots(rows=rows, cols=1, shared_xaxes=True, vertical_spacing=0.03,
                        row_heights=[0.75, 0.25] if with_volume else [1.0])
    date_format = "%d %b %Y, %H:%M" if intraday else "%d %b %Y"

    if chart_type == "Candlestick":
        data = df.dropna(subset=["Open", "High", "Low", "Close"])
        fig.add_trace(go.Candlestick(
            x=data.index, open=data["Open"], high=data["High"], low=data["Low"], close=data["Close"],
            name=symbol, increasing_line_color=GREEN, decreasing_line_color=RED,
            increasing_fillcolor=GREEN, decreasing_fillcolor=RED), row=1, col=1)
        fig.update_xaxes(rangeslider_visible=False)
    else:
        rising = df["Close"].iloc[-1] >= df["Close"].iloc[0]
        fig.add_trace(go.Scatter(
            x=df.index, y=df["Close"], mode="lines", name=symbol,
            line=dict(color=GREEN if rising else RED, width=2),
            hovertemplate=f"Close: {currency}%{{y:,.2f}}<extra></extra>"), row=1, col=1)

    if smas and not intraday:
        for window, series in smas.items():
            series = series.reindex(df.index)
            if series.notna().sum() == 0:
                continue
            fig.add_trace(go.Scatter(
                x=df.index, y=series, mode="lines", name=f"SMA {window}",
                line=dict(color=SMA_COLORS.get(window, MUTED), width=1.4, dash="dot"),
                hovertemplate=f"SMA {window}: {currency}%{{y:,.2f}}<extra></extra>"), row=1, col=1)

    if with_volume:
        colors = [GREEN if c >= o else RED for o, c in zip(df["Open"].fillna(df["Close"]), df["Close"])]
        fig.add_trace(go.Bar(x=df.index, y=df["Volume"], name="Volume", marker_color=colors,
                             opacity=0.6, hovertemplate="Volume: %{y:,.0f}<extra></extra>"),
                      row=2, col=1)
        fig.update_yaxes(title_text="Volume", row=2, col=1)

    title = f"{symbol} - {chart_type.lower()} chart" + ("  (SAMPLE DATA)" if sample else "")
    _apply_style(fig, title, height)
    fig.update_xaxes(rangebreaks=_rangebreaks(df, intraday), hoverformat=date_format)
    fig.update_yaxes(tickprefix=currency, row=1, col=1)
    return _watermark(fig) if sample else fig


def comparison_chart(series_map, percent=True, currency_note="", sample=False, height=520, title=None):
    """Several price lines in one chart. With percent=True each line starts at 0%."""
    fig = go.Figure()
    for i, (name, close) in enumerate(series_map.items()):
        close = close.dropna()
        if close.empty:
            continue
        y = (close / close.iloc[0] - 1) * 100 if percent else close
        template = f"{name}: %{{y:+.2f}}%<extra></extra>" if percent else f"{name}: %{{y:,.2f}}<extra></extra>"
        fig.add_trace(go.Scatter(x=close.index, y=y, mode="lines", name=name, connectgaps=True,
                                 line=dict(color=PALETTE[i % len(PALETTE)], width=2),
                                 hovertemplate=template))
    if not fig.data:
        return empty_figure("No data available to compare")
    if percent:
        fig.add_hline(y=0, line_color=MUTED, line_dash="dash", line_width=1)
        fig.update_yaxes(ticksuffix="%")
    heading = title or ("Percentage change since the start of the period" if percent
                        else f"Price comparison {currency_note}".strip())
    if sample:
        heading += "  (SAMPLE DATA)"
    _apply_style(fig, heading, height)
    fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])], hoverformat="%d %b %Y")
    return _watermark(fig) if sample else fig


def daily_change_chart(df, sample=False, height=300):
    """Bars showing each day's percentage change (green up, red down)."""
    if df is None or len(df) < 2:
        return empty_figure("Not enough data for daily changes", height)
    changes = (df["Close"].pct_change() * 100).dropna()
    fig = go.Figure(go.Bar(
        x=changes.index, y=changes, marker_color=[GREEN if v >= 0 else RED for v in changes],
        hovertemplate="Daily change: %{y:+.2f}%<extra></extra>", name="Daily change"))
    _apply_style(fig, "Daily % change" + ("  (SAMPLE DATA)" if sample else ""), height)
    fig.update_yaxes(ticksuffix="%")
    fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])], hoverformat="%d %b %Y")
    fig.update_layout(showlegend=False)
    return _watermark(fig) if sample else fig


def sparkline(close, height=70):
    """A tiny trend line for the index cards."""
    close = close.dropna()
    if len(close) < 2:
        return empty_figure("", height)
    color = GREEN if close.iloc[-1] >= close.iloc[0] else RED
    fig = go.Figure(go.Scatter(x=close.index, y=close, mode="lines", line=dict(color=color, width=2),
                               hoverinfo="skip"))
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      height=height, margin=dict(l=0, r=0, t=0, b=0), showlegend=False,
                      xaxis=dict(visible=False), yaxis=dict(visible=False))
    return fig
