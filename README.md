# QuantLabs — quantitative finance research platform

Fifteen browser-based educational finance research applications, three reproducible Python notebooks, and deterministic model tests. This is **not** investment advice, an actual execution system, or a live data service.

## Quick start
Open the [hosted project directory](https://sangtheasian.github.io/QuantLabs/) or run `python -m http.server 8000 --directory docs` and open http://localhost:8000. No API keys or installation are needed to use the hosted application. The static site holds the imported data and replay account in the current tab's memory; export the journal before closing or reloading.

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
- **Tests**: `npm test` runs the original and expanded deterministic engine checks. Published interface is static. These research applications are distinct from real brokerage/trading platforms.


## QuantLabs v3 — applied research

The [project directory](https://sangtheasian.github.io/QuantLabs/) groups all fifteen research apps, with category filters and text search; the five earlier apps remain available. The original market workspace now lives at `docs/market.html` (direct optimizer access: `market.html?tab=optimizer`).

| Lab | Input | Output |
|---|---|---|
| [Factor Investing Engine](https://sangtheasian.github.io/QuantLabs/lab.html?lab=factor) | Editable fictional company cross-section, factor weights | Standardized value, quality, momentum, and inverse-volatility composite ranks |
| [Financial Statement Lab](https://sangtheasian.github.io/QuantLabs/lab.html?lab=statements) | Hypothetical annual statement line items | Gross, operating, net and FCF margins; balance-sheet ratios |
| [DCF Valuation Lab](https://sangtheasian.github.io/QuantLabs/lab.html?lab=dcf) | Forecast FCF, WACC, permanent growth, debt/cash, shares | Enterprise and equity value; a 5×5 per-share sensitivity grid |
| [Fixed Income Lab](https://sangtheasian.github.io/QuantLabs/lab.html?lab=bond) | Face, coupon, yield, maturity, payment frequency and yield shock | Coupon-date price, Macaulay and modified duration, DV01, convexity and repricing |
| [Yield Curve Lab](https://sangtheasian.github.io/QuantLabs/lab.html?lab=curve) | Hypothetical annual-compounded spot yields | Adjacent implied forward rates, discounts, parallel shift and maturity twist |
| [Order Book Simulator](https://sangtheasian.github.io/QuantLabs/lab.html?lab=orderbook) | Seeded synthetic depth, midpoint, spread, side and market order size | Displayed bids/asks, price-priority fills, VWAP and unfilled size |
| [Pairs Research Lab](https://sangtheasian.github.io/QuantLabs/lab.html?lab=pairs) | Historical aligned prices or imported CSV | Rolling prior-window log-price OLS fit and next-observation residual z-score |
| [Volatility & Tail Lab](https://sangtheasian.github.io/QuantLabs/lab.html?lab=volatility) | Historical aligned prices or imported CSV | Rolling annualized dispersion, drawdown, empirical one-period quantile and tail mean |
| [Portfolio Stress Lab](https://sangtheasian.github.io/QuantLabs/lab.html?lab=stress) | Four long-only asset-class weights and specified simple shocks | Hypothetical weighted change, ending value and P/L contributions |
| [Risk Parity Lab](https://sangtheasian.github.io/QuantLabs/lab.html?lab=parity) | Aligned trailing historical prices or imported CSV | Sample covariance, iterative equal-risk-contribution weights and equal-weight comparison |

All ten new apps include adjustable inputs, output charts, results tables, CSV export and transparent limitations. No external API, brokerage connection, personal account, or credentials are used. The factor input is a cross-sectional snapshot, not a historical point-in-time factor dataset. Statement analysis uses manually entered numbers, not an AI filing reader. DCF inputs are unlevered FCF, rates expressed in percent, dollars in millions and share count in millions. The bond calculation excludes accrued interest and issuer/default risk. The spot curve uses hypothetical zero rates; the order book is synthetic. Pairs is diagnostic, not a cointegration test or a trading strategy. Tail risk is a historical sample measure. Stress outcomes are not assigned probabilities. Risk parity is in-sample and may fail for ill-conditioned covariance estimates. For model sources see [FINRA duration](https://syndication.finra.org/content/duration-what-interest-rate-hike-could-do-your-bond-portfolio), [FRED 10y–2y spread](https://fred.stlouisfed.org/series/T10Y2Y), [CME order-book liquidity methodology](https://www.cmegroup.com/education/articles-and-reports/understanding-the-cme-liquidity-tool-methodology).

### Research notebooks
- [Portfolio research](research/QuantLabs.ipynb)
- [Advanced derivatives, backtesting and simulation](research/AdvancedResearch.ipynb)
- [Applied quantitative methods](research/AppliedResearch.ipynb), ten independent examples in Python (NumPy, pandas, Matplotlib); uses a local copy of the historical CSV when supplied and otherwise the public GitHub copy.

The [research library](https://sangtheasian.github.io/QuantLabs/research.html) links to source notebooks and Google Colab. Notebooks are educational demonstrations: browser and notebook implementations can use different algorithms, seeds and rounding.

### Test and run
```sh
npm test
npm run serve
```
The 44 automated checks cover the earlier apps and new model identities, invalid-input handling, no-look-ahead fit, duration/convexity finite difference, seed reproducibility, scenario P/L, and numerical risk-budget convergence. A browser is required for the UI. The static website is hosted through GitHub Pages from `docs/`.

## Python dashboard suite (Streamlit)

Five original Python-powered dashboards complement the existing fifteen browser labs. Run each independently using Streamlit; all are designed for public Community Cloud deployment from this repository. The site at `docs/` remains unchanged.

| App | Entrypoint | Research workflows |
|---|---|---|
| QuantLabs Pro | `quantlabs_pro.py` | Market performance, normalized price history, correlation, long-only candidate allocations and chronological holdout |
| Equity Research AI | `equity_research_ai.py` | Quarterly financial statements, ratio diagnostics, chronological explainable ridge regression compared to persistence and DCF sensitivity |
| MacroLens | `macrolens.py` | Monthly CPI, labor, policy rate, Treasury slope, industrial production and a descriptive stress-condition count |
| AlphaLab | `alphalab.py` | Training leaderboard, prior-observation signals, asset turnover fees, held-out strategy returns and journal |
| RiskEngine | `riskengine.py` | Historical portfolio VaR/ES, block-bootstrap and lognormal simulations, correlated historical portfolio returns and custom shock contributions |

### Run locally or deploy
Requires Python 3.12 recommended, and dependencies in root `requirements.txt`.

```bash
python -m pip install -r requirements.txt
streamlit run quantlabs_pro.py
# Repeat for any of the other four entrypoints.
python -m unittest discover -s tests -p 'test_streamlit*.py'
npm test
```

On Streamlit Community Cloud choose repository `SangTheAsian/QuantLabs`, branch `main`, and a separate entrypoint from the table for each app. No secrets or paid market API keys are required. In the hosted version, uploads are sent to the Streamlit server session to calculate the results; do not upload sensitive or private data. The apps do not intentionally persist uploads. CSV exports contain calculated data, and inputs are not shared across apps by the app code.

### Data and limitations
- **Prices:** The earlier monthly-average historical benchmark CSV, 1990–2025, or uploaded aligned positive prices in the format `Date,ASSET_A,ASSET_B`. Choose the correct frequency; monthly price proxies are not executable closing quotes or total returns. No live brokerage, trading, or personal advice.
- **Equity:** the built-in issuer is fictional. Upload a single company's complete consecutive quarter data with `Date,revenue,gross_profit,operating_income,net_income,cash_from_operations,capex,assets,liabilities`; use consistent currency units and positive capex amounts. Ridge regression predicts one-quarter operating margin and uses only chronological training targets, compares against persistence and reports test MAE; no language-model or SEC live-ingestion claim. DCF uses separately editable unlevered FCF assumptions.
- **Macro:** the default teaching scenario is generated, not actual US data. Choose the FRED source in the app for public monthly CSV retrieval of CPIAUCSL, UNRATE, FEDFUNDS, GS10, GS2 and INDPRO (when available), or upload a full aligned monthly CSV with those columns. FRED sources are linked in the interface; data are revised and not point-in-time vintages. The condition count is not a forecast or calibrated recession probability.
- **Alpha:** training selects sample Sharpe on a common period; held-out returns begin from fresh cash. Fees approximate turnover on gross asset weights; cash earns zero. No claim of future investment performance.
- **Risk:** annualization and scenario horizon depend on the selected data frequency. VaR and tail mean use signed losses with empirical finite-sample definitions; terminal simulation is conditioned on a past sample, not a validated forecast. Assumes constant rebalanced capital weights. No real execution.

Research models and UI live in `streamlit_apps/`, with automated numerical and Streamlit AppTest checks in `tests/`. The earlier browser labs keep their own deterministic JavaScript tests.
