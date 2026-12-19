"""Original, reproducible educational finance models. No brokerage or credentials."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BENCHMARK = ROOT / "docs" / "market.csv"
FRED_COLUMNS = ["CPIAUCSL", "UNRATE", "FEDFUNDS", "GS10", "GS2", "INDPRO"]
FUND_COLUMNS = ["revenue", "gross_profit", "operating_income", "net_income",
                "cash_from_operations", "capex", "assets", "liabilities"]

def require(condition, message):
    if not condition:
        raise ValueError(message)

def read_panel(source, cols=None, min_rows=4, positive=False):
    """Read an aligned, dated CSV; data must be complete, finite, unique, and sorted."""
    frame = pd.read_csv(source)
    frame.columns = [str(x).strip() for x in frame.columns]
    require(len(frame.columns) == len(set(frame.columns)), "Duplicate columns.")
    date = next((x for x in frame if x.lower() in ("date", "observation_date")), None)
    require(date is not None, "Include a Date or observation_date column.")
    frame[date] = pd.to_datetime(frame[date], format="mixed", errors="raise")
    require(not frame[date].isna().any() and not frame[date].duplicated().any(), "Use unique, valid dates.")
    frame = frame.set_index(date).sort_index()
    if cols is not None:
        require(set(cols).issubset(frame), "Required columns: " + ", ".join(cols))
        frame = frame[cols]
    require(min_rows <= len(frame) <= 20000, f"Use {min_rows}–20,000 complete observations.")
    require(1 <= len(frame.columns) <= 20, "Use 1–20 data columns.")
    frame = frame.apply(pd.to_numeric, errors="raise").astype(float)
    require(np.isfinite(frame.to_numpy()).all(), "Missing or non-finite cells; align and clean your CSV.")
    if positive:
        require((frame > 0).all().all(), "All prices must be positive.")
    frame.index.name = "Date"
    return frame

def benchmark():
    return read_panel(BENCHMARK, min_rows=12, positive=True)

def price_metrics(r, frequency):
    require(len(r) >= 2 and frequency > 0, "Insufficient returns.")
    wealth = (1 + r).cumprod()
    # Include initial wealth of 1 in the peak.
    peak = wealth.cummax().clip(lower=1)
    vol = r.std(ddof=1) * np.sqrt(frequency)
    mean = r.mean() * frequency
    return pd.DataFrame({
        "Total return": wealth.iloc[-1] - 1,
        "CAGR": wealth.iloc[-1].pow(frequency / len(r)) - 1,
        "Annual volatility": vol,
        "Sharpe (zero RF)": mean.div(vol.replace(0, np.nan)),
        "Max drawdown": (wealth / peak - 1).min(),
    })

def allocate(prices, frequency=12, risk_free=0, candidates=3500, seed=42):
    require(len(prices) >= 13 and prices.shape[1] >= 2, "Need 13+ aligned prices and two assets.")
    require(100 <= candidates <= 15000, "Use 100–15,000 candidates.")
    r = prices.pct_change().dropna()
    mu, cov = r.mean().to_numpy()*frequency, r.cov().to_numpy()*frequency
    n = len(mu)
    rng = np.random.default_rng(seed)
    weights = np.vstack([rng.dirichlet(np.ones(n), size=candidates), np.eye(n), np.ones((1,n))/n])
    ret = weights @ mu
    vol = np.sqrt(np.maximum(0, np.einsum("ij,jk,ik->i", weights, cov, weights)))
    sharpe = np.divide(ret-risk_free, vol, out=np.full_like(ret,np.nan), where=vol>1e-12)
    require(np.isfinite(sharpe).any(), "All candidate volatilities are zero.")
    points = pd.DataFrame({"Volatility": vol, "Annual arithmetic return": ret, "Sharpe": sharpe})
    idx = [int(np.argmin(vol)), int(np.nanargmax(sharpe)), len(weights)-1]
    names = ["Lowest sampled volatility", "Highest sampled Sharpe", "Equal weight"]
    alloc = pd.DataFrame(weights[idx], index=names, columns=prices.columns)
    metrics = points.iloc[idx].set_axis(names)
    return alloc, metrics, points

def fixed_weights_returns(prices, weights):
    weights = np.asarray(weights,float)
    require(len(weights)==prices.shape[1] and (weights>=0).all() and np.isclose(weights.sum(),1), "Weights must sum to one.")
    return prices.pct_change().dropna() @ weights

def fictional_financials():
    rng=np.random.default_rng(2026)
    n=32; t=np.arange(n)
    revenue=180*1.025**t*(1+.055*np.sin(t*np.pi/2)+rng.normal(0,.018,n))
    gross=revenue*(.48+.025*np.sin(t/4)+rng.normal(0,.012,n))
    op=revenue*(.16+.012*np.cos(t/4)+.0006*t+rng.normal(0,.009,n))
    net=op*.76-rng.uniform(0,2,n)
    cfo=net+revenue*(.04+rng.normal(0,.009,n))
    capex=revenue*(.045+rng.uniform(0,.018,n))
    assets=360*1.021**t; liabilities=assets*(.45+.035*np.sin(t/5))
    return pd.DataFrame(dict(zip(FUND_COLUMNS,[revenue,gross,op,net,cfo,capex,assets,liabilities])),
      index=pd.date_range("2018-03-31",periods=n,freq="QE")).rename_axis("Date")

def fundamentals(frame):
    require(set(FUND_COLUMNS).issubset(frame), "Missing financial statement columns.")
    require((frame["revenue"]>0).all() and (frame["assets"]>0).all() and (frame["capex"]>=0).all() and (frame["liabilities"]>=0).all(), "Use positive revenue and assets, nonnegative capex and liabilities.")
    f = frame.copy()
    f["free_cash_flow"] = f.cash_from_operations-f.capex
    f["equity"] = f.assets-f.liabilities
    f["gross_margin"] = f.gross_profit/f.revenue
    f["operating_margin"] = f.operating_income/f.revenue
    f["net_margin"] = f.net_income/f.revenue
    f["fcf_margin"] = f.free_cash_flow/f.revenue
    f["debt_ratio"] = f.liabilities/f.assets
    f["roa"] = f.net_income/f.assets
    f["roe"] = f.net_income/f.equity.where(f.equity>0)
    f["revenue_growth"] = f.revenue.pct_change(periods=4)
    return f

def ridge_margin(frame, holdout=.25, penalty=1.0):
    """Chronological one-quarter-ahead ridge regression. Training-only scaling."""
    f=fundamentals(frame)
    features=["operating_margin","gross_margin","fcf_margin","revenue_growth","debt_ratio"]
    data=f[features].assign(target=f.operating_margin.shift(-1)).dropna()
    require(len(data)>=16,"Use at least 21 complete quarterly observations for the ML experiment.")
    split=int(len(data)*(1-holdout))
    require(split>=10 and len(data)-split>=4,"Use at least ten training and four test targets.")
    X=data[features].to_numpy(); y=data.target.to_numpy()
    avg=X[:split].mean(0); scale=X[:split].std(0); scale[scale<1e-10]=1
    def fit(x,y):
        z=np.column_stack([np.ones(len(x)),x])
        reg=np.diag([0]+[penalty]*x.shape[1])
        return np.linalg.solve(z.T@z+reg,z.T@y)
    z=(X-avg)/scale
    coef=fit(z[:split],y[:split])
    predict=np.column_stack([np.ones(len(z)-split),z[split:]]) @ coef
    baseline=X[split:,0] # current-quarter margin is persistence baseline
    # Dates label the quarter whose margin is the target, not the feature quarter.
    target_dates = f.index[1:][f.index[:-1].isin(data.index)][split:]
    result=pd.DataFrame({"Actual":y[split:],"Ridge forecast":predict,"Persistence":baseline},index=target_dates)
    # Retrain on all observed target pairs for a distinct future illustration.
    all_avg=X.mean(0); all_scale=X.std(0); all_scale[all_scale<1e-10]=1
    final_coef=fit((X-all_avg)/all_scale,y)
    latest=f[features].iloc[-1].to_numpy()
    projection=float(np.r_[1,(latest-all_avg)/all_scale]@final_coef)
    return result, float(np.mean(np.abs(predict-y[split:]))), float(np.mean(np.abs(baseline-y[split:]))), projection, pd.Series(coef[1:],index=features)

def dcf(fcf, growth, wacc, terminal, years, cash, debt, shares):
    require(fcf>=0 and -1<growth and 0<wacc and -1<terminal<wacc and 1<=years<=20 and shares>0 and cash>=0 and debt>=0,"WACC must exceed terminal growth; use nonnegative cash flows, cash, debt and positive shares.")
    t=np.arange(1,years+1)
    flows=fcf*(1+growth)**t
    pv=flows/(1+wacc)**t
    tv=flows[-1]*(1+terminal)/(wacc-terminal)/(1+wacc)**years
    ev=float(pv.sum()+tv)
    return ev,(ev+cash-debt)/shares,float(tv/ev) if ev else np.nan,pd.DataFrame({"FCF":flows,"Present value":pv},index=t)

def synthetic_macro():
    # Explicitly synthetic teaching scenario; never claim these are historical US data.
    rng=np.random.default_rng(421)
    n=180; t=np.arange(n)
    cycle=np.sin(t/16)
    inflation=.025+.013*np.sin(t/19)+rng.normal(0,.002,n)
    cpi=100*np.cumprod(1+inflation/12)
    production=100*np.cumprod(1+(.018+.033*cycle+rng.normal(0,.008,n))/12)
    unrate=np.clip(5.2-1.4*cycle+rng.normal(0,.1,n),2,15)
    fed=np.clip(2.8+2*np.sin(t/19-.5),0,10)
    gs2=np.clip(fed+.4+.15*cycle,0,15)
    gs10=np.clip(3.5+.7*cycle+.7*np.sin(t/19),0,15)
    return pd.DataFrame(dict(zip(FRED_COLUMNS,[cpi,unrate,fed,gs10,gs2,production])),index=pd.date_range("2010-01-01",periods=n,freq="MS")).rename_axis("Date")

def macro_indicators(frame):
    require(set(FRED_COLUMNS).issubset(frame),"CSV requires "+", ".join(FRED_COLUMNS))
    require(len(frame)>=25 and (frame[["CPIAUCSL","INDPRO"]]>0).all().all(),"Need 25+ complete monthly rows and positive indexes.")
    months=frame.index.to_period("M")
    require(not months.duplicated().any() and np.all(np.diff(months.astype("int64"))==1),"Use consecutive monthly observations, no gaps or duplicate months.")
    out=pd.DataFrame(index=frame.index)
    out["CPI YoY (%)"]=frame.CPIAUCSL.pct_change(12)*100
    out["Industrial production YoY (%)"]=frame.INDPRO.pct_change(12)*100
    out["Unemployment (%)"]=frame.UNRATE
    out["Unemployment 3m change (pp)"]=frame.UNRATE.diff(3)
    out["Fed funds (%)"]=frame.FEDFUNDS
    out["10y−2y spread (pp)"]=frame.GS10-frame.GS2
    out["Real policy rate proxy (pp)"]=out["Fed funds (%)"]-out["CPI YoY (%)"]
    # A descriptive, uncalibrated count of conditions; no recession probability.
    out["Stress conditions"]=(out["10y−2y spread (pp)"]<0).astype(int)+(out["Unemployment 3m change (pp)"]>.2).astype(int)+(out["Industrial production YoY (%)"]<0).astype(int)
    return out.iloc[12:]

def backtest(prices, rule, lookback, fee, start=None, stop=None):
    """Signal at t from known prices through t; realize t+1 returns. Rebalance cash/asset weights."""
    require(rule in ["Momentum","Moving average","Equal weight","Buy and hold"], "Unknown rule.")
    require(2<=lookback<len(prices)-1 and 0<=fee<=.05,"Invalid lookback or fee.")
    n=prices.shape[1]
    start=lookback if start is None else int(start)
    stop=len(prices)-1 if stop is None else int(stop)
    require(lookback<=start<stop<len(prices),"Insufficient observations for chosen date range.")
    v=prices.to_numpy(float); prev=np.zeros(n); equity=1.; rows=[]
    for i in range(start,stop):
        if rule=="Momentum":
            score=v[i]/v[i-lookback]-1; w=np.zeros(n); j=int(np.argmax(score))
            if score[j]>0:w[j]=1
        elif rule=="Moving average":
            active=v[i]>v[i-lookback+1:i+1].mean(axis=0); w=active.astype(float)/max(1,active.sum())
        elif rule=="Equal weight":w=np.ones(n)/n
        else:w=np.r_[1.,np.zeros(n-1)] if i==start else prev.copy()
        gross_turnover=float(np.abs(w-prev).sum())
        cost=fee*gross_turnover
        ar=v[i+1]/v[i]-1
        gross=float(w@ar); period=(1-cost)*(1+gross)-1
        equity*=1+period
        prev=w*(1+ar)/(1+gross)
        rows.append({"Signal date":prices.index[i],"Date":prices.index[i+1],"Return":period,"Equity":equity,"Turnover":gross_turnover,"Transaction cost (% beginning equity)":cost*100,**{name:weight for name,weight in zip(prices.columns,w)}})
    return pd.DataFrame(rows).set_index("Date")

def choose_rule(prices, frequency, fee, lookbacks, split_fraction=.65):
    split=int((len(prices)-1)*split_fraction)
    start=max(lookbacks)
    require(start<split-2 and split<len(prices)-3,"Insufficient observations for training and holdout.")
    runs=[]
    for rule in ["Momentum","Moving average","Equal weight","Buy and hold"]:
        for look in lookbacks if rule in ("Momentum","Moving average") else [start]:
            result=backtest(prices,rule,look,fee,start,split)
            m=price_metrics(result[["Return"]],frequency).iloc[0]
            runs.append({"Rule":rule,"Lookback":look,**m.to_dict()})
    training=pd.DataFrame(runs).sort_values("Sharpe (zero RF)",ascending=False,na_position="last").reset_index(drop=True)
    winner=training.iloc[0]
    require(np.isfinite(winner["Sharpe (zero RF)"]),"No training strategy has a defined Sharpe ratio.")
    test=backtest(prices,winner.Rule,int(winner.Lookback),fee,split,len(prices)-1)
    reference=backtest(prices,"Buy and hold",start,0,split,len(prices)-1)
    return training,test,reference,prices.index[split]

def historical_risk(returns, confidence=.95):
    arr=np.asarray(returns,float)
    require(len(arr)>=10 and np.isfinite(arr).all() and .5<confidence<1,"Need 10+ finite returns and valid confidence.")
    loss=-arr
    var=float(np.quantile(loss,confidence))
    # Average top ceil((1-confidence)*n) losses, with count clearly stated.
    k=max(1,int(np.ceil(round((1-confidence)*len(loss),10))))
    es=float(np.sort(loss)[-k:].mean())
    return var,es,k

def simulate(prices, weights, periods, paths, confidence, seed, mode, block, initial):
    require(1<=periods<=252 and 100<=paths<=10000 and initial>0 and 1<=block<=60,"Invalid path settings.")
    r=fixed_weights_returns(prices,weights).to_numpy()
    require(len(r)>=max(12,block),"Insufficient history for simulation.")
    rng=np.random.default_rng(seed)
    if mode=="Historical block bootstrap":
        nblocks=int(np.ceil(periods/block))
        starts=rng.integers(0,len(r)-block+1,size=(paths,nblocks))
        step=(starts[:,:,None]+np.arange(block)).reshape(paths,-1)[:,:periods]
        scenarios=r[step]
    else:
        # Fit normal log returns to historical fixed-weight simple returns.
        logs=np.log1p(r); scenarios=np.expm1(rng.normal(logs.mean(),logs.std(ddof=1),size=(paths,periods)))
    balances=np.column_stack([np.full(paths,initial),initial*np.cumprod(1+scenarios,axis=1)])
    terminal=balances[:,-1]
    bands=pd.DataFrame(np.quantile(balances,[.05,.25,.5,.75,.95],axis=0).T,columns=["P05","P25","Median","P75","P95"]).rename_axis("Period")
    var,es,k=historical_risk(terminal/initial-1,confidence)
    hist=pd.Series(terminal).groupby(pd.cut(terminal,bins=25,duplicates="drop"),observed=False).size()
    hist.index=[f"${x.left:,.0f}–${x.right:,.0f}" for x in hist.index]
    return bands,terminal,var,es,float(np.mean(terminal<initial)),hist
