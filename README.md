# Stock Market Dashboard using Python

A modern dark-theme dashboard for exploring stock market information: major indices, stock search,
price charts, stock comparison, a watchlist and simple market analysis.

> **Important:** The prices shown are **delayed or "latest available"** data from Yahoo Finance.
> They are **not real-time**. The dashboard is for learning and information only and is
> **not financial advice**. Nothing in it predicts the future.

---

## 1. Project Introduction
This project is a web-style dashboard that runs on your own computer. You start it with one
double-click (`run.bat`), and it opens in your web browser. It is built with Python and Streamlit.

## 2. Project Objectives
- Show the state of major markets (NIFTY 50, SENSEX, NASDAQ, S&P 500) at a glance.
- Let you search for a company or ticker and see its key price numbers.
- Show interactive line and candlestick charts for different time ranges.
- Let you compare several stocks on one chart.
- Let you keep a personal watchlist that is saved on your computer.
- Explain past performance in simple words (moving averages, daily changes, summaries).
- Be honest about data: always say where it comes from, when it was retrieved, and never fake live prices.

## 3. Technologies Used
| Purpose | Technology |
|---|---|
| Language | Python 3 |
| Web interface | Streamlit |
| Data processing | Pandas, NumPy |
| Charts | Plotly (interactive) |
| Market data | yfinance (free Yahoo Finance data, no account or API key needed) |
| Local storage | JSON file (`data/watchlist.json`) |
| Tests | Python `unittest` + Streamlit's built-in app tester |

## 4. System Requirements
- Windows 10 or 11 (it also works on Mac and Linux).
- **Python 3.10 or newer** (tested with Python 3.12).
- Internet connection for live data and for installing libraries the first time.
- A modern web browser (Chrome, Edge, Firefox).

## 5. Features and Modules
**Dashboard Overview** - NIFTY 50, SENSEX, NASDAQ and S&P 500 cards with trend lines, a market summary,
a "data as of" table, an indices chart, popular stocks (Apple, Microsoft, Google, Amazon, Tesla,
Reliance, TCS, Infosys), top gainers and losers, and the time the data was retrieved.

**Stock Search** - Type a company name (`apple`) or ticker (`TSLA`, `RELIANCE.NS`) in the sidebar.
Built-in popular stocks are found instantly; any other ticker can be typed in.

**Stock Information** - Company name, symbol, latest price, previous close, daily change, % change,
open, high, low and volume. Missing values show "Not available" instead of crashing.

**Charts** - 1D, 1W, 1M, 3M, 6M and 1Y views, line or candlestick, optional volume bars and
moving averages. Hover to see date and price; drag to zoom.

**Compare Stocks** - Choose two or more stocks, see them on one chart (as % change or actual price)
with a summary table showing return, high, low and volatility.

**Watchlist** - Add or remove stocks. Saved in `data/watchlist.json` and still there after a restart.

**Market Analysis** - 20/50/200-day simple moving averages, daily % change bars, total return,
average daily change, volatility, best/worst day, biggest drop from a peak, and a plain-English trend description.

**Data safety** - Handles no internet, invalid symbols, missing data and provider limits with friendly
messages; shows loading spinners; stores results briefly (caching) to avoid repeated requests;
offers clearly labelled **sample data** if live data is unavailable.

| File | Job |
|---|---|
| `app.py` | Starts the app, loads the style, shows the sidebar and the chosen page |
| `dashboard.py` | All pages and the sidebar |
| `stock_data.py` | Gets data, caching, error handling, quotes, search |
| `charts.py` | All Plotly charts |
| `market_analysis.py` | Moving averages, performance summaries, trend text |
| `watchlist.py` | Saves and loads the watchlist |
| `catalog.py` | Popular stocks, indices, currency signs |
| `sample_data.py` | Clearly labelled SAMPLE data generator (demo only) |
| `utils.py`, `compat.py` | Number formatting; compatibility helper |

## 6. Project Folder Structure
```
Stock_Market_Dashboard/
  app.py
  dashboard.py
  stock_data.py
  charts.py
  market_analysis.py
  watchlist.py
  catalog.py
  sample_data.py
  utils.py
  compat.py
  requirements.txt
  run.bat
  README.md
  .streamlit/config.toml     dark theme settings
  assets/style.css           extra styling
  data/watchlist.json        your saved watchlist
  tests/                     automatic tests
```

## 7. Installation Instructions (Windows)
1. **Install Python** from https://www.python.org/downloads/ (version 3.10 or newer).
   On the first installer screen **tick "Add python.exe to PATH"**, then click Install.
2. **Extract the ZIP**: right-click `Stock_Market_Dashboard_Project.zip` -> **Extract All...**
   (do not run it from inside the ZIP).
3. Open the extracted `Stock_Market_Dashboard` folder.

## 8. How to Run the Application
**Easiest way:** double-click **`run.bat`**.
- The first time, it installs the libraries automatically (internet needed, a few minutes).
- Then your browser opens the dashboard (usually at http://localhost:8501).
- Keep the black window open while you use the dashboard. Close it to stop the dashboard.

**Command line way** (inside the project folder):
```
pip install -r requirements.txt
streamlit run app.py
```

## 9. How to Use Each Feature
- **Sidebar menu:** click a page name to switch pages.
- **Search:** type in the sidebar search box, then pick a result from the list below it. With the box empty, pick from the popular stocks list. The selected stock is used on the Stock Details, Compare and Market Analysis pages.
- **Market Overview:** see the four indices, the summary and popular stocks. "Open details" jumps to a stock.
- **Stock Details:** pick a time range (1D...1Y), chart type, moving averages and volume. Use "Add to watchlist" at the top right.
- **Compare Stocks:** choose two or more stocks (or add your own ticker), pick a range, and choose "Percentage change" (best for comparing) or "Actual price".
- **Watchlist:** add by choosing from the list or typing a ticker; use **View** to open a stock or **Remove** to delete it.
- **Market Analysis:** choose the range and moving averages; read the trend and performance cards.
- **Data settings (sidebar):** switch between **Live data** and **Sample demo data**; choose whether sample data may be shown automatically when live data is unavailable; press **Refresh data** to download again.

Ticker tips: US stocks `AAPL`; NSE stocks end with `.NS` (`TCS.NS`); BSE stocks end with `.BO`; indices start with `^` (`^GSPC`).

## 10. Data Source Explanation
- **Live data:** Yahoo Finance through the free `yfinance` package. No account or payment is needed.
- **Delayed, not real-time:** prices are the latest available and can be delayed (often about 15 minutes, depending on the exchange). Outside trading hours you see the last trading day's data. Each page shows when the data was retrieved and the date of the newest price.
- **Caching:** daily history is kept for 15 minutes, other data for 5 minutes. Press **Refresh data** to clear it.
- **Sample data:** when switched on (or used automatically if live data fails), the dashboard shows artificial numbers made by a random generator. They are labelled **SAMPLE DATA** with a warning banner, chart watermark and chart title. They are never mixed into live data, never used for symbols that do not exist, and are not real prices.
- Currency signs: `$` for plain US tickers, rupee sign for `.NS`/`.BO`, none for indices and other exchanges.

## 11. Limitations
- **Not real-time** and not suitable for trading decisions.
- yfinance is an unofficial tool for Yahoo Finance data. Yahoo can change things, block requests, or limit the number of requests. If that happens the dashboard shows a message; wait a minute and press **Refresh data**.
- Some symbols (especially indices) have no volume. Some values can be missing and show "Not available".
- Indices on different exchanges have different trading calendars and time zones, so their "latest date" can differ.
- The company search covers the built-in popular list instantly; other names are searched through Yahoo only when online and may not always find a match - type the ticker instead.
- Moving averages and trend text describe the past only. There are no predictions.
- Intraday charts (1D, 1W) use the exchange's local time.
- **Testing note:** the automatic tests use a simulated data provider and the sample-data mode, because live Yahoo Finance could not be reached from the environment where this project was built. The real-provider code path follows the documented yfinance behaviour, but please tell me if anything looks wrong with live data on your computer.

## 12. Future Enhancements
- Price alerts and e-mail notifications.
- Portfolio tracking with buy price and profit/loss.
- More indicators (RSI, MACD, Bollinger Bands).
- News headlines for each stock.
- Currency conversion and more markets.
- Exporting charts and tables to PDF or Excel.
- Light theme option and saved user settings.

## Running the Tests
```
python -m unittest discover -s tests -v
```
79 tests check searching, data loading, invalid symbols, offline behaviour, caching, charts,
comparison, the watchlist (save, load, add, remove) and every page of the dashboard.

To try the "no internet" behaviour yourself on Windows (Command Prompt):
```
set STOCK_DASHBOARD_FORCE_OFFLINE=1
python -m streamlit run app.py
```

## Troubleshooting
- **"Python was not found"** - install Python and tick "Add python.exe to PATH", then run `run.bat` again.
- **Libraries fail to install** - check your internet connection; then run `pip install -r requirements.txt`.
- **"No data was found for ..."** - check the symbol (Indian stocks need `.NS`).
- **"slow down / too many requests"** - wait a minute, then press **Refresh data**.
- **Browser did not open** - open http://localhost:8501 yourself.
- **Start fresh watchlist** - close the dashboard and replace `data/watchlist.json` content with `{"symbols": []}`.
