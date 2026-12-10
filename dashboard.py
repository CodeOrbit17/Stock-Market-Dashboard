"""
dashboard.py
------------
The pages of the Streamlit user interface: sidebar, Market Overview,
Stock Details, Compare Stocks, Watchlist, Market Analysis and Help.
"""

import html
from dataclasses import dataclass

import pandas as pd
import streamlit as st

import catalog
import charts
import market_analysis as ma
import stock_data as sd
import utils as u
import watchlist as wl
from compat import stretch

PAGE_LABELS = {
    "overview": "\U0001F4CA  Market Overview",
    "details": "\U0001F50E  Stock Details",
    "compare": "\u2696\uFE0F  Compare Stocks",
    "watchlist": "\u2B50  Watchlist",
    "analysis": "\U0001F4C8  Market Analysis",
    "help": "\u2139\uFE0F  About & Help",
}
MODE_LABELS = ["Live data (Yahoo Finance)", "Sample demo data (not real prices)"]
DEFAULT_SYMBOL = "AAPL"
CHART_CONFIG = {"displayModeBar": True, "displaylogo": False}
NO_BAR = {"displayModeBar": False}


@dataclass
class Settings:
    mode: str
    fallback: bool


def settings_from_state():
    label = st.session_state.get("data_mode_label", MODE_LABELS[0])
    mode = sd.SAMPLE if label == MODE_LABELS[1] else sd.LIVE
    return Settings(mode, bool(st.session_state.get("fallback", True)))


def show_chart(fig, key, config=None):
    st.plotly_chart(fig, key=key, config=config or CHART_CONFIG, theme=None, **stretch(st.plotly_chart))


# ======================================================================
# Small HTML building blocks (all text is escaped)
# ======================================================================
def esc(value):
    return html.escape(str(value))


def card(label, value, sub="", tone="flat"):
    sub_html = f'<div class="metric-sub {tone}">{esc(sub)}</div>' if sub else ""
    value_class = "metric-value muted-value" if value == u.UNAVAILABLE else "metric-value"
    return (f'<div class="metric-card"><div class="metric-label">{esc(label)}</div>'
            f'<div class="{value_class}">{esc(value)}</div>{sub_html}</div>')


def show_cards(items):
    """items = [(label, value, sub, tone), ...] shown side by side."""
    columns = st.columns(len(items))
    for column, item in zip(columns, items):
        with column:
            st.markdown(card(*item), unsafe_allow_html=True)


def html_table(headers, rows, aligns=None):
    """rows = list of lists of HTML strings (build cells with td_* helpers)."""
    aligns = aligns or ["left"] * len(headers)
    head = "".join(f'<th style="text-align:{a}">{esc(h)}</th>' for h, a in zip(headers, aligns))
    body = ""
    for row in rows:
        body += "<tr>" + "".join(f'<td style="text-align:{a}">{cell}</td>'
                                 for cell, a in zip(row, aligns)) + "</tr>"
    return f'<table class="data-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def td_change(change, pct, currency=""):
    tone = u.tone(pct if u.is_missing(change) else change)
    return f'<span class="{tone}">{esc(u.change_line(change, pct, currency))}</span>'


def td_pct(pct):
    return f'<span class="{u.tone(pct)}">{esc(u.arrow(pct))} {esc(u.fmt_pct(pct))}</span>' \
        if not u.is_missing(pct) else f'<span class="muted">{u.UNAVAILABLE}</span>'


def header(title, subtitle=""):
    st.markdown(f'<div class="page-title">{esc(title)}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="page-subtitle">{esc(subtitle)}</div>', unsafe_allow_html=True)


def section(title):
    st.markdown(f'<div class="section-title">{esc(title)}</div>', unsafe_allow_html=True)


def banner(results):
    """Always tell the user where the numbers come from and how fresh they are."""
    results = [r for r in results if r is not None and r.ok]
    if not results:
        return
    samples = [r for r in results if r.is_sample]
    if samples:
        reason = next((r.note for r in samples if r.note), "")
        st.warning("**SAMPLE DATA - these are NOT real market prices.** "
                   "They are artificial numbers for demonstration only. "
                   + (reason or ""), icon="\u26A0\uFE0F")
    live = [r for r in results if not r.is_sample]
    if live:
        retrieved = max(r.fetched_at for r in live)
        st.markdown(
            f'<div class="source-line">Source: Yahoo Finance (via yfinance) &middot; '
            f'<b>Delayed / latest available data, not real-time</b> &middot; '
            f'Retrieved {esc(u.fmt_datetime(retrieved))} (your computer\'s time)</div>',
            unsafe_allow_html=True)
    elif samples:
        st.markdown(f'<div class="source-line">Generated {esc(u.fmt_datetime(samples[0].fetched_at))} '
                    f'&middot; sample numbers, not from any market</div>', unsafe_allow_html=True)


def show_error(result, hint=True):
    if result is None or result.ok:
        return
    if result.error_code == "offline":
        st.error(f"**No connection.** {result.message}", icon="\U0001F4E1")
        if hint:
            st.caption("Tip: you can switch to 'Sample demo data' in the sidebar to explore the "
                       "dashboard without internet.")
    elif result.error_code == "invalid_symbol":
        st.error(result.message, icon="\u2753")
    else:
        st.warning(result.message, icon="\u26A0\uFE0F")


def name_of(symbol, s):
    return sd.get_company_name(symbol, s.mode)


# ======================================================================
# Callbacks (run before the page is redrawn)
# ======================================================================
def go_to_symbol(symbol, page="details"):
    st.session_state["symbol"] = symbol
    st.session_state["nav"] = PAGE_LABELS[page]


def cb_open_overview_pick():
    go_to_symbol(st.session_state.get("overview_pick", DEFAULT_SYMBOL))


def cb_add_watchlist(symbol, name):
    ok, message = wl.add_to_watchlist(symbol, name)
    st.toast(message, icon="\u2705" if ok else "\u26A0\uFE0F")


def cb_remove_watchlist(symbol):
    ok, message = wl.remove_from_watchlist(symbol)
    st.toast(message, icon="\u2705" if ok else "\u26A0\uFE0F")


def cb_add_typed_watchlist():
    s = settings_from_state()
    typed = catalog.normalize_symbol(st.session_state.get("wl_typed", ""))
    chosen = st.session_state.get("wl_pick")
    symbol = typed or chosen
    if not symbol or not catalog.looks_like_ticker(symbol):
        st.toast("Please enter a valid symbol, for example AAPL or INFY.NS.", icon="\u26A0\uFE0F")
        return
    if s.mode == sd.SAMPLE and not catalog.is_known(symbol):
        st.toast(f"{symbol} is not available in sample demo mode.", icon="\u26A0\uFE0F")
        return
    result = sd.get_recent_history(symbol, s.mode, s.fallback)
    if not result.ok and result.error_code == "invalid_symbol":
        st.toast(f"'{symbol}' was not found. Please check the symbol.", icon="\u274C")
        return
    ok, message = wl.add_to_watchlist(symbol, sd.get_company_name(symbol, s.mode))
    st.toast(message, icon="\u2705" if ok else "\u26A0\uFE0F")
    if ok:
        st.session_state["wl_typed"] = ""


def cb_add_compare():
    s = settings_from_state()
    symbol = catalog.normalize_symbol(st.session_state.get("compare_custom", ""))
    if not catalog.looks_like_ticker(symbol):
        st.toast("Please enter a valid symbol, for example NFLX or WIPRO.NS.", icon="\u26A0\uFE0F")
        return
    if s.mode == sd.SAMPLE and not catalog.is_known(symbol):
        st.toast(f"{symbol} is not available in sample demo mode.", icon="\u26A0\uFE0F")
        return
    custom = st.session_state.setdefault("custom_compare", [])
    if symbol not in custom and not catalog.is_known(symbol):
        custom.append(symbol)
    chosen = st.session_state.setdefault("compare_symbols", [])
    if symbol not in chosen:
        chosen.append(symbol)
    st.session_state["compare_custom"] = ""


# ======================================================================
# Sidebar
# ======================================================================
def render_sidebar():
    """Draws the sidebar and returns the current Settings."""
    ss = st.session_state
    ss.setdefault("symbol", DEFAULT_SYMBOL)
    ss.setdefault("nav", PAGE_LABELS["overview"])
    ss.setdefault("data_mode_label", MODE_LABELS[0])
    ss.setdefault("fallback", True)
    s = settings_from_state()

    with st.sidebar:
        st.markdown('<div class="brand">\U0001F4C8 Stock Market<br><span>Dashboard</span></div>',
                    unsafe_allow_html=True)
        st.radio("Navigation", list(PAGE_LABELS.values()), key="nav", label_visibility="collapsed")
        st.divider()

        st.markdown("**Search for a stock**")
        query = st.text_input("Search by company name or ticker", key="search_query",
                              placeholder="e.g. Apple, TCS, MSFT, RELIANCE.NS",
                              label_visibility="collapsed")
        names = {sym: name for name, sym, _ in catalog.POPULAR_STOCKS}
        if query.strip():
            results = sd.search_stocks(query, s.mode)
            options = [r.symbol for r in results]
            names.update({r.symbol: r.name for r in results})
            if not options:
                st.caption("No match found. Try a ticker such as MSFT or RELIANCE.NS.")
        else:
            options = [sym for _, sym, _ in catalog.POPULAR_STOCKS]
            if ss["symbol"] not in options:
                options.insert(0, ss["symbol"])
        if options:
            current = ss["symbol"]
            index = options.index(current) if current in options else 0
            chosen = st.selectbox(
                "Select a stock", options, index=index, label_visibility="collapsed",
                format_func=lambda sym: f"{names.get(sym) or catalog.name_for(sym) or sym}  -  {sym}")
            if chosen != current:
                ss["symbol"] = chosen
        st.caption(f"Selected: **{ss['symbol']}**")
        st.divider()

        st.markdown("**Data settings**")
        st.radio("Data source", MODE_LABELS, key="data_mode_label", label_visibility="collapsed")
        st.checkbox("If live data is unavailable, show clearly labelled sample data",
                    key="fallback")
        st.button("\U0001F504 Refresh data", on_click=sd.clear_cache, key="refresh_btn",
                  help="Clears stored results and downloads fresh data.", **stretch(st.button))
        st.caption("Prices come from Yahoo Finance and may be delayed. Not financial advice.")
    return settings_from_state()


# ======================================================================
# Page: Market Overview
# ======================================================================
def render_overview(s):
    header("Stock Market Dashboard", "A quick look at major markets and popular stocks")
    index_symbols = [sym for _, sym in catalog.INDICES]
    with st.spinner("Loading market data..."):
        index_quotes = sd.get_quotes(index_symbols, s.mode, s.fallback)
        stock_quotes = sd.get_quotes(catalog.HEADLINE_SYMBOLS, s.mode, s.fallback)

    all_results = [r for _, r in index_quotes.values()] + [r for _, r in stock_quotes.values()]
    banner(all_results)
    failed = [r for r in all_results if not r.ok]
    if failed and len(failed) == len(all_results):
        show_error(failed[0])

    section("Major market indices")
    columns = st.columns(len(catalog.INDICES))
    for column, (name, symbol) in zip(columns, catalog.INDICES):
        quote, result = index_quotes[symbol]
        with column:
            if quote is None:
                st.markdown(card(name, u.UNAVAILABLE, "Data could not be loaded", "muted"),
                            unsafe_allow_html=True)
                continue
            st.markdown(card(name, u.fmt_number(quote.price),
                             u.change_line(quote.change, quote.change_pct),
                             u.tone(quote.change)), unsafe_allow_html=True)
            show_chart(charts.sparkline(result.df["Close"]), f"spark_{symbol}", NO_BAR)

    section("Market summary")
    moves = [(name, index_quotes[sym][0].change_pct) for name, sym in catalog.INDICES
             if index_quotes[sym][0] is not None]
    st.markdown(f'<div class="summary-box">{esc(ma.summarize_moves(moves))}'
                f'<br><span class="muted">Indices trade on different calendars, so their latest data '
                f'dates can differ.</span></div>', unsafe_allow_html=True)

    rows = []
    for name, symbol in catalog.INDICES:
        quote, result = index_quotes[symbol]
        if quote is None:
            rows.append([esc(name), '<span class="muted">Unavailable</span>', "", "", ""])
        else:
            rows.append([esc(name), esc(u.fmt_number(quote.price)),
                         td_change(quote.change, quote.change_pct), td_pct(quote.change_pct),
                         esc(u.fmt_date(quote.as_of)) + (" (sample)" if quote.is_sample else "")])
    st.markdown(html_table(["Index", "Latest value", "Change", "% Change", "Data as of"], rows,
                           ["left", "right", "right", "right", "right"]), unsafe_allow_html=True)

    series = {name: index_quotes[sym][1].df["Close"] for name, sym in catalog.INDICES
              if index_quotes[sym][1].ok}
    if len(series) >= 1:
        section("Indices over the last month")
        sample = any(index_quotes[sym][1].is_sample for _, sym in catalog.INDICES)
        show_chart(charts.comparison_chart(series, percent=True, sample=sample, height=420,
                                           title="Indices: % change over the last month"
                                           + ("  (SAMPLE DATA)" if sample else "")),
                   "overview_indices")

    section("Popular stocks")
    rows, movers = [], []
    for symbol in catalog.HEADLINE_SYMBOLS:
        quote, result = stock_quotes[symbol]
        name = catalog.name_for(symbol) or symbol
        if quote is None:
            rows.append([esc(name), esc(symbol), '<span class="muted">Unavailable</span>', "", "", ""])
            continue
        movers.append((name, symbol, quote.change_pct))
        rows.append([esc(name), esc(symbol), esc(u.fmt_price(quote.price, quote.currency)),
                     td_change(quote.change, None, quote.currency), td_pct(quote.change_pct),
                     esc(u.fmt_volume(quote.volume))])
    st.markdown(html_table(["Company", "Symbol", "Latest price", "Change", "% Change", "Volume"], rows,
                           ["left", "left", "right", "right", "right", "right"]), unsafe_allow_html=True)

    movers = [m for m in movers if not u.is_missing(m[2])]
    if movers:
        movers.sort(key=lambda m: m[2], reverse=True)
        left, right = st.columns(2)
        with left:
            st.markdown("**Top gainers**")
            for name, symbol, pct in movers[:3]:
                st.markdown(f'<span class="{u.tone(pct)}">{u.arrow(pct)} {esc(name)} ({esc(symbol)}) '
                            f'{esc(u.fmt_pct(pct))}</span>', unsafe_allow_html=True)
        with right:
            st.markdown("**Top losers**")
            for name, symbol, pct in movers[::-1][:3]:
                st.markdown(f'<span class="{u.tone(pct)}">{u.arrow(pct)} {esc(name)} ({esc(symbol)}) '
                            f'{esc(u.fmt_pct(pct))}</span>', unsafe_allow_html=True)

    st.write("")
    pick_col, button_col = st.columns([3, 1])
    with pick_col:
        st.selectbox("Open a stock in detail", catalog.HEADLINE_SYMBOLS, key="overview_pick",
                            format_func=lambda sym: f"{catalog.name_for(sym)}  -  {sym}")
    with button_col:
        st.write("")
        st.button("Open details", on_click=cb_open_overview_pick, key="overview_open",
                  type="primary", **stretch(st.button))


# ======================================================================
# Page: Stock Details
# ======================================================================
def render_stock_details(s):
    symbol = st.session_state["symbol"]
    with st.spinner(f"Loading {symbol}..."):
        daily = sd.get_daily_history(symbol, s.mode, s.fallback)
    if not daily.ok:
        header("Stock Details", symbol)
        show_error(daily)
        st.caption("Pick another stock in the sidebar search box.")
        return

    with st.spinner("Loading company details..."):
        name = name_of(symbol, s)
    quote = sd.build_quote(daily, name)
    cur = quote.currency

    left, right = st.columns([4, 1])
    with left:
        st.markdown(f'<div class="stock-title">{esc(quote.name)} <span class="pill">{esc(symbol)}</span></div>',
                    unsafe_allow_html=True)
        tone = u.tone(quote.change)
        st.markdown(f'<div class="big-price">{esc(u.fmt_price(quote.price, cur))} '
                    f'<span class="{tone} big-change">{esc(u.change_line(quote.change, quote.change_pct, cur))}</span></div>',
                    unsafe_allow_html=True)
    with right:
        if wl.is_in_watchlist(symbol):
            st.button("\u2B50 In watchlist - remove", on_click=cb_remove_watchlist, args=(symbol,),
                      key="details_wl_remove", **stretch(st.button))
        else:
            st.button("\u2606 Add to watchlist", on_click=cb_add_watchlist, args=(symbol, quote.name),
                      key="details_wl_add", type="primary", **stretch(st.button))
    banner([daily])
    st.markdown(f'<div class="source-line">Latest data point: <b>{esc(u.fmt_date(quote.as_of))}</b> '
                f'&middot; Symbol: <b>{esc(symbol)}</b></div>', unsafe_allow_html=True)

    show_cards([
        ("Latest price", u.fmt_price(quote.price, cur), "", "flat"),
        ("Previous close", u.fmt_price(quote.previous_close, cur), "", "flat"),
        ("Daily change", u.fmt_change(quote.change, cur), "", u.tone(quote.change)),
        ("Change %", u.fmt_pct(quote.change_pct), "", u.tone(quote.change_pct)),
    ])
    show_cards([
        ("Open", u.fmt_price(quote.open, cur), "", "flat"),
        ("Day high", u.fmt_price(quote.high, cur), "", "flat"),
        ("Day low", u.fmt_price(quote.low, cur), "", "flat"),
        ("Volume", u.fmt_volume(quote.volume), "", "flat"),
    ])
    if u.is_missing(quote.volume) or quote.volume <= 0:
        st.caption("Trading volume is not provided for this symbol (this is normal for market indices).")

    section("Price chart")
    c1, c2, c3 = st.columns([3, 2, 3])
    with c1:
        period = st.radio("Time range", ma.PERIODS, index=2, horizontal=True, key="details_period")
    with c2:
        chart_type = st.radio("Chart type", ["Line", "Candlestick"], horizontal=True, key="details_type")
    with c3:
        smas_chosen = st.multiselect("Moving averages (daily views)", list(ma.SMA_WINDOWS),
                                     default=[20, 50], key="details_sma",
                                     format_func=lambda w: f"{w}-day average")
    show_volume = st.checkbox("Show trading volume", value=False, key="details_volume")

    intraday = period in sd.INTRADAY
    chart_result = daily
    smas = None
    if intraday:
        with st.spinner("Loading intraday prices..."):
            intraday_result = sd.get_intraday_history(symbol, period, s.mode, s.fallback)
        if intraday_result.ok:
            chart_result, chart_df = intraday_result, intraday_result.df
        else:
            st.info("Intraday prices are not available for this stock right now, so daily prices "
                    "for the last week are shown instead.")
            chart_df = ma.slice_period(daily.df, "1W")
            intraday = False
        if chart_result is not daily:
            banner([intraday_result])
    else:
        full = ma.add_sma(daily.df, ma.SMA_WINDOWS)
        chart_df = ma.slice_period(full, period)
        smas = {w: chart_df[f"SMA {w}"] for w in smas_chosen}
        if smas_chosen and all(chart_df[f"SMA {w}"].notna().sum() == 0 for w in smas_chosen):
            st.caption("Not enough history to draw the selected moving averages for this stock.")

    sample = daily.is_sample or chart_result.is_sample
    show_chart(charts.price_chart(chart_df, symbol, cur, chart_type, smas, show_volume,
                                  intraday=intraday, sample=sample), f"details_chart_{symbol}")
    st.caption("Hover over the chart to see the date and price. Drag to zoom, double-click to reset. "
               + ("Times are the exchange's local time." if intraday else ""))

    if period != "1D":
        summary = ma.performance_summary(ma.slice_period(daily.df, period))
        if summary:
            section(f"Performance over {period}")
            show_cards([
                (f"{period} return", u.fmt_pct(summary["return_pct"]),
                 f"{u.fmt_change(summary['change'], cur)}", u.tone(summary["return_pct"])),
                ("Period high", u.fmt_price(summary["high"], cur), "", "flat"),
                ("Period low", u.fmt_price(summary["low"], cur), "", "flat"),
                ("Biggest drop from a peak", u.fmt_pct(summary["max_drawdown_pct"]), "", "down"),
            ])
            st.caption(ma.DISCLAIMER)


# ======================================================================
# Page: Compare Stocks
# ======================================================================
def render_compare(s):
    header("Compare Stocks", "Put two or more stocks on one chart")
    ss = st.session_state
    base = [sym for _, sym, _ in catalog.POPULAR_STOCKS]
    ss.setdefault("custom_compare", [])
    if "compare_symbols" not in ss:
        first = ss["symbol"] if ss["symbol"] in base else "AAPL"
        ss["compare_symbols"] = [first, "MSFT" if first != "MSFT" else "GOOGL"]
    options = base + [c for c in ss["custom_compare"] if c not in base]
    options += [c for c in ss["compare_symbols"] if c not in options]

    selected = st.multiselect("Choose two or more stocks", options, key="compare_symbols",
                              format_func=lambda sym: f"{catalog.name_for(sym) or sym}  ({sym})")
    a, b = st.columns([3, 1])
    with a:
        st.text_input("Add another ticker (for example NFLX or WIPRO.NS)", key="compare_custom")
    with b:
        st.write("")
        st.write("")
        st.button("Add ticker", on_click=cb_add_compare, key="compare_add_btn", **stretch(st.button))

    c1, c2 = st.columns(2)
    with c1:
        period = st.radio("Time range", ["1W", "1M", "3M", "6M", "1Y"], index=3, horizontal=True,
                          key="compare_period")
    with c2:
        view = st.radio("Show as", ["Percentage change (best for comparing)", "Actual price"],
                        horizontal=True, key="compare_view")

    if len(selected) < 2:
        st.info("Please choose at least two stocks to compare.")
        return

    results, problems = {}, []
    with st.spinner("Loading price history..."):
        for symbol in selected:
            res = sd.get_daily_history(symbol, s.mode, s.fallback)
            if res.ok:
                results[symbol] = res
            else:
                problems.append(res)
    for res in problems:
        st.warning(f"**{res.symbol}**: {res.message}")
    if len(results) < 2:
        st.info("At least two stocks with available data are needed for a comparison.")
        return
    banner(list(results.values()))

    frames = {sym: ma.slice_period(res.df, period) for sym, res in results.items()}
    percent = view.startswith("Percentage")
    sample = any(r.is_sample for r in results.values())
    currencies = {catalog.currency_symbol(sym) for sym in results}
    if not percent and len(currencies) > 1:
        st.warning("These stocks are priced in different currencies, so actual prices are not "
                   "directly comparable. 'Percentage change' is usually the better choice.")
    show_chart(charts.comparison_chart({sym: f["Close"] for sym, f in frames.items()},
                                       percent=percent, sample=sample), "compare_chart")

    table = ma.comparison_table(frames)
    if not table.empty:
        section(f"Summary for the last {period}")
        rows = []
        for _, r in table.sort_values("Return %", ascending=False).iterrows():
            cur = catalog.currency_symbol(r["Symbol"])
            rows.append([esc(r["Symbol"]), esc(u.fmt_price(r["Start price"], cur)),
                         esc(u.fmt_price(r["End price"], cur)), td_pct(r["Return %"]),
                         esc(u.fmt_price(r["High"], cur)), esc(u.fmt_price(r["Low"], cur)),
                         esc(u.fmt_pct(r["Volatility %"]).lstrip("+"))])
        st.markdown(html_table(["Symbol", "Start", "End", "Return", "High", "Low", "Daily volatility"],
                               rows, ["left"] + ["right"] * 6), unsafe_allow_html=True)
        best, worst = table.loc[table["Return %"].idxmax()], table.loc[table["Return %"].idxmin()]
        st.markdown(f'<div class="summary-box">Over the last {esc(period)}, <b>{esc(best["Symbol"])}</b> had the '
                    f'highest return ({esc(u.fmt_pct(best["Return %"]))}) and <b>{esc(worst["Symbol"])}</b> had the '
                    f'lowest ({esc(u.fmt_pct(worst["Return %"]))}).<br><span class="muted">'
                    f'"Daily volatility" is how much the daily % change varies - higher means bumpier.'
                    f'</span></div>', unsafe_allow_html=True)
        st.caption(ma.DISCLAIMER)


# ======================================================================
# Page: Watchlist
# ======================================================================
def render_watchlist(s):
    header("Watchlist", "Stocks you want to keep an eye on (saved on this computer)")
    items = wl.load_watchlist()
    if wl.last_warning:
        st.warning(wl.last_warning)
        wl.last_warning = ""

    with st.expander("Add a stock", expanded=not items):
        a, b, c = st.columns([3, 3, 1])
        with a:
            st.selectbox("Pick a popular stock", [sym for _, sym, _ in catalog.POPULAR_STOCKS],
                         key="wl_pick", format_func=lambda sym: f"{catalog.name_for(sym)}  ({sym})")
        with b:
            st.text_input("...or type any ticker (this overrides the list)", key="wl_typed",
                          placeholder="e.g. NFLX or WIPRO.NS")
        with c:
            st.write("")
            st.write("")
            st.button("Add", on_click=cb_add_typed_watchlist, key="wl_add_btn", type="primary",
                      **stretch(st.button))

    if not items:
        st.info("Your watchlist is empty. Add a stock above, or use 'Add to watchlist' on the "
                "Stock Details page.")
        return

    with st.spinner("Loading watchlist prices..."):
        quotes = sd.get_quotes([i["symbol"] for i in items], s.mode, s.fallback)
    banner([r for _, r in quotes.values()])

    heads = st.columns([3, 2, 3, 1.3, 1.3])
    for col, text in zip(heads, ["Stock", "Latest price", "Change", "", ""]):
        col.markdown(f'<span class="muted">{esc(text)}</span>', unsafe_allow_html=True)
    for item in items:
        symbol = item["symbol"]
        quote, result = quotes.get(symbol, (None, None))
        name = (quote.name if quote else None) or item["name"]
        c1, c2, c3, c4, c5 = st.columns([3, 2, 3, 1.3, 1.3])
        c1.markdown(f'**{esc(name)}**<br><span class="muted">{esc(symbol)}</span>', unsafe_allow_html=True)
        if quote is None:
            c2.markdown('<span class="muted">Unavailable</span>', unsafe_allow_html=True)
            c3.markdown(f'<span class="muted">{esc(result.message if result else "")}</span>',
                        unsafe_allow_html=True)
        else:
            c2.markdown(esc(u.fmt_price(quote.price, quote.currency)))
            c3.markdown(td_change(quote.change, quote.change_pct, quote.currency), unsafe_allow_html=True)
        c4.button("View", key=f"wl_view_{symbol}", on_click=go_to_symbol, args=(symbol,),
                  **stretch(st.button))
        c5.button("Remove", key=f"wl_rm_{symbol}", on_click=cb_remove_watchlist, args=(symbol,),
                  **stretch(st.button))
    st.caption(f"{len(items)} stock(s) saved in data/watchlist.json")


# ======================================================================
# Page: Market Analysis
# ======================================================================
def render_analysis(s):
    symbol = st.session_state["symbol"]
    header("Market Analysis", "Moving averages, daily changes and historical performance")
    with st.spinner(f"Loading {symbol}..."):
        daily = sd.get_daily_history(symbol, s.mode, s.fallback)
    if not daily.ok:
        show_error(daily)
        st.caption("Pick another stock in the sidebar search box.")
        return
    name = name_of(symbol, s)
    cur = catalog.currency_symbol(symbol)
    st.markdown(f'<div class="stock-title">{esc(name)} <span class="pill">{esc(symbol)}</span></div>',
                unsafe_allow_html=True)
    banner([daily])

    c1, c2 = st.columns([2, 3])
    with c1:
        period = st.radio("Time range", ["1M", "3M", "6M", "1Y"], index=1, horizontal=True,
                          key="analysis_period")
    with c2:
        windows = st.multiselect("Simple moving averages (SMA)", list(ma.SMA_WINDOWS), default=[20, 50],
                                 key="analysis_sma", format_func=lambda w: f"{w}-day")

    full = ma.add_sma(daily.df, ma.SMA_WINDOWS)
    view = ma.slice_period(full, period)
    smas = {w: view[f"SMA {w}"] for w in windows}
    show_chart(charts.price_chart(view, symbol, cur, "Line", smas, False, sample=daily.is_sample, height=480),
               f"analysis_price_{symbol}")
    st.caption("A simple moving average (SMA) is the average closing price over the last N trading "
               "days. It smooths out day-to-day noise.")

    summary = ma.performance_summary(ma.slice_period(daily.df, period))
    if summary is None:
        st.info("There is not enough data to summarise this period.")
        return

    section("Trend")
    label, explanation = ma.describe_trend(daily.df)
    tone = "up" if "Upward" in label or "upward" in label else "down" if "own" in label else "flat"
    st.markdown(f'<div class="summary-box"><b class="{tone}">{esc(label)}</b><br>{esc(explanation)}'
                f'<br><span class="muted">{esc(ma.DISCLAIMER)}</span></div>', unsafe_allow_html=True)

    section(f"Historical performance - last {period}")
    best_date, best_pct = summary["best_day"] or (None, None)
    worst_date, worst_pct = summary["worst_day"] or (None, None)
    show_cards([
        ("Total return", u.fmt_pct(summary["return_pct"]), u.fmt_change(summary["change"], cur),
         u.tone(summary["return_pct"])),
        ("Average daily change", u.fmt_pct(summary["avg_daily_pct"], 3), "", u.tone(summary["avg_daily_pct"])),
        ("Daily volatility", u.fmt_pct(summary["volatility_pct"]).lstrip("+"), "variation of daily changes", "flat"),
        ("Biggest drop from a peak", u.fmt_pct(summary["max_drawdown_pct"]), "", "down"),
    ])
    show_cards([
        ("Period high", u.fmt_price(summary["high"], cur), "", "flat"),
        ("Period low", u.fmt_price(summary["low"], cur), "", "flat"),
        ("Best day", u.fmt_pct(best_pct), u.fmt_date(best_date) if best_date is not None else "", "up"),
        ("Worst day", u.fmt_pct(worst_pct), u.fmt_date(worst_date) if worst_date is not None else "", "down"),
    ])
    st.caption(f"{summary['positive_days']} up days and {summary['negative_days']} down days "
               f"between {u.fmt_date(summary['start_date'])} and {u.fmt_date(summary['end_date'])}.")

    section("Daily percentage changes")
    show_chart(charts.daily_change_chart(ma.slice_period(daily.df, period), sample=daily.is_sample),
               f"analysis_daily_{symbol}")


# ======================================================================
# Page: About & Help
# ======================================================================
def render_help(s):
    header("About & Help", "How to use this dashboard and what the data means")
    st.markdown("""
**How to use it**
1. Use the **search box** in the sidebar to find a stock by company name or ticker, then pick it from the list.
2. Open **Stock Details** to see prices, key numbers and interactive charts.
3. Use **Compare Stocks** to see several stocks on one chart.
4. Save favourites in the **Watchlist** (kept on your computer, even after you close the app).
5. **Market Analysis** shows moving averages and a simple historical performance summary.

**Ticker tips**
- US stocks: `AAPL`, `MSFT`, `TSLA`
- Indian NSE stocks end with `.NS`: `RELIANCE.NS`, `TCS.NS`, `INFY.NS`
- Indian BSE stocks end with `.BO`: `RELIANCE.BO`
- Indices start with `^`: `^NSEI` (NIFTY 50), `^BSESN` (SENSEX), `^IXIC` (NASDAQ), `^GSPC` (S&P 500)

**About the data**
- Live prices come from **Yahoo Finance** through the free `yfinance` package.
- This data is **delayed or "latest available"** - it is **not real-time** and should not be used for trading.
- Every page shows the time the data was retrieved. Results are stored for a few minutes to avoid
  asking the internet too often; press **Refresh data** to download again.
- **Sample demo data** is made-up numbers for trying the app offline. It is always labelled as sample.

**Important**
- Charts and summaries describe the **past**. Nothing here predicts the future.
- This is an educational tool, **not financial advice**.
""")
    st.caption(f"Data mode: {'Sample demo' if s.mode == sd.SAMPLE else 'Live (Yahoo Finance)'}")


PAGES = {
    PAGE_LABELS["overview"]: render_overview,
    PAGE_LABELS["details"]: render_stock_details,
    PAGE_LABELS["compare"]: render_compare,
    PAGE_LABELS["watchlist"]: render_watchlist,
    PAGE_LABELS["analysis"]: render_analysis,
    PAGE_LABELS["help"]: render_help,
}
