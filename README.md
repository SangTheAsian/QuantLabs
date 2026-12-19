# QuantLabs — Market Time Machine + Portfolio Optimizer

Two browser-based educational finance research projects. This is **not** investment advice, an actual execution system, or a live data service.

## Quick start
Open the hosted website (when deployed) or run `python -m http.server 8000 --directory docs` and open http://localhost:8000. No API keys or installation are needed to use the hosted application. The static site holds the imported data and replay account in the current tab's memory; export the journal before closing or reloading.

### Market Time Machine
Select a starting observation and virtual cash, then use Next period. All displayed series, returns and portfolio values stop at the current observation. Buy/sell fractional proxy units at the currently revealed value, with a 0.1% model fee. No real trades. The built-in data are monthly-average benchmark observations, not historical executable closing prices; the replay treats an observation as known after its month has ended. Compare against the first asset's **price** change, not its total return. Cash earns no interest. The optional CSV import supports one aligned panel of 2–12 assets (up to 20,000 observations); dates are sorted, and missing, duplicate, and nonpositive entries are rejected. Provide adjusted prices suited to the research question and ensure the data may be used. The browser does not fetch live prices or validate third-party data provenance.

### Portfolio Optimizer
Choose assets, observations per year, a cutoff date, lookback and hypothetical annual risk-free rate. It uses only returns through that cutoff. Sample annualized arithmetic returns and covariance feed a long-only, fully invested grid search (two assets) or a reproducible 3,500-sample candidate search plus corner/equal-weight portfolios (three or more assets). Compare lowest observed volatility, largest observed Sharpe, and equal weights. All results are in sample; candidate search is approximate and may miss the global optimum. No expected returns are guaranteed. Zero-volatility Sharpe is undefined. No rebalancing or future test is implied. Import weekly/daily/monthly data using aligned, consistent frequency, select correct annualization, and consider transaction costs, estimation error, survivorship bias, and corporate actions.

## Input format
```csv
Date,ASSET_A,ASSET_B
2020-01-02,100,200
2020-01-03,101,198
```
The two rows above illustrate the schema only; use a legitimate price provider for actual values. At least 13 rows are required for the optimizer; use YYYY-MM-DD or YYYY-MM dates. CSV is processed locally in the browser.

## Historical benchmark provenance
`docs/market.csv` is a 432-row monthly panel, Jan 1990 through Dec 2025. Dates are month identifiers. It joins the following source datasets by month:
- **SP500** — Robert Shiller's monthly S&P 500 price series via DataHub [S&P 500](https://datahub.io/core/s-and-p-500). Source path [data/data.csv](https://github.com/datasets/s-and-p-500/blob/main/data/data.csv), blob `e30921fa83f63c44e0556100b75a2921607c02c4`.
- **GOLD** — USD/troy ounce monthly gold prices, World Bank Commodity Markets (Pink Sheet) via DataHub [Gold Prices](https://datahub.io/core/gold-prices). Source path [data/monthly.csv](https://github.com/datasets/gold-prices/blob/main/data/monthly.csv), blob `8e2c0f03545071e87b9e368ea4a70cd35919aa66`.
- Both DataHub datasets list the Open Data Commons Public Domain Dedication and License v1.0 (ODC-PDDL-1.0): https://opendatacommons.org/licenses/pddl/. Attribution retained; underlying source terms may apply. A fixed historical snapshot prevents unnoticed revisions. No individual stock price feed is bundled.

The data are historical averages, not daily-close data, not investible securities, not total return and not real-time. Gold and index proxy trades ignore carrying expenses, spreads, taxes and dividends.

## Research notebook
Open `research/QuantLabs.ipynb` in Google Colab or Jupyter. Upload the supplied `market.csv` file when requested (or use your own aligned CSV). The notebook reproduces covariance, risk-return candidate selection, growth series, allocations and a chronological holdout comparison with equal weights. It explains the limitations and does not execute live trades.

## Tests
```sh
node --test tests/engine.test.js
```
## Project structure
- `docs/`: static website and benchmark data
- `research/`: Python research notebook
- `tests/`: deterministic engine tests

## Publishing
GitHub Pages: deploy the main branch from the /docs directory. For Streamlit or a Python backend, a new app wrapper and appropriate hosting would be required. Never expose any API keys in browser source or a public repository.

## Advanced research applications (v2)
- **OptionsLab** (`docs/options.html`): European Black–Scholes–Merton calls/puts with continuous dividend yield, analytic Greeks, finite bounds for implied-volatility inversion, sensitivity chart and modeled long call/put/straddle/bull call spread expiration payoff. The hypothetical prices and contract size are not actual option quotes or advice. Greeks are per unit: theta per calendar day, vega and rho per percentage point. See [Options Industry Council model reference](https://www.optionseducation.org/advancedconcepts/black-scholes-formula).
- **QuantBacktest** (`docs/backtest.html`): historical price-only strategy evaluation using a trailing moving average, winner-take-all momentum with a cash option, equal-weight rebalancing, and buy-and-hold. All signal weights use values through a revealed observation only; realized returns come from the following observation. Transaction costs are approximated by gross asset turnover times fee rate. Benchmarks exclude fees, dividends, cash interest, and financing. No future return is used for current signals; monthly averages are not actual executable quotes. Custom CSV is processed locally.
- **Monte Carlo Risk Lab** (`docs/risk.html`): reproducible lognormal geometric Brownian motion (explicit hypothetical arithmetic drift and annual volatility) or historical moving-block bootstrap of monthly benchmark returns using constant asset weights. End-of-month contributions; percentile fan, terminal histogram, loss probability relative to contributed capital, terminal shortfall VaR and expected shortfall. No taxes, fees, inflation, or promise of performance. Bootstrap samples overlapping contiguous historical blocks, not subsequent real outcomes; it depends on selected historical data and cannot generate events outside the historical single-period return range.
- **Research notebook** (`research/AdvancedResearch.ipynb`): independent Python examples for option-pricing parity, payoff curves, chronological signal testing, and seeded scenario distributions. NumPy's random generator differs from the browser; simulation percentiles need not match exactly. Run in Colab or Jupyter after uploading market.csv.
- **Tests**: `npm test` runs all 24 deterministic engine checks. Published interface is static. These research applications are distinct from real brokerage/trading platforms.
